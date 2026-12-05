"""Pruebas de automatización de alertas, reportes de reposición y consultas SQLite."""

from __future__ import annotations

from pathlib import Path

from src.analytics import (
    get_daily_sales,
    get_dashboard_kpis,
    get_sales_by_category,
    get_slow_moving_products,
    get_top_selling_products,
)
from src.automation import (
    format_restock_report_markdown,
    generate_restock_report,
    get_active_alerts,
    sync_inventory_alerts,
)
from src.database import init_db
from src.inventory import list_products, restock_product
from src.orders import create_order


def test_alerts_generated_and_resolved_automatically(sample_db: Path) -> None:
    products = {p["name"]: p for p in list_products(db_path=sample_db)}
    cro_id = products["Croissant"]["id"]  # stock=6, min_stock=5

    # Al vender 2 Croissants, stock baja a 4 (<= 5), debe generar alerta automática
    create_order([{"product_id": cro_id, "quantity": 2}], db_path=sample_db)

    alerts = get_active_alerts(db_path=sample_db)
    alert_names = {a["product_name"] for a in alerts}
    assert "Croissant" in alert_names
    assert "Cold Brew" in alert_names  # stock=2 <= min_stock=5

    # Al reponer Croissant por encima del mínimo, su alerta se resuelve automáticamente
    restock_product(cro_id, 10, db_path=sample_db)
    alerts_after = get_active_alerts(db_path=sample_db)
    alert_names_after = {a["product_name"] for a in alerts_after}
    assert "Croissant" not in alert_names_after
    assert "Cold Brew" in alert_names_after


def test_restock_report_and_markdown(sample_db: Path) -> None:
    sync_inventory_alerts(db_path=sample_db)
    report = generate_restock_report(db_path=sample_db)
    assert len(report) == 1
    assert report[0]["name"] == "Cold Brew"
    assert report[0]["suggested_restock_qty"] > 0

    md = format_restock_report_markdown(report)
    assert "Cold Brew" in md
    assert "Reporte Automatizado de Reposición" in md


def test_database_seed_and_analytics_queries(tmp_path: Path) -> None:
    db_file = tmp_path / "seeded.db"
    init_db(db_path=db_file, seed=True)

    kpis = get_dashboard_kpis(db_path=db_file)
    assert kpis["total_orders"] > 0
    assert kpis["total_sales"] > 0
    assert kpis["total_products"] >= 10

    top = get_top_selling_products(limit=5, db_path=db_file)
    slow = get_slow_moving_products(limit=5, db_path=db_file)
    daily = get_daily_sales(db_path=db_file)
    cats = get_sales_by_category(db_path=db_file)

    assert len(top) == 5
    assert len(slow) == 5
    assert top[0]["units_sold"] >= slow[0]["units_sold"]
    assert len(daily) > 0
    assert len(cats) > 0
