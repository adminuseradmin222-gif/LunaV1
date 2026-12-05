"""Aplicación web principal de Luna Coffe Atelier en Streamlit."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from src.ai_assistant import (
    ask_admin_assistant,
    generate_smart_restock_recommendations,
)
from src.analytics import (
    get_daily_sales,
    get_dashboard_kpis,
    get_sales_by_category,
    get_top_selling_products,
)
from src.automation import (
    format_restock_report_markdown,
    generate_restock_report,
    get_active_alerts,
    sync_inventory_alerts,
)
from src.config import get_openai_api_key
from src.database import init_db
from src.inventory import (
    InsufficientStockError,
    add_product,
    list_products,
    restock_product,
    update_product_stock,
)
from src.orders import (
    calculate_order_total,
    create_order,
    get_order_details,
    list_orders,
)

st.set_page_config(
    page_title="Luna Coffe Atelier | Gestión Inteligente",
    page_icon="☕",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Inicializar base de datos SQLite al arrancar
init_db()

# Estilos CSS coherentes con una cafetería moderna
st.markdown(
    """
    <style>
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2rem;
    }
    .brand-header {
        background: linear-gradient(135deg, #3E2723 0%, #6D4C41 100%);
        color: #FAF6F0;
        padding: 1.1rem 1.4rem;
        border-radius: 12px;
        margin-bottom: 1.2rem;
        box-shadow: 0 4px 12px rgba(62, 39, 35, 0.12);
    }
    .brand-header h1 {
        margin: 0;
        font-size: 1.75rem;
        color: #FAF6F0;
    }
    .brand-header p {
        margin: 0.25rem 0 0 0;
        font-size: 0.95rem;
        color: #EADBC8;
    }
    div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #E6D7C3;
        padding: 0.9rem 1rem;
        border-radius: 10px;
        box-shadow: 0 2px 6px rgba(44, 30, 22, 0.05);
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def _stock_status_label(stock: int, min_stock: int) -> str:
    if stock == 0:
        return "🔴 CRÍTICO"
    if stock <= min_stock:
        return "🟠 BAJO"
    return "🟢 OK"


def render_sidebar() -> str:
    with st.sidebar:
        st.markdown("## ☕ Luna Coffe Atelier")
        st.caption("Sistema de Gestión Comercial e IA")
        st.divider()

        page = st.radio(
            "Navegación",
            [
                "📊 Dashboard",
                "🧾 Gestión de Pedidos",
                "📦 Inventario y Automatización",
                "🤖 Asistente IA y Reposición",
            ],
            label_visibility="collapsed",
        )

        st.divider()
        alerts = get_active_alerts()
        if alerts:
            st.warning(f"⚠️ {len(alerts)} alerta(s) de stock bajo")
        else:
            st.success("✅ Inventario saludable")

        if get_openai_api_key():
            st.caption("🤖 OpenAI API: Configurada")
        else:
            st.caption("🤖 OpenAI API: Sin clave (OPENAI_API_KEY)")

    return page


def render_dashboard() -> None:
    st.markdown(
        """
        <div class="brand-header">
            <h1>☕ Panel Administrativo Luna Coffe Atelier</h1>
            <p>Monitoreo en tiempo real de ventas, pedidos, inventario y alertas automatizadas</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    kpis = get_dashboard_kpis()
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Ventas Totales", f"S/ {kpis['total_sales']:,.2f}")
    col2.metric("Pedidos Registrados", f"{kpis['total_orders']}")
    col3.metric("Ticket Promedio", f"S/ {kpis['avg_ticket']:,.2f}")
    col4.metric(
        "Productos con Stock Bajo",
        f"{kpis['low_stock_count']}",
        delta=f"{kpis['active_alerts_count']} alertas activas",
        delta_color="inverse",
    )

    alerts = get_active_alerts()
    if alerts:
        with st.expander(f"⚠️ Alertas Activas de Inventario ({len(alerts)})", expanded=True):
            for alert in alerts:
                if alert["alert_level"] == "CRÍTICO":
                    st.error(f"**{alert['alert_level']}** — {alert['message']}")
                else:
                    st.warning(f"**{alert['alert_level']}** — {alert['message']}")

    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        st.subheader("📈 Tendencia de Ventas Diarias")
        daily_sales = get_daily_sales()
        if daily_sales:
            df_daily = pd.DataFrame(daily_sales)
            fig_daily = px.area(
                df_daily,
                x="sale_date",
                y="revenue",
                markers=True,
                labels={"sale_date": "Fecha", "revenue": "Ingresos (S/)"},
                color_discrete_sequence=["#8B4513"],
            )
            fig_daily.update_layout(height=340, margin=dict(l=10, r=10, t=20, b=10))
            st.plotly_chart(fig_daily, use_container_width=True)
        else:
            st.info("Aún no hay ventas registradas.")

    with chart_col2:
        st.subheader("🏆 Productos Más Vendidos")
        top_products = get_top_selling_products(limit=6)
        if top_products:
            df_top = pd.DataFrame(top_products)
            fig_top = px.bar(
                df_top.sort_values("units_sold", ascending=True),
                x="units_sold",
                y="name",
                orientation="h",
                text="units_sold",
                labels={"units_sold": "Unidades vendidas", "name": "Producto"},
                color="revenue",
                color_continuous_scale=["#D7B899", "#6F4E37"],
            )
            fig_top.update_layout(
                height=340,
                margin=dict(l=10, r=10, t=20, b=10),
                coloraxis_showscale=False,
            )
            st.plotly_chart(fig_top, use_container_width=True)
        else:
            st.info("Sin datos de productos vendidos.")

    cat_col, inv_col = st.columns([1, 1.5])

    with cat_col:
        st.subheader("🍰 Ingresos por Categoría")
        cat_sales = get_sales_by_category()
        if cat_sales:
            df_cat = pd.DataFrame(cat_sales)
            fig_cat = px.pie(
                df_cat,
                names="category",
                values="revenue",
                hole=0.45,
                color_discrete_sequence=["#6F4E37", "#A67B5B", "#C89D7C", "#4A2C2A"],
            )
            fig_cat.update_layout(height=320, margin=dict(l=10, r=10, t=20, b=10))
            st.plotly_chart(fig_cat, use_container_width=True)

    with inv_col:
        st.subheader("📋 Estado Actual del Inventario")
        products = list_products()
        df_inv = pd.DataFrame(products)
        if not df_inv.empty:
            df_inv["Estado"] = df_inv.apply(
                lambda r: _stock_status_label(int(r["stock"]), int(r["min_stock"])),
                axis=1,
            )
            view_df = df_inv[["name", "category", "stock", "min_stock", "price", "Estado"]].rename(
                columns={
                    "name": "Producto",
                    "category": "Categoría",
                    "stock": "Stock",
                    "min_stock": "Mínimo",
                    "price": "Precio (S/)",
                }
            )
            st.dataframe(view_df, use_container_width=True, hide_index=True, height=300)


def render_orders() -> None:
    st.markdown(
        """
        <div class="brand-header">
            <h1>🧾 Gestión de Pedidos</h1>
            <p>Registro de ventas, validación automática de stock y descuento inmediato de inventario</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if "cart" not in st.session_state:
        st.session_state["cart"] = []

    products = list_products()
    available_products = [p for p in products if p["stock"] > 0]

    left_col, right_col = st.columns([1.15, 1])

    with left_col:
        st.subheader("➕ Nuevo Pedido")
        if not available_products:
            st.error("No hay productos con stock disponible en este momento.")
        else:
            product_options = {
                f"{p['name']} — S/ {p['price']:.2f} (Stock: {p['stock']} {p['unit']})": p
                for p in available_products
            }
            selected_label = st.selectbox("Seleccionar producto", list(product_options.keys()))
            selected_prod = product_options[selected_label]

            qty = st.number_input(
                "Cantidad",
                min_value=1,
                max_value=max(1, int(selected_prod["stock"])),
                value=1,
                step=1,
            )

            if st.button("Agregar al pedido", use_container_width=True):
                existing = next(
                    (item for item in st.session_state["cart"] if item["product_id"] == selected_prod["id"]),
                    None,
                )
                if existing:
                    existing["quantity"] += int(qty)
                else:
                    st.session_state["cart"].append(
                        {"product_id": selected_prod["id"], "quantity": int(qty)}
                    )
                st.rerun()

        st.markdown("#### 🛒 Detalle del Pedido Actual")
        if st.session_state["cart"]:
            summary = calculate_order_total(st.session_state["cart"])
            cart_df = pd.DataFrame(summary["items"]).rename(
                columns={
                    "name": "Producto",
                    "quantity": "Cantidad",
                    "unit_price": "Precio Unit. (S/)",
                    "subtotal": "Subtotal (S/)",
                    "available_stock": "Stock Disp.",
                }
            )
            st.dataframe(
                cart_df[["Producto", "Cantidad", "Precio Unit. (S/)", "Subtotal (S/)", "Stock Disp."]],
                use_container_width=True,
                hide_index=True,
            )
            st.markdown(f"### Total a pagar: **S/ {summary['total']:,.2f}**")

            customer_name = st.text_input("Nombre del cliente", value="Cliente General")
            btn_col1, btn_col2 = st.columns(2)
            with btn_col1:
                if st.button("✅ Confirmar y Registrar Pedido", type="primary", use_container_width=True):
                    try:
                        order_res = create_order(
                            items=st.session_state["cart"],
                            customer_name=customer_name,
                        )
                        st.session_state["cart"] = []
                        st.success(
                            f"Pedido #{order_res['order_id']} registrado por S/ {order_res['total']:.2f}. "
                            f"Inventario actualizado automáticamente."
                        )
                        if order_res["alert_summary"]["new_alerts"] > 0:
                            st.warning(
                                f"⚠️ Se generaron {order_res['alert_summary']['new_alerts']} "
                                "nueva(s) alerta(s) de stock bajo."
                            )
                    except InsufficientStockError as exc:
                        st.error(f"No se pudo completar el pedido: {exc}")
                    except ValueError as exc:
                        st.error(str(exc))
            with btn_col2:
                if st.button("🗑️ Vaciar carrito", use_container_width=True):
                    st.session_state["cart"] = []
                    st.rerun()
        else:
            st.info("Agrega productos desde el selector superior para armar un pedido.")

    with right_col:
        st.subheader("📜 Historial Reciente de Pedidos")
        orders = list_orders(limit=25)
        if orders:
            df_orders = pd.DataFrame(orders).rename(
                columns={
                    "id": "ID",
                    "customer_name": "Cliente",
                    "total": "Total (S/)",
                    "total_items": "Ítems",
                    "status": "Estado",
                    "created_at": "Fecha",
                }
            )
            st.dataframe(
                df_orders[["ID", "Cliente", "Ítems", "Total (S/)", "Fecha"]],
                use_container_width=True,
                hide_index=True,
                height=320,
            )

            selected_order_id = st.selectbox(
                "Consultar detalle de pedido #",
                [o["id"] for o in orders],
            )
            details = get_order_details(int(selected_order_id))
            if details:
                df_det = pd.DataFrame(details).rename(
                    columns={
                        "product_name": "Producto",
                        "quantity": "Cant.",
                        "unit_price": "Precio Unit.",
                        "subtotal": "Subtotal",
                    }
                )
                st.dataframe(
                    df_det[["Producto", "Cant.", "Precio Unit.", "Subtotal"]],
                    use_container_width=True,
                    hide_index=True,
                )
        else:
            st.info("No hay pedidos registrados.")


def render_inventory_automation() -> None:
    st.markdown(
        """
        <div class="brand-header">
            <h1>📦 Inventario y Automatización</h1>
            <p>Control de existencias, alertas automáticas de stock mínimo y reporte de reposición</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    alerts = get_active_alerts()
    if alerts:
        st.subheader(f"🚨 Alertas Automáticas Activas ({len(alerts)})")
        for alert in alerts:
            if alert["alert_level"] == "CRÍTICO":
                st.error(f"**{alert['alert_level']}** — {alert['message']}")
            else:
                st.warning(f"**{alert['alert_level']}** — {alert['message']}")
    else:
        st.success("✅ No hay alertas activas. Todos los productos superan su stock mínimo.")

    st.divider()
    filter_col1, filter_col2 = st.columns([1, 1])
    with filter_col1:
        categories = ["Todas", "Café Caliente", "Café Frío", "Té e Infusiones", "Repostería"]
        selected_cat = st.selectbox("Filtrar por categoría", categories)
    with filter_col2:
        only_low = st.checkbox("Mostrar solo productos con stock bajo o crítico", value=False)

    products = list_products(category=selected_cat, only_low_stock=only_low)
    df_prod = pd.DataFrame(products)
    if not df_prod.empty:
        df_prod["Estado"] = df_prod.apply(
            lambda r: _stock_status_label(int(r["stock"]), int(r["min_stock"])),
            axis=1,
        )
        st.dataframe(
            df_prod[["id", "name", "category", "price", "stock", "min_stock", "unit", "Estado"]].rename(
                columns={
                    "id": "ID",
                    "name": "Producto",
                    "category": "Categoría",
                    "price": "Precio (S/)",
                    "stock": "Stock Actual",
                    "min_stock": "Stock Mínimo",
                    "unit": "Unidad",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No se encontraron productos con el filtro seleccionado.")

    st.divider()
    act_col1, act_col2 = st.columns(2)

    all_products = list_products()
    with act_col1:
        st.subheader("🔄 Reponer o Ajustar Stock")
        if all_products:
            prod_map = {f"{p['name']} (Actual: {p['stock']} {p['unit']})": p for p in all_products}
            chosen_label = st.selectbox("Producto a actualizar", list(prod_map.keys()))
            chosen_prod = prod_map[chosen_label]

            mode = st.radio("Modo de actualización", ["Sumar reposición", "Fijar stock exacto"], horizontal=True)
            if mode == "Sumar reposición":
                qty_add = st.number_input("Unidades a ingresar", min_value=1, value=10, step=1)
                if st.button("Registrar reposición", type="primary", use_container_width=True):
                    updated = restock_product(chosen_prod["id"], int(qty_add))
                    st.success(
                        f"Stock actualizado para {updated['name']}: {updated['stock']} {updated['unit']}."
                    )
                    st.rerun()
            else:
                new_qty = st.number_input(
                    "Nuevo stock total", min_value=0, value=int(chosen_prod["stock"]), step=1
                )
                if st.button("Guardar ajuste de stock", type="primary", use_container_width=True):
                    updated = update_product_stock(chosen_prod["id"], int(new_qty))
                    st.success(
                        f"Stock fijado para {updated['name']}: {updated['stock']} {updated['unit']}."
                    )
                    st.rerun()

    with act_col2:
        st.subheader("➕ Registrar Nuevo Producto")
        with st.form("add_product_form", clear_on_submit=True):
            new_name = st.text_input("Nombre del producto")
            new_cat = st.selectbox(
                "Categoría", ["Café Caliente", "Café Frío", "Té e Infusiones", "Repostería"]
            )
            c1, c2, c3 = st.columns(3)
            new_price = c1.number_input("Precio (S/)", min_value=0.5, value=10.0, step=0.5)
            new_stock = c2.number_input("Stock inicial", min_value=0, value=20, step=1)
            new_min = c3.number_input("Stock mínimo", min_value=0, value=8, step=1)
            new_unit = st.text_input("Unidad", value="unidades")

            submitted = st.form_submit_button("Guardar producto", use_container_width=True)
            if submitted:
                try:
                    add_product(new_name, new_cat, new_price, int(new_stock), int(new_min), new_unit)
                    sync_inventory_alerts()
                    st.success(f"Producto '{new_name}' agregado correctamente.")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Error al registrar producto: {exc}")

    st.divider()
    st.subheader("📄 Reporte Automatizado de Reposición")
    if st.button("⚙️ Ejecutar análisis automático de alertas y reposición"):
        res = sync_inventory_alerts()
        st.info(
            f"Verificación completada: {res['active_alerts']} alertas activas, "
            f"{res['new_alerts']} nuevas, {res['resolved_alerts']} resueltas."
        )

    report = generate_restock_report()
    if report:
        df_rep = pd.DataFrame(report).rename(
            columns={
                "priority": "Prioridad",
                "name": "Producto",
                "category": "Categoría",
                "current_stock": "Stock Actual",
                "min_stock": "Stock Mínimo",
                "deficit_to_min": "Déficit al Mín.",
                "total_sold": "Unid. Vendidas",
                "suggested_restock_qty": "Reposición Sugerida",
                "unit": "Unidad",
            }
        )
        st.dataframe(
            df_rep[
                [
                    "Prioridad",
                    "Producto",
                    "Categoría",
                    "Stock Actual",
                    "Stock Mínimo",
                    "Unid. Vendidas",
                    "Reposición Sugerida",
                    "Unidad",
                ]
            ],
            use_container_width=True,
            hide_index=True,
        )

        dl_col1, dl_col2 = st.columns(2)
        with dl_col1:
            md_text = format_restock_report_markdown(report)
            st.download_button(
                "⬇️ Descargar Reporte (.md)",
                data=md_text,
                file_name="reporte_reposicion_luna_coffe_atelier.md",
                mime="text/markdown",
                use_container_width=True,
            )
        with dl_col2:
            csv_data = df_rep.to_csv(index=False).encode("utf-8")
            st.download_button(
                "⬇️ Descargar Reporte (.csv)",
                data=csv_data,
                file_name="reporte_reposicion_luna_coffe_atelier.csv",
                mime="text/csv",
                use_container_width=True,
            )
    else:
        st.success("No hay productos que requieran reposición en este momento.")


def render_ai_assistant() -> None:
    st.markdown(
        """
        <div class="brand-header">
            <h1>🤖 Asistente Administrativo IA y Reposición Inteligente</h1>
            <p>Análisis de ventas e inventario con OpenAI basado exclusivamente en datos reales de SQLite</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab1, tab2 = st.tabs(["💬 Consultas Administrativas (IA)", "🚚 Reposición Inteligente (Innovación)"])

    with tab1:
        st.markdown("#### Consultas rápidas sugeridas")
        preset_questions = [
            "¿Cuáles son los productos más vendidos?",
            "¿Qué productos necesitan reposición?",
            "¿Qué productos tienen menor movimiento?",
            "¿Qué recomendaciones ayudarían a mejorar las ventas?",
        ]
        q_cols = st.columns(2)
        selected_preset = None
        for idx, q in enumerate(preset_questions):
            if q_cols[idx % 2].button(q, use_container_width=True):
                selected_preset = q

        with st.form("ai_query_form"):
            custom_q = st.text_input(
                "O escribe tu propia consulta administrativa:",
                placeholder="Ej. ¿Cómo está el rendimiento de la categoría Repostería?",
            )
            ask_btn = st.form_submit_button("Analizar con IA", type="primary")

        question_to_run = selected_preset or (custom_q if ask_btn else None)

        if question_to_run:
            with st.spinner("Consultando datos de SQLite y analizando con OpenAI..."):
                response = ask_admin_assistant(question_to_run)

            st.markdown(f"**Consulta:** {question_to_run}")
            if response["ok"]:
                st.markdown(response["content"])
                st.caption(f"Modelo utilizado: `{response['model']}`")
            else:
                st.error(response["error"])

            if response.get("context"):
                with st.expander("🔍 Ver datos reales de SQLite enviados al modelo"):
                    st.json(response["context"])

    with tab2:
        st.markdown(
            "Este módulo combina **historial de ventas**, **existencias actuales**, "
            "**stock mínimo** y **análisis de IA** para recomendar qué productos reponer primero."
        )

        report = generate_restock_report()
        if report:
            df_rep = pd.DataFrame(report)
            st.dataframe(
                df_rep[
                    [
                        "priority",
                        "name",
                        "current_stock",
                        "min_stock",
                        "total_sold",
                        "suggested_restock_qty",
                        "unit",
                    ]
                ].rename(
                    columns={
                        "priority": "Prioridad",
                        "name": "Producto",
                        "current_stock": "Stock Actual",
                        "min_stock": "Stock Mínimo",
                        "total_sold": "Histórico Vendido",
                        "suggested_restock_qty": "Cantidad Sugerida",
                        "unit": "Unidad",
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.success("Todo el inventario está por encima del stock mínimo.")

        if st.button("✨ Generar Recomendación Inteligente de Reposición con IA", type="primary"):
            with st.spinner("Combinando rotación de ventas, stock mínimo y análisis IA..."):
                smart_res = generate_smart_restock_recommendations()

            ai_res = smart_res["ai_analysis"]
            if ai_res["ok"]:
                st.markdown(ai_res["content"])
                st.caption(f"Modelo utilizado: `{ai_res['model']}`")
            else:
                st.error(ai_res["error"])


def main() -> None:
    page = render_sidebar()
    if page == "📊 Dashboard":
        render_dashboard()
    elif page == "🧾 Gestión de Pedidos":
        render_orders()
    elif page == "📦 Inventario y Automatización":
        render_inventory_automation()
    elif page == "🤖 Asistente IA y Reposición":
        render_ai_assistant()


if __name__ == "__main__":
    main()
