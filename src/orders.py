"""Módulo de gestión de pedidos, ventas y caja de Luna Café."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

from src.database import get_connection
from src.inventory import InsufficientStockError, ProductNotFoundError

VALID_PAYMENT_METHODS = ("Efectivo", "Tarjeta", "Yape / Plin")


def _consolidate_items(items: list[dict[str, int]]) -> dict[int, int]:
    """Agrupa cantidades por product_id y valida que sean positivas."""
    if not items:
        raise ValueError("El pedido debe contener al menos un producto.")

    consolidated: dict[int, int] = defaultdict(int)
    for item in items:
        pid = int(item["product_id"])
        qty = int(item["quantity"])
        if qty <= 0:
            raise ValueError("La cantidad de cada producto debe ser mayor que cero.")
        consolidated[pid] += qty
    return dict(consolidated)


def calculate_order_total(
    items: list[dict[str, int]],
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Calcula importes por ítem y total del pedido sin modificar la base de datos."""
    consolidated = _consolidate_items(items)
    line_items: list[dict[str, Any]] = []
    total = 0.0

    with get_connection(db_path) as conn:
        for pid, qty in consolidated.items():
            row = conn.execute("SELECT * FROM products WHERE id = ?", (pid,)).fetchone()
            if row is None:
                raise ProductNotFoundError(f"Producto con ID {pid} no encontrado.")
            subtotal = round(float(row["price"]) * qty, 2)
            total = round(total + subtotal, 2)
            line_items.append(
                {
                    "product_id": pid,
                    "name": row["name"],
                    "quantity": qty,
                    "unit_price": float(row["price"]),
                    "subtotal": subtotal,
                    "available_stock": int(row["stock"]),
                }
            )

    return {"items": line_items, "total": total}


def create_order(
    items: list[dict[str, int]],
    customer_name: str = "Cliente General",
    payment_method: str = "Efectivo",
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Registra un pedido de forma atómica, valida stock, descuenta inventario y dispara alertas."""
    consolidated = _consolidate_items(items)
    customer = customer_name.strip() or "Cliente General"
    pay_method = payment_method.strip() or "Efectivo"
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with get_connection(db_path) as conn:
        order_lines: list[tuple[int, int, float, float, str]] = []
        total = 0.0

        for pid, qty in consolidated.items():
            row = conn.execute("SELECT * FROM products WHERE id = ?", (pid,)).fetchone()
            if row is None:
                raise ProductNotFoundError(f"Producto con ID {pid} no encontrado.")
            if int(row["stock"]) < qty:
                raise InsufficientStockError(
                    f"Stock insuficiente para '{row['name']}': "
                    f"disponible {row['stock']}, solicitado {qty}."
                )
            unit_price = float(row["price"])
            subtotal = round(unit_price * qty, 2)
            total = round(total + subtotal, 2)
            order_lines.append((pid, qty, unit_price, subtotal, row["name"]))

        cur = conn.execute(
            """
            INSERT INTO orders (customer_name, payment_method, total, status, created_at)
            VALUES (?, ?, ?, 'Completado', ?)
            """,
            (customer, pay_method, total, now),
        )
        order_id = int(cur.lastrowid)

        for pid, qty, unit_price, subtotal, _ in order_lines:
            conn.execute(
                """
                INSERT INTO order_items (order_id, product_id, quantity, unit_price, subtotal)
                VALUES (?, ?, ?, ?, ?)
                """,
                (order_id, pid, qty, unit_price, subtotal),
            )
            conn.execute(
                "UPDATE products SET stock = stock - ?, updated_at = ? WHERE id = ?",
                (qty, now, pid),
            )

    from src.automation import sync_inventory_alerts

    alert_summary = sync_inventory_alerts(db_path=db_path)

    return {
        "order_id": order_id,
        "customer_name": customer,
        "payment_method": pay_method,
        "total": total,
        "created_at": now,
        "items": [
            {
                "product_id": pid,
                "name": name,
                "quantity": qty,
                "unit_price": unit_price,
                "subtotal": subtotal,
            }
            for pid, qty, unit_price, subtotal, name in order_lines
        ],
        "alert_summary": alert_summary,
    }


def cancel_order(order_id: int, db_path: Path | str | None = None) -> dict[str, Any]:
    """Anula un pedido completado, restaura el stock al inventario y sincroniza alertas."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection(db_path) as conn:
        order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
        if order is None:
            raise LookupError(f"Pedido #{order_id} no encontrado.")
        if order["status"] == "Anulado":
            raise ValueError(f"El pedido #{order_id} ya se encuentra anulado.")

        items = conn.execute(
            "SELECT product_id, quantity FROM order_items WHERE order_id = ?",
            (order_id,),
        ).fetchall()

        for item in items:
            conn.execute(
                "UPDATE products SET stock = stock + ?, updated_at = ? WHERE id = ?",
                (int(item["quantity"]), now, int(item["product_id"])),
            )

        conn.execute("UPDATE orders SET status = 'Anulado' WHERE id = ?", (order_id,))

    from src.automation import sync_inventory_alerts

    alert_summary = sync_inventory_alerts(db_path=db_path)
    return {"order_id": order_id, "status": "Anulado", "alert_summary": alert_summary}


def list_orders(limit: int = 50, db_path: Path | str | None = None) -> list[dict[str, Any]]:
    """Lista los pedidos más recientes con el resumen de unidades."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT
                o.id,
                o.customer_name,
                o.payment_method,
                o.total,
                o.status,
                o.created_at,
                COALESCE(SUM(oi.quantity), 0) AS total_items
            FROM orders o
            LEFT JOIN order_items oi ON oi.order_id = o.id
            GROUP BY o.id
            ORDER BY o.created_at DESC, o.id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]


def get_order_details(order_id: int, db_path: Path | str | None = None) -> list[dict[str, Any]]:
    """Devuelve el detalle de productos de un pedido específico."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT
                oi.product_id,
                p.name AS product_name,
                p.category,
                oi.quantity,
                oi.unit_price,
                oi.subtotal
            FROM order_items oi
            JOIN products p ON p.id = oi.product_id
            WHERE oi.order_id = ?
            ORDER BY p.name
            """,
            (order_id,),
        ).fetchall()
        return [dict(row) for row in rows]


def get_active_cash_session(db_path: Path | str | None = None) -> dict[str, Any] | None:
    """Devuelve la sesión de caja abierta actualmente, o None si está cerrada."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM cash_sessions WHERE status = 'Abierta' ORDER BY id DESC LIMIT 1"
        ).fetchone()
        return dict(row) if row else None


def open_cash_register(
    opening_amount: float,
    notes: str = "",
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Abre un nuevo turno de caja si no hay uno abierto."""
    if opening_amount < 0:
        raise ValueError("El monto de apertura no puede ser negativo.")
    if get_active_cash_session(db_path=db_path) is not None:
        raise ValueError("Ya existe una caja abierta. Ciérrala antes de abrir un nuevo turno.")

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO cash_sessions (opening_amount, status, notes, opened_at)
            VALUES (?, 'Abierta', ?, ?)
            """,
            (round(float(opening_amount), 2), notes.strip(), now),
        )
        session_id = int(cur.lastrowid)
        row = conn.execute("SELECT * FROM cash_sessions WHERE id = ?", (session_id,)).fetchone()
        return dict(row)


def get_cash_summary(session_id: int, db_path: Path | str | None = None) -> dict[str, Any]:
    """Calcula el arqueo en tiempo real de una sesión de caja desde SQLite."""
    with get_connection(db_path) as conn:
        session = conn.execute(
            "SELECT * FROM cash_sessions WHERE id = ?", (session_id,)
        ).fetchone()
        if session is None:
            raise LookupError(f"Sesión de caja #{session_id} no encontrada.")

        end_bound = session["closed_at"] or "9999-12-31 23:59:59"
        rows = conn.execute(
            """
            SELECT
                payment_method,
                COUNT(*) AS orders_count,
                ROUND(COALESCE(SUM(total), 0.0), 2) AS total
            FROM orders
            WHERE status = 'Completado'
              AND created_at >= ?
              AND created_at <= ?
            GROUP BY payment_method
            """,
            (session["opened_at"], end_bound),
        ).fetchall()

    by_method = {r["payment_method"]: float(r["total"]) for r in rows}
    total_orders = sum(int(r["orders_count"]) for r in rows)
    total_sales = round(sum(by_method.values()), 2)
    cash_sales = round(by_method.get("Efectivo", 0.0), 2)
    expected_cash = round(float(session["opening_amount"]) + cash_sales, 2)

    return {
        "session": dict(session),
        "orders_count": total_orders,
        "total_sales": total_sales,
        "cash_sales": cash_sales,
        "card_sales": round(by_method.get("Tarjeta", 0.0), 2),
        "digital_sales": round(by_method.get("Yape / Plin", 0.0), 2),
        "expected_cash": expected_cash,
    }


def close_cash_register(
    session_id: int,
    closing_amount: float,
    notes: str = "",
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Cierra la sesión de caja registrando el monto contado y el efectivo esperado."""
    if closing_amount < 0:
        raise ValueError("El monto de cierre no puede ser negativo.")

    summary = get_cash_summary(session_id, db_path=db_path)
    if summary["session"]["status"] == "Cerrada":
        raise ValueError("Esta sesión de caja ya fue cerrada.")

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection(db_path) as conn:
        conn.execute(
            """
            UPDATE cash_sessions
            SET closing_amount = ?, expected_cash = ?, status = 'Cerrada', notes = ?, closed_at = ?
            WHERE id = ?
            """,
            (
                round(float(closing_amount), 2),
                summary["expected_cash"],
                notes.strip() or summary["session"]["notes"],
                now,
                session_id,
            ),
        )
    return get_cash_summary(session_id, db_path=db_path)


def list_cash_sessions(limit: int = 10, db_path: Path | str | None = None) -> list[dict[str, Any]]:
    """Lista las últimas sesiones de caja registradas."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM cash_sessions ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]
