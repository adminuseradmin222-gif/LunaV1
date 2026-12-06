"""Módulo de gestión de inventario de Luna Café."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from src.database import get_connection


class InsufficientStockError(ValueError):
    """Error lanzado cuando un pedido excede las existencias disponibles."""


class ProductNotFoundError(LookupError):
    """Error lanzado cuando no se encuentra un producto."""


def list_products(
    db_path: Path | str | None = None,
    category: str | None = None,
    only_low_stock: bool = False,
) -> list[dict[str, Any]]:
    """Lista los productos del inventario con filtros opcionales."""
    query = "SELECT * FROM products WHERE 1=1"
    params: list[Any] = []
    if category and category != "Todas":
        query += " AND category = ?"
        params.append(category)
    if only_low_stock:
        query += " AND stock <= min_stock"
    query += " ORDER BY category, name"

    with get_connection(db_path) as conn:
        rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]


def get_product(product_id: int, db_path: Path | str | None = None) -> dict[str, Any]:
    """Obtiene un producto por su ID."""
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
        if row is None:
            raise ProductNotFoundError(f"Producto con ID {product_id} no encontrado.")
        return dict(row)


def get_low_stock_products(db_path: Path | str | None = None) -> list[dict[str, Any]]:
    """Devuelve productos cuyo stock es menor o igual al stock mínimo."""
    return list_products(db_path=db_path, only_low_stock=True)


def add_product(
    name: str,
    category: str,
    price: float,
    stock: int,
    min_stock: int,
    unit: str = "unidades",
    db_path: Path | str | None = None,
) -> int:
    """Registra un nuevo producto en el catálogo."""
    if price < 0 or stock < 0 or min_stock < 0:
        raise ValueError("Precio, stock y stock mínimo no pueden ser negativos.")
    if not name.strip():
        raise ValueError("El nombre del producto es obligatorio.")

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO products (name, category, price, stock, min_stock, unit, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (name.strip(), category.strip(), round(float(price), 2), int(stock), int(min_stock), unit.strip(), now),
        )
        return int(cur.lastrowid)


def update_product_stock(
    product_id: int,
    new_stock: int,
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Actualiza el stock absoluto de un producto y sincroniza alertas."""
    if new_stock < 0:
        raise ValueError("El stock no puede ser negativo.")

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
        if row is None:
            raise ProductNotFoundError(f"Producto con ID {product_id} no encontrado.")

        conn.execute(
            "UPDATE products SET stock = ?, updated_at = ? WHERE id = ?",
            (int(new_stock), now, product_id),
        )

    from src.automation import sync_inventory_alerts

    sync_inventory_alerts(db_path=db_path)
    return get_product(product_id, db_path=db_path)


def restock_product(
    product_id: int,
    quantity_to_add: int,
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Suma unidades al inventario existente de un producto y sincroniza alertas."""
    if quantity_to_add <= 0:
        raise ValueError("La cantidad a reponer debe ser mayor que cero.")

    product = get_product(product_id, db_path=db_path)
    return update_product_stock(
        product_id=product_id,
        new_stock=product["stock"] + int(quantity_to_add),
        db_path=db_path,
    )


def update_product(
    product_id: int,
    name: str,
    category: str,
    price: float,
    min_stock: int,
    unit: str,
    db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Actualiza los datos comerciales de un producto y sincroniza alertas."""
    if price < 0 or min_stock < 0:
        raise ValueError("El precio y el stock mínimo no pueden ser negativos.")
    if not name.strip():
        raise ValueError("El nombre del producto es obligatorio.")

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT id FROM products WHERE id = ?", (product_id,)).fetchone()
        if row is None:
            raise ProductNotFoundError(f"Producto con ID {product_id} no encontrado.")
        conn.execute(
            """
            UPDATE products
            SET name = ?, category = ?, price = ?, min_stock = ?, unit = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                name.strip(),
                category.strip(),
                round(float(price), 2),
                int(min_stock),
                unit.strip() or "unidades",
                now,
                product_id,
            ),
        )

    from src.automation import sync_inventory_alerts

    sync_inventory_alerts(db_path=db_path)
    return get_product(product_id, db_path=db_path)
