"""Consultas analíticas en tiempo real sobre SQLite para el Dashboard e IA."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from src.database import get_connection


def get_dashboard_kpis(db_path: Path | str | None = None) -> dict[str, Any]:
    """Obtiene los indicadores principales de ventas e inventario desde SQLite."""
    with get_connection(db_path) as conn:
        sales_row = conn.execute(
            """
            SELECT
                COALESCE(SUM(total), 0.0) AS total_sales,
                COUNT(*) AS total_orders,
                COALESCE(AVG(total), 0.0) AS avg_ticket
            FROM orders
            """
        ).fetchone()

        units_row = conn.execute(
            "SELECT COALESCE(SUM(quantity), 0) AS total_units_sold FROM order_items"
        ).fetchone()

        inv_row = conn.execute(
            """
            SELECT
                COUNT(*) AS total_products,
                COALESCE(SUM(stock), 0) AS total_stock_units,
                SUM(CASE WHEN stock <= min_stock THEN 1 ELSE 0 END) AS low_stock_count
            FROM products
            """
        ).fetchone()

        alerts_row = conn.execute(
            "SELECT COUNT(*) AS active_alerts FROM inventory_alerts WHERE is_active = 1"
        ).fetchone()

    return {
        "total_sales": round(float(sales_row["total_sales"]), 2),
        "total_orders": int(sales_row["total_orders"]),
        "avg_ticket": round(float(sales_row["avg_ticket"]), 2),
        "total_units_sold": int(units_row["total_units_sold"]),
        "total_products": int(inv_row["total_products"]),
        "total_stock_units": int(inv_row["total_stock_units"]),
        "low_stock_count": int(inv_row["low_stock_count"] or 0),
        "active_alerts_count": int(alerts_row["active_alerts"]),
    }


def get_top_selling_products(
    limit: int = 5, db_path: Path | str | None = None
) -> list[dict[str, Any]]:
    """Devuelve los productos más vendidos por unidades e ingresos."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT
                p.id,
                p.name,
                p.category,
                p.stock,
                p.min_stock,
                COALESCE(SUM(oi.quantity), 0) AS units_sold,
                COALESCE(SUM(oi.subtotal), 0.0) AS revenue
            FROM products p
            LEFT JOIN order_items oi ON oi.product_id = p.id
            GROUP BY p.id
            ORDER BY units_sold DESC, revenue DESC, p.name ASC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]


def get_slow_moving_products(
    limit: int = 5, db_path: Path | str | None = None
) -> list[dict[str, Any]]:
    """Devuelve los productos con menor movimiento comercial."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT
                p.id,
                p.name,
                p.category,
                p.stock,
                p.min_stock,
                COALESCE(SUM(oi.quantity), 0) AS units_sold,
                COALESCE(SUM(oi.subtotal), 0.0) AS revenue
            FROM products p
            LEFT JOIN order_items oi ON oi.product_id = p.id
            GROUP BY p.id
            ORDER BY units_sold ASC, revenue ASC, p.name ASC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]


def get_daily_sales(db_path: Path | str | None = None) -> list[dict[str, Any]]:
    """Agrupa las ventas por fecha para gráficos de tendencia."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT
                DATE(created_at) AS sale_date,
                COUNT(*) AS orders_count,
                ROUND(SUM(total), 2) AS revenue
            FROM orders
            GROUP BY DATE(created_at)
            ORDER BY sale_date ASC
            """
        ).fetchall()
        return [dict(row) for row in rows]


def get_sales_by_category(db_path: Path | str | None = None) -> list[dict[str, Any]]:
    """Agrupa unidades vendidas e ingresos por categoría de producto."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT
                p.category,
                COALESCE(SUM(oi.quantity), 0) AS units_sold,
                ROUND(COALESCE(SUM(oi.subtotal), 0.0), 2) AS revenue
            FROM products p
            LEFT JOIN order_items oi ON oi.product_id = p.id
            GROUP BY p.category
            ORDER BY revenue DESC
            """
        ).fetchall()
        return [dict(row) for row in rows]
