"""Módulo de automatización de alertas y reportes de reposición de Luna Coffe Atelier."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from src.database import get_connection


def sync_inventory_alerts(db_path: Path | str | None = None) -> dict[str, int]:
    """
    Evalúa todo el inventario en SQLite:
    - Crea o actualiza alertas activas cuando stock <= min_stock.
    - Resuelve automáticamente alertas previas cuando stock > min_stock.
    """
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    new_alerts = 0
    resolved_alerts = 0

    with get_connection(db_path) as conn:
        products = conn.execute("SELECT * FROM products").fetchall()

        for prod in products:
            pid = prod["id"]
            stock = int(prod["stock"])
            min_stock = int(prod["min_stock"])

            active_alert = conn.execute(
                "SELECT * FROM inventory_alerts WHERE product_id = ? AND is_active = 1",
                (pid,),
            ).fetchone()

            if stock <= min_stock:
                level = "CRÍTICO" if stock == 0 else "BAJO"
                msg = (
                    f"Stock {level.lower()} para '{prod['name']}': "
                    f"{stock} {prod['unit']} disponibles (mínimo: {min_stock})."
                )
                if active_alert is None:
                    conn.execute(
                        """
                        INSERT INTO inventory_alerts
                            (product_id, alert_level, stock_at_alert, min_stock, message, is_active, created_at)
                        VALUES (?, ?, ?, ?, ?, 1, ?)
                        """,
                        (pid, level, stock, min_stock, msg, now),
                    )
                    new_alerts += 1
                else:
                    conn.execute(
                        """
                        UPDATE inventory_alerts
                        SET alert_level = ?, stock_at_alert = ?, min_stock = ?, message = ?
                        WHERE id = ?
                        """,
                        (level, stock, min_stock, msg, active_alert["id"]),
                    )
            else:
                if active_alert is not None:
                    conn.execute(
                        "UPDATE inventory_alerts SET is_active = 0, resolved_at = ? WHERE id = ?",
                        (now, active_alert["id"]),
                    )
                    resolved_alerts += 1

        active_count = conn.execute(
            "SELECT COUNT(*) FROM inventory_alerts WHERE is_active = 1"
        ).fetchone()[0]

    return {
        "active_alerts": int(active_count),
        "new_alerts": new_alerts,
        "resolved_alerts": resolved_alerts,
    }


def get_active_alerts(db_path: Path | str | None = None) -> list[dict[str, Any]]:
    """Obtiene todas las alertas activas ordenadas por criticidad."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT
                a.id,
                a.product_id,
                p.name AS product_name,
                p.category,
                p.stock AS current_stock,
                p.min_stock,
                p.unit,
                a.alert_level,
                a.message,
                a.created_at
            FROM inventory_alerts a
            JOIN products p ON p.id = a.product_id
            WHERE a.is_active = 1
            ORDER BY
                CASE a.alert_level WHEN 'CRÍTICO' THEN 0 ELSE 1 END,
                p.stock ASC,
                p.name ASC
            """
        ).fetchall()
        return [dict(row) for row in rows]


def generate_restock_report(db_path: Path | str | None = None) -> list[dict[str, Any]]:
    """
    Genera automáticamente el reporte de productos que requieren reposición,
    combinando stock actual, stock mínimo e historial real de ventas.
    """
    sync_inventory_alerts(db_path=db_path)

    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT
                p.id AS product_id,
                p.name,
                p.category,
                p.price,
                p.stock,
                p.min_stock,
                p.unit,
                COALESCE(SUM(oi.quantity), 0) AS total_sold
            FROM products p
            LEFT JOIN order_items oi ON oi.product_id = p.id
            WHERE p.stock <= p.min_stock
            GROUP BY p.id
            ORDER BY p.stock ASC, total_sold DESC
            """
        ).fetchall()

    report: list[dict[str, Any]] = []
    for row in rows:
        stock = int(row["stock"])
        min_stock = int(row["min_stock"])
        total_sold = int(row["total_sold"])

        if stock == 0:
            priority = "CRÍTICO"
        elif stock <= max(1, min_stock // 2):
            priority = "ALTO"
        else:
            priority = "MEDIO"

        # Objetivo de cobertura: al menos 2x el mínimo o cubrir demanda histórica reciente
        target_stock = max(min_stock * 2, min_stock + max(5, total_sold // 2))
        suggested_qty = max(1, target_stock - stock)

        report.append(
            {
                "product_id": row["product_id"],
                "name": row["name"],
                "category": row["category"],
                "unit": row["unit"],
                "current_stock": stock,
                "min_stock": min_stock,
                "deficit_to_min": max(0, min_stock - stock),
                "total_sold": total_sold,
                "suggested_restock_qty": suggested_qty,
                "priority": priority,
            }
        )
    return report


def format_restock_report_markdown(report_items: list[dict[str, Any]]) -> str:
    """Formatea el reporte de reposición en Markdown para descarga o visualización."""
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = [
        "# Reporte Automatizado de Reposición - Luna Coffe Atelier",
        f"**Fecha de generación:** {generated_at}",
        "",
    ]
    if not report_items:
        lines.append("No hay productos por debajo o en el límite de su stock mínimo.")
        return "\n".join(lines)

    lines.append(
        "| Prioridad | Producto | Categoría | Stock Actual | Stock Mínimo | Vendidos | Reposición Sugerida |"
    )
    lines.append("|---|---|---|---:|---:|---:|---:|")
    for item in report_items:
        lines.append(
            f"| {item['priority']} | {item['name']} | {item['category']} | "
            f"{item['current_stock']} {item['unit']} | {item['min_stock']} | "
            f"{item['total_sold']} | {item['suggested_restock_qty']} {item['unit']} |"
        )
    return "\n".join(lines)
