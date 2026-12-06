"""Pruebas de pedidos, cálculo de importes, descuento y validación de stock."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.inventory import (
    InsufficientStockError,
    get_product,
    list_products,
    restock_product,
    update_product,
)
from src.orders import (
    calculate_order_total,
    cancel_order,
    close_cash_register,
    create_order,
    get_cash_summary,
    get_order_details,
    list_orders,
    open_cash_register,
)


def test_calculate_order_total(sample_db: Path) -> None:
    products = {p["name"]: p for p in list_products(db_path=sample_db)}
    summary = calculate_order_total(
        [
            {"product_id": products["Espresso"]["id"], "quantity": 2},
            {"product_id": products["Croissant"]["id"], "quantity": 3},
        ],
        db_path=sample_db,
    )
    assert summary["total"] == 46.0
    assert len(summary["items"]) == 2


def test_create_order_and_deduct_inventory(sample_db: Path) -> None:
    products = {p["name"]: p for p in list_products(db_path=sample_db)}
    esp_id = products["Espresso"]["id"]
    cro_id = products["Croissant"]["id"]

    result = create_order(
        items=[
            {"product_id": esp_id, "quantity": 3},
            {"product_id": cro_id, "quantity": 2},
        ],
        customer_name="Ana López",
        db_path=sample_db,
    )

    assert result["order_id"] == 1
    assert result["total"] == 44.0
    assert get_product(esp_id, db_path=sample_db)["stock"] == 17
    assert get_product(cro_id, db_path=sample_db)["stock"] == 4

    orders = list_orders(db_path=sample_db)
    assert len(orders) == 1
    assert orders[0]["customer_name"] == "Ana López"

    details = get_order_details(result["order_id"], db_path=sample_db)
    assert len(details) == 2


def test_create_order_insufficient_stock_rolls_back(sample_db: Path) -> None:
    products = {p["name"]: p for p in list_products(db_path=sample_db)}
    esp_id = products["Espresso"]["id"]
    cb_id = products["Cold Brew"]["id"]

    with pytest.raises(InsufficientStockError):
        create_order(
            items=[
                {"product_id": esp_id, "quantity": 2},
                {"product_id": cb_id, "quantity": 10},  # Solo hay 2 en stock
            ],
            db_path=sample_db,
        )

    # Verificar atomicidad: Espresso no debe haberse descontado y no debe existir ningún pedido
    assert get_product(esp_id, db_path=sample_db)["stock"] == 20
    assert list_orders(db_path=sample_db) == []


def test_restock_product_increases_stock(sample_db: Path) -> None:
    products = {p["name"]: p for p in list_products(db_path=sample_db)}
    cb_id = products["Cold Brew"]["id"]

    updated = restock_product(cb_id, 10, db_path=sample_db)
    assert updated["stock"] == 12


def test_cancel_order_restores_stock_and_cash_register_flow(sample_db: Path) -> None:
    products = {p["name"]: p for p in list_products(db_path=sample_db)}
    esp_id = products["Espresso"]["id"]

    session = open_cash_register(100.0, db_path=sample_db)
    order = create_order(
        [{"product_id": esp_id, "quantity": 3}],
        customer_name="Cliente Caja",
        payment_method="Efectivo",
        db_path=sample_db,
    )
    assert get_product(esp_id, db_path=sample_db)["stock"] == 17

    summary = get_cash_summary(session["id"], db_path=sample_db)
    assert summary["cash_sales"] == 24.0
    assert summary["expected_cash"] == 124.0

    cancel_order(order["order_id"], db_path=sample_db)
    assert get_product(esp_id, db_path=sample_db)["stock"] == 20

    closed = close_cash_register(session["id"], closing_amount=100.0, db_path=sample_db)
    assert closed["session"]["status"] == "Cerrada"
    assert closed["total_sales"] == 0.0


def test_update_product_details(sample_db: Path) -> None:
    products = {p["name"]: p for p in list_products(db_path=sample_db)}
    esp_id = products["Espresso"]["id"]
    updated = update_product(esp_id, "Espresso Doble", "Café Caliente", 9.5, 10, "tazas", db_path=sample_db)
    assert updated["name"] == "Espresso Doble"
    assert updated["price"] == 9.5
    assert updated["min_stock"] == 10
