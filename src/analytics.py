"""Consultas analíticas en tiempo real sobre SQLite para el Dashboard, Clientes e IA."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from src.database import get_connection


def _date_clause(
    start_date: str | None,
    end_date: str | None,
    alias: str = "o",
) -> tuple[str, list[str]]:
    clauses = [f"{alias}.status != 'Anulado'"]
    params: list[str] = []
    if start_date:
        clauses.append(f"DATE({alias}.created_at) >= ?")
        params.append(start_date)
    if end_date:
        clauses.append(f"DATE({alias}.created_at) <= ?")
        params.append(end_date)
    return " AND ".join(clauses), params


def get_dashboard_kpis(
    start_date: str | None = None,
    end_date: str | None = None,
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Obtiene los indicadores principales de ventas e inventario desde SQLite."""
    where_sql, params = _date_clause(start_date, end_date, alias="o")

    with get_connection(db_path) as conn:
        sales_row = conn.execute(
            f"""
            SELECT
                COALESCE(SUM(o.total), 0.0) AS total_sales,
                COUNT(*) AS total_orders,
                COALESCE(AVG(o.total), 0.0) AS avg_ticket
            FROM orders o
            WHERE {where_sql}
            """,
            params,
        ).fetchone()

        units_row = conn.execute(
            f"""
            SELECT COALESCE(SUM(oi.quantity), 0) AS total_units_sold
            FROM order_items oi
            JOIN orders o ON o.id = oi.order_id
            WHERE {where_sql}
            """,
            params,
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
    limit: int = 5,
    start_date: str | None = None,
    end_date: str | None = None,
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    """Devuelve los productos más vendidos por unidades e ingresos."""
    where_sql, params = _date_clause(start_date, end_date, alias="o")
    with get_connection(db_path) as conn:
        rows = conn.execute(
            f"""
            SELECT
                p.id,
                p.name,
                p.category,
                p.stock,
                p.min_stock,
                COALESCE(SUM(CASE WHEN {where_sql} THEN oi.quantity ELSE 0 END), 0) AS units_sold,
                COALESCE(SUM(CASE WHEN {where_sql} THEN oi.subtotal ELSE 0.0 END), 0.0) AS revenue
            FROM products p
            LEFT JOIN order_items oi ON oi.product_id = p.id
            LEFT JOIN orders o ON o.id = oi.order_id
            GROUP BY p.id
            ORDER BY units_sold DESC, revenue DESC, p.name ASC
            LIMIT ?
            """,
            params + params + [limit],
        ).fetchall()
        return [dict(row) for row in rows]


def get_slow_moving_products(
    limit: int = 5,
    db_path: Path | str | None = None,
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
                COALESCE(SUM(CASE WHEN o.status != 'Anulado' THEN oi.quantity ELSE 0 END), 0) AS units_sold,
                COALESCE(SUM(CASE WHEN o.status != 'Anulado' THEN oi.subtotal ELSE 0.0 END), 0.0) AS revenue
            FROM products p
            LEFT JOIN order_items oi ON oi.product_id = p.id
            LEFT JOIN orders o ON o.id = oi.order_id
            GROUP BY p.id
            ORDER BY units_sold ASC, revenue ASC, p.name ASC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]


def get_daily_sales(
    start_date: str | None = None,
    end_date: str | None = None,
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    """Agrupa las ventas por fecha para gráficos de tendencia."""
    where_sql, params = _date_clause(start_date, end_date, alias="o")
    with get_connection(db_path) as conn:
        rows = conn.execute(
            f"""
            SELECT
                DATE(o.created_at) AS sale_date,
                COUNT(*) AS orders_count,
                ROUND(SUM(o.total), 2) AS revenue
            FROM orders o
            WHERE {where_sql}
            GROUP BY DATE(o.created_at)
            ORDER BY sale_date ASC
            """,
            params,
        ).fetchall()
        return [dict(row) for row in rows]


def get_sales_by_category(
    start_date: str | None = None,
    end_date: str | None = None,
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    """Agrupa unidades vendidas e ingresos por categoría de producto."""
    where_sql, params = _date_clause(start_date, end_date, alias="o")
    with get_connection(db_path) as conn:
        rows = conn.execute(
            f"""
            SELECT
                p.category,
                COALESCE(SUM(CASE WHEN {where_sql} THEN oi.quantity ELSE 0 END), 0) AS units_sold,
                ROUND(COALESCE(SUM(CASE WHEN {where_sql} THEN oi.subtotal ELSE 0.0 END), 0.0), 2) AS revenue
            FROM products p
            LEFT JOIN order_items oi ON oi.product_id = p.id
            LEFT JOIN orders o ON o.id = oi.order_id
            GROUP BY p.category
            ORDER BY revenue DESC
            """,
            params + params,
        ).fetchall()
        return [dict(row) for row in rows]


def get_top_customers(
    limit: int = 15,
    start_date: str | None = None,
    end_date: str | None = None,
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    """Resume pedidos y gasto total por cliente desde SQLite."""
    where_sql, params = _date_clause(start_date, end_date, alias="o")
    with get_connection(db_path) as conn:
        rows = conn.execute(
            f"""
            SELECT
                o.customer_name,
                COUNT(*) AS orders_count,
                ROUND(SUM(o.total), 2) AS total_spent,
                MAX(o.created_at) AS last_order_at
            FROM orders o
            WHERE {where_sql}
            GROUP BY o.customer_name
            ORDER BY total_spent DESC, orders_count DESC
            LIMIT ?
            """,
            params + [limit],
        ).fetchall()
        return [dict(row) for row in rows]


def get_sales_report_rows(
    start_date: str | None = None,
    end_date: str | None = None,
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    """Devuelve el detalle de ventas por rango de fechas para exportación CSV."""
    where_sql, params = _date_clause(start_date, end_date, alias="o")
    with get_connection(db_path) as conn:
        rows = conn.execute(
            f"""
            SELECT
                o.id AS order_id,
                o.created_at,
                o.customer_name,
                o.payment_method,
                o.status,
                o.total
            FROM orders o
            WHERE {where_sql}
            ORDER BY o.created_at DESC, o.id DESC
            """,
            params,
        ).fetchall()
        return [dict(row) for row in rows]
