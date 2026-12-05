"""Módulo de gestión de pedidos y ventas de Luna Coffe Atelier."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

from src.database import get_connection
from src.inventory import InsufficientStockError, ProductNotFoundError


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
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Registra un pedido de forma atómica, valida stock, descuenta inventario y dispara alertas."""
    consolidated = _consolidate_items(items)
    customer = customer_name.strip() or "Cliente General"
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
            "INSERT INTO orders (customer_name, total, status, created_at) VALUES (?, ?, 'Completado', ?)",
            (customer, total, now),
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


def list_orders(limit: int = 50, db_path: Path | str | None = None) -> list[dict[str, Any]]:
    """Lista los pedidos más recientes con el resumen de unidades."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT
                o.id,
                o.customer_name,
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
