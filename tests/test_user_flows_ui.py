"""Pruebas de usuario end-to-end sobre la interfaz Streamlit (AppTest)."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest


APP_PATH = Path(__file__).resolve().parent.parent / "app.py"


def _new_app(tmp_path: Path, monkeypatch) -> AppTest:
    db_file = tmp_path / "ui_luna_cafe.db"
    monkeypatch.setenv("DB_PATH", str(db_file))
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    return at


def test_user_flow_dashboard(tmp_path: Path, monkeypatch) -> None:
    at = _new_app(tmp_path, monkeypatch)
    at.run()
    assert not at.exception
    assert len(at.metric) == 4
    labels = [m.label for m in at.metric]
    assert "Ventas Totales" in labels
    assert "Pedidos Registrados" in labels


def test_user_flow_create_order_from_ui(tmp_path: Path, monkeypatch) -> None:
    at = _new_app(tmp_path, monkeypatch)
    at.run()

    # Navegar a Gestión de Pedidos
    at.sidebar.radio[0].set_value("🧾 Gestión de Pedidos").run()
    assert not at.exception

    # Abrir caja del turno
    open_btn = next(b for b in at.button if b.label == "Abrir Caja")
    open_btn.click().run()
    assert not at.exception

    # Agregar producto al carrito
    add_btn = next(b for b in at.button if b.label == "Agregar al pedido")
    add_btn.click().run()
    assert not at.exception

    # Incrementar cantidad con botón +1 dentro del carrito
    inc_btn = next(b for b in at.button if b.label == "+1")
    inc_btn.click().run()
    assert not at.exception

    # Decrementar cantidad con botón −1 dentro del carrito
    dec_btn = next(b for b in at.button if b.label == "−1")
    dec_btn.click().run()
    assert not at.exception

    # Confirmar pedido
    customer_input = next(t for t in at.text_input if t.label == "Nombre del cliente")
    customer_input.set_value("Lucía Prueba UI")
    confirm_btn = next(b for b in at.button if b.label == "✅ Confirmar y Registrar Pedido")
    confirm_btn.click().run()

    assert not at.exception
    assert any("Pedido #" in s.value for s in at.success)


def test_user_flow_inventory_and_automation(tmp_path: Path, monkeypatch) -> None:
    at = _new_app(tmp_path, monkeypatch)
    at.run()

    # Navegar a Inventario y Automatización
    at.sidebar.radio[0].set_value("📦 Inventario y Automatización").run()
    assert not at.exception

    # Ejecutar análisis automático
    sync_btn = next(
        b for b in at.button if b.label == "⚙️ Ejecutar análisis automático de alertas y reposición"
    )
    sync_btn.click().run()
    assert not at.exception
    assert any("Verificación completada" in i.value for i in at.info)

    # Registrar reposición
    restock_btn = next(b for b in at.button if b.label == "Registrar reposición")
    restock_btn.click().run()
    assert not at.exception


def test_user_flow_ai_assistant_graceful_without_key(tmp_path: Path, monkeypatch) -> None:
    at = _new_app(tmp_path, monkeypatch)
    at.run()

    # Navegar a Asistente IA y Reposición
    at.sidebar.radio[0].set_value("🤖 Asistente IA y Reposición").run()
    assert not at.exception

    # Consulta rápida sin API key configurada -> debe mostrar error controlado sin romper la app
    q_btn = next(b for b in at.button if b.label == "¿Cuáles son los productos más vendidos?")
    q_btn.click().run()
    assert not at.exception
    assert any("OPENAI_API_KEY" in e.value for e in at.error)

    # Reposición inteligente sin API key -> tampoco debe fallar
    smart_btn = next(
        b for b in at.button if b.label == "✨ Generar Recomendación Inteligente de Reposición con IA"
    )
    smart_btn.click().run()
    assert not at.exception
    assert any("OPENAI_API_KEY" in e.value for e in at.error)
