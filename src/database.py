"""Gestión de conexión, esquema y datos iniciales en SQLite para Luna Café."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from typing import Iterator

from src.config import get_db_path


def _now_iso() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


@contextmanager
def get_connection(db_path: Path | str | None = None) -> Iterator[sqlite3.Connection]:
    """Context manager que abre una conexión SQLite con foreign keys habilitadas."""
    resolved = Path(db_path) if db_path is not None else get_db_path()
    resolved.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(resolved), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path | str | None = None, seed: bool = True) -> None:
    """Inicializa las tablas de SQLite, aplica migraciones seguras y carga datos iniciales."""
    with get_connection(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                category TEXT NOT NULL,
                price REAL NOT NULL CHECK (price >= 0),
                stock INTEGER NOT NULL CHECK (stock >= 0),
                min_stock INTEGER NOT NULL CHECK (min_stock >= 0),
                unit TEXT NOT NULL DEFAULT 'unidades',
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT NOT NULL DEFAULT 'Cliente General',
                payment_method TEXT NOT NULL DEFAULT 'Efectivo',
                total REAL NOT NULL CHECK (total >= 0),
                status TEXT NOT NULL DEFAULT 'Completado',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS order_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL CHECK (quantity > 0),
                unit_price REAL NOT NULL CHECK (unit_price >= 0),
                subtotal REAL NOT NULL CHECK (subtotal >= 0),
                FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
                FOREIGN KEY (product_id) REFERENCES products(id)
            );

            CREATE TABLE IF NOT EXISTS inventory_alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NOT NULL,
                alert_level TEXT NOT NULL,
                stock_at_alert INTEGER NOT NULL,
                min_stock INTEGER NOT NULL,
                message TEXT NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                resolved_at TEXT,
                FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS cash_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                opening_amount REAL NOT NULL CHECK (opening_amount >= 0),
                closing_amount REAL,
                expected_cash REAL,
                status TEXT NOT NULL DEFAULT 'Abierta',
                notes TEXT DEFAULT '',
                opened_at TEXT NOT NULL,
                closed_at TEXT
            );

            CREATE INDEX IF NOT EXISTS idx_order_items_order ON order_items(order_id);
            CREATE INDEX IF NOT EXISTS idx_order_items_product ON order_items(product_id);
            CREATE INDEX IF NOT EXISTS idx_alerts_active ON inventory_alerts(product_id, is_active);
            """
        )

        # Migración segura si la tabla orders ya existía sin payment_method
        cols = {row["name"] for row in conn.execute("PRAGMA table_info(orders)").fetchall()}
        if "payment_method" not in cols:
            conn.execute(
                "ALTER TABLE orders ADD COLUMN payment_method TEXT NOT NULL DEFAULT 'Efectivo'"
            )

        if seed:
            seed_initial_data(conn)


def seed_initial_data(conn: sqlite3.Connection) -> None:
    """Carga catálogo realista de cafetería e historial inicial de ventas si no hay datos."""
    count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    if count > 0:
        return

    now = _now_iso()
    products = [
        ("Espresso Doble", "Café Caliente", 8.50, 42, 15, "tazas", now),
        ("Cappuccino Clásico", "Café Caliente", 11.00, 12, 15, "tazas", now),
        ("Latte Vainilla", "Café Caliente", 12.50, 28, 12, "tazas", now),
        ("Americano", "Café Caliente", 7.50, 35, 12, "tazas", now),
        ("Cold Brew", "Café Frío", 13.00, 8, 10, "vasos", now),
        ("Frappé Mocha", "Café Frío", 15.00, 22, 10, "vasos", now),
        ("Matcha Latte", "Té e Infusiones", 14.00, 18, 8, "tazas", now),
        ("Té Chai Especiado", "Té e Infusiones", 10.50, 5, 8, "tazas", now),
        ("Croissant de Mantequilla", "Repostería", 9.00, 10, 12, "unidades", now),
        ("Cheesecake de Maracuyá", "Repostería", 16.00, 14, 6, "porciones", now),
        ("Brownie Artesanal", "Repostería", 11.50, 20, 8, "porciones", now),
        ("Muffin de Arándanos", "Repostería", 9.50, 25, 10, "unidades", now),
    ]
    conn.executemany(
        """
        INSERT INTO products (name, category, price, stock, min_stock, unit, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        products,
    )

    product_map = {
        row["name"]: (row["id"], row["price"])
        for row in conn.execute("SELECT id, name, price FROM products").fetchall()
    }

    base_dt = datetime.now()
    sample_orders = [
        (6, "Lucía Fernández", "Tarjeta", [("Cappuccino Clásico", 2), ("Croissant de Mantequilla", 2)]),
        (6, "Carlos Mendoza", "Efectivo", [("Espresso Doble", 1), ("Brownie Artesanal", 1)]),
        (5, "Andrea Quispe", "Yape / Plin", [("Latte Vainilla", 2), ("Cheesecake de Maracuyá", 1)]),
        (5, "Mateo Rojas", "Efectivo", [("Cold Brew", 2), ("Croissant de Mantequilla", 1)]),
        (4, "Sofía Paredes", "Tarjeta", [("Cappuccino Clásico", 3), ("Muffin de Arándanos", 2)]),
        (4, "Diego Torres", "Efectivo", [("Americano", 2), ("Brownie Artesanal", 1)]),
        (3, "Valeria Castro", "Yape / Plin", [("Frappé Mocha", 2), ("Cheesecake de Maracuyá", 2)]),
        (3, "Javier Morales", "Efectivo", [("Cappuccino Clásico", 2), ("Espresso Doble", 2)]),
        (2, "Camila Vargas", "Tarjeta", [("Latte Vainilla", 3), ("Croissant de Mantequilla", 3)]),
        (2, "Sebastián Díaz", "Yape / Plin", [("Cold Brew", 3), ("Té Chai Especiado", 1)]),
        (1, "Paula Herrera", "Efectivo", [("Cappuccino Clásico", 2), ("Frappé Mocha", 1)]),
        (1, "Andrés Silva", "Tarjeta", [("Americano", 3), ("Croissant de Mantequilla", 2)]),
        (0, "Elena Ramírez", "Yape / Plin", [("Latte Vainilla", 2), ("Matcha Latte", 1)]),
        (0, "Gabriel Núñez", "Efectivo", [("Cappuccino Clásico", 1), ("Cold Brew", 2)]),
    ]

    for days_ago, customer, pay_method, items in sample_orders:
        created_at = (base_dt - timedelta(days=days_ago, hours=(days_ago % 5) + 1)).strftime(
            "%Y-%m-%d %H:%M:%S"
        )
        total = sum(product_map[name][1] * qty for name, qty in items)
        cur = conn.execute(
            """
            INSERT INTO orders (customer_name, payment_method, total, status, created_at)
            VALUES (?, ?, ?, 'Completado', ?)
            """,
            (customer, pay_method, round(total, 2), created_at),
        )
        order_id = cur.lastrowid
        for name, qty in items:
            pid, price = product_map[name]
            conn.execute(
                """
                INSERT INTO order_items (order_id, product_id, quantity, unit_price, subtotal)
                VALUES (?, ?, ?, ?, ?)
                """,
                (order_id, pid, qty, price, round(price * qty, 2)),
            )

    low_rows = conn.execute(
        "SELECT id, name, stock, min_stock FROM products WHERE stock <= min_stock"
    ).fetchall()
    for row in low_rows:
        level = "CRÍTICO" if row["stock"] == 0 else "BAJO"
        msg = (
            f"Stock {level.lower()} para '{row['name']}': "
            f"{row['stock']} disponibles (mínimo requerido: {row['min_stock']})."
        )
        conn.execute(
            """
            INSERT INTO inventory_alerts
                (product_id, alert_level, stock_at_alert, min_stock, message, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, 1, ?)
            """,
            (row["id"], level, row["stock"], row["min_stock"], msg, now),
        )
