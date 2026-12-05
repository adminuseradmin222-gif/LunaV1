"""Pruebas de pedidos, cálculo de importes, descuento y validación de stock."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.inventory import InsufficientStockError, get_product, list_products, restock_product
from src.orders import calculate_order_total, create_order, get_order_details, list_orders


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
