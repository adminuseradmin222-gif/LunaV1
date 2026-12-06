"""Aplicación web principal de Luna Café en Streamlit."""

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
from src.config import get_openai_api_key, get_openai_base_url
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
    page_title="Luna Café | Gestión Inteligente",
    page_icon="🌙",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Inicializar base de datos SQLite al arrancar
init_db()

# Estilos CSS modernos con identidad visual de cafetería artesanal
st.markdown(
    """
    <style>
    .block-container {
        padding-top: 1.3rem;
        padding-bottom: 2.2rem;
    }
    .luna-hero {
        background: linear-gradient(125deg, #2B1B12 0%, #5D3A29 55%, #9C522B 100%);
        color: #FAF6F1;
        padding: 1.35rem 1.7rem;
        border-radius: 16px;
        margin-bottom: 1.35rem;
        box-shadow: 0 8px 24px rgba(43, 27, 18, 0.16);
        border: 1px solid rgba(255, 255, 255, 0.08);
    }
    .luna-hero h1 {
        margin: 0;
        font-size: 1.85rem;
        font-weight: 700;
        letter-spacing: -0.02em;
        color: #FFF9F2;
    }
    .luna-hero p {
        margin: 0.35rem 0 0 0;
        font-size: 0.96rem;
        color: #EADBC8;
    }
    .luna-badge {
        display: inline-block;
        background: rgba(255, 249, 242, 0.14);
        color: #FFE7CC;
        padding: 0.2rem 0.65rem;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        margin-bottom: 0.45rem;
    }
    div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #E6D8C8;
        border-left: 4px solid #9C522B;
        padding: 1rem 1.1rem;
        border-radius: 12px;
        box-shadow: 0 3px 10px rgba(43, 27, 18, 0.05);
    }
    .product-card {
        background: #FFFFFF;
        border: 1px solid #E6D8C8;
        border-radius: 12px;
        padding: 0.85rem 1rem;
        margin-bottom: 0.55rem;
        box-shadow: 0 2px 6px rgba(43, 27, 18, 0.04);
    }
    .product-card-title {
        font-weight: 700;
        font-size: 0.98rem;
        color: #2B1B12;
        margin-bottom: 0.15rem;
    }
    .product-card-meta {
        font-size: 0.84rem;
        color: #6B5344;
    }
    .sidebar-brand {
        text-align: center;
        padding: 0.5rem 0 0.8rem 0;
    }
    .sidebar-brand h2 {
        margin: 0.2rem 0 0 0;
        color: #2B1B12;
        font-size: 1.4rem;
    }
    .stButton > button {
        border-radius: 10px;
        font-weight: 600;
        transition: all 0.15s ease-in-out;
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


def _hero(badge: str, title: str, subtitle: str) -> None:
    st.markdown(
        f"""
        <div class="luna-hero">
            <div class="luna-badge">{badge}</div>
            <h1>{title}</h1>
            <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _add_to_cart(product_id: int, quantity: int, max_stock: int) -> None:
    if "cart" not in st.session_state:
        st.session_state["cart"] = []
    existing = next(
        (item for item in st.session_state["cart"] if item["product_id"] == product_id),
        None,
    )
    if existing:
        existing["quantity"] = min(max_stock, existing["quantity"] + int(quantity))
    else:
        st.session_state["cart"].append(
            {"product_id": product_id, "quantity": min(max_stock, int(quantity))}
        )


def render_sidebar() -> str:
    with st.sidebar:
        st.markdown(
            """
            <div class="sidebar-brand">
                <div style="font-size:2.1rem;">🌙☕</div>
                <h2>Luna Café</h2>
                <div style="font-size:0.82rem; color:#6B5344;">Gestión Comercial &amp; IA</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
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
        kpis = get_dashboard_kpis()
        st.caption(f"💰 Ventas acumuladas: **S/ {kpis['total_sales']:,.2f}**")
        st.caption(f"🧾 Pedidos registrados: **{kpis['total_orders']}**")

        alerts = get_active_alerts()
        if alerts:
            st.warning(f"⚠️ {len(alerts)} alerta(s) de stock bajo")
        else:
            st.success("✅ Inventario saludable")

        if get_openai_api_key() or get_openai_base_url():
            st.caption("🤖 Motor IA: Listo")
        else:
            st.caption("🤖 Motor IA: Sin clave configurada")

    return page


def render_dashboard() -> None:
    _hero(
        "PANEL EN TIEMPO REAL",
        "🌙 Luna Café — Dashboard Administrativo",
        "Monitoreo en vivo de ventas, pedidos, rotación de productos y alertas automáticas",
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
            alert_cols = st.columns(min(3, len(alerts)))
            for idx, alert in enumerate(alerts):
                with alert_cols[idx % len(alert_cols)]:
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
                color_discrete_sequence=["#9C522B"],
            )
            fig_daily.update_traces(fillcolor="rgba(156, 82, 43, 0.18)")
            fig_daily.update_layout(
                height=340,
                margin=dict(l=10, r=10, t=20, b=10),
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
            )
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
                color_continuous_scale=["#E6C7A8", "#9C522B", "#4A2C1D"],
            )
            fig_top.update_layout(
                height=340,
                margin=dict(l=10, r=10, t=20, b=10),
                coloraxis_showscale=False,
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
            )
            st.plotly_chart(fig_top, use_container_width=True)
        else:
            st.info("Sin datos de productos vendidos.")

    cat_col, inv_col = st.columns([1, 1.55])

    with cat_col:
        st.subheader("🍰 Ingresos por Categoría")
        cat_sales = get_sales_by_category()
        if cat_sales:
            df_cat = pd.DataFrame(cat_sales)
            fig_cat = px.pie(
                df_cat,
                names="category",
                values="revenue",
                hole=0.5,
                color_discrete_sequence=["#4A2C1D", "#9C522B", "#C88A5B", "#E2B893"],
            )
            fig_cat.update_layout(
                height=330,
                margin=dict(l=10, r=10, t=20, b=10),
                paper_bgcolor="rgba(0,0,0,0)",
            )
            st.plotly_chart(fig_cat, use_container_width=True)

    with inv_col:
        h_col1, h_col2 = st.columns([2, 1])
        h_col1.subheader("📋 Estado Actual del Inventario")
        cat_filter = h_col2.selectbox(
            "Categoría",
            ["Todas", "Café Caliente", "Café Frío", "Té e Infusiones", "Repostería"],
            label_visibility="collapsed",
        )
        products = list_products(category=cat_filter)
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
    _hero(
        "PUNTO DE VENTA",
        "🧾 Gestión de Pedidos",
        "Agrega productos con un clic, ajusta cantidades en vivo y descuenta el inventario automáticamente",
    )

    if "cart" not in st.session_state:
        st.session_state["cart"] = []

    products = list_products()
    available_products = [p for p in products if p["stock"] > 0]

    left_col, right_col = st.columns([1.25, 1])

    with left_col:
        st.subheader("☕ Catálogo Rápido")
        if not available_products:
            st.error("No hay productos con stock disponible en este momento.")
        else:
            cat_tabs = st.radio(
                "Filtrar carta",
                ["Todas", "Café Caliente", "Café Frío", "Té e Infusiones", "Repostería"],
                horizontal=True,
                label_visibility="collapsed",
            )
            filtered_avail = [
                p for p in available_products if cat_tabs == "Todas" or p["category"] == cat_tabs
            ]

            grid_cols = st.columns(2)
            for idx, prod in enumerate(filtered_avail):
                with grid_cols[idx % 2]:
                    badge = "🟠 Bajo" if prod["stock"] <= prod["min_stock"] else "🟢 Disp."
                    st.markdown(
                        f"""
                        <div class="product-card">
                            <div class="product-card-title">{prod['name']}</div>
                            <div class="product-card-meta">
                                <b>S/ {prod['price']:.2f}</b> · {badge}: {prod['stock']} {prod['unit']}
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    if st.button(f"➕ Agregar {prod['name']}", key=f"quick_{prod['id']}", use_container_width=True):
                        _add_to_cart(prod["id"], 1, int(prod["stock"]))
                        st.rerun()

            with st.expander("➕ Agregar por cantidad específica"):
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
                    _add_to_cart(selected_prod["id"], int(qty), int(selected_prod["stock"]))
                    st.rerun()

    with right_col:
        st.subheader("🛒 Pedido Actual")
        if st.session_state["cart"]:
            summary = calculate_order_total(st.session_state["cart"])
            for item in summary["items"]:
                c_name, c_minus, c_qty, c_plus, c_sub, c_del = st.columns([2.6, 0.7, 0.7, 0.7, 1.3, 0.7])
                c_name.markdown(f"**{item['name']}**")
                if c_minus.button("➖", key=f"dec_{item['product_id']}"):
                    for c in st.session_state["cart"]:
                        if c["product_id"] == item["product_id"]:
                            c["quantity"] -= 1
                    st.session_state["cart"] = [c for c in st.session_state["cart"] if c["quantity"] > 0]
                    st.rerun()
                c_qty.markdown(f"<div style='text-align:center; padding-top:6px;'><b>{item['quantity']}</b></div>", unsafe_allow_html=True)
                if c_plus.button("➕", key=f"inc_{item['product_id']}"):
                    _add_to_cart(item["product_id"], 1, item["available_stock"])
                    st.rerun()
                c_sub.markdown(f"<div style='padding-top:6px;'>S/ {item['subtotal']:.2f}</div>", unsafe_allow_html=True)
                if c_del.button("✕", key=f"rem_{item['product_id']}"):
                    st.session_state["cart"] = [
                        c for c in st.session_state["cart"] if c["product_id"] != item["product_id"]
                    ]
                    st.rerun()

            st.divider()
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
            st.info("Selecciona productos de la carta para armar un pedido.")

        st.divider()
        st.subheader("📜 Historial Reciente")
        orders = list_orders(limit=15)
        if orders:
            df_orders = pd.DataFrame(orders).rename(
                columns={
                    "id": "ID",
                    "customer_name": "Cliente",
                    "total": "Total (S/)",
                    "total_items": "Ítems",
                    "created_at": "Fecha",
                }
            )
            st.dataframe(
                df_orders[["ID", "Cliente", "Ítems", "Total (S/)", "Fecha"]],
                use_container_width=True,
                hide_index=True,
                height=240,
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


def render_inventory_automation() -> None:
    _hero(
        "CONTROL Y AUTOMATIZACIÓN",
        "📦 Inventario y Alertas Automáticas",
        "Seguimiento de existencias, detección de stock mínimo y reportes de reposición en un clic",
    )

    alerts = get_active_alerts()
    if alerts:
        st.subheader(f"🚨 Alertas Automáticas Activas ({len(alerts)})")
        cols = st.columns(min(3, len(alerts)))
        for idx, alert in enumerate(alerts):
            with cols[idx % len(cols)]:
                if alert["alert_level"] == "CRÍTICO":
                    st.error(f"**{alert['alert_level']}** — {alert['message']}")
                else:
                    st.warning(f"**{alert['alert_level']}** — {alert['message']}")
    else:
        st.success("✅ No hay alertas activas. Todos los productos superan su stock mínimo.")

    st.divider()
    f1, f2, f3 = st.columns([1.2, 1, 1])
    search_term = f1.text_input("🔍 Buscar producto", placeholder="Ej. Cappuccino, Croissant...")
    selected_cat = f2.selectbox(
        "Filtrar por categoría",
        ["Todas", "Café Caliente", "Café Frío", "Té e Infusiones", "Repostería"],
    )
    only_low = f3.checkbox("Solo stock bajo o crítico", value=False)

    products = list_products(category=selected_cat, only_low_stock=only_low)
    if search_term.strip():
        q = search_term.strip().lower()
        products = [p for p in products if q in p["name"].lower() or q in p["category"].lower()]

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
                file_name="reporte_reposicion_luna_cafe.md",
                mime="text/markdown",
                use_container_width=True,
            )
        with dl_col2:
            csv_data = df_rep.to_csv(index=False).encode("utf-8")
            st.download_button(
                "⬇️ Descargar Reporte (.csv)",
                data=csv_data,
                file_name="reporte_reposicion_luna_cafe.csv",
                mime="text/csv",
                use_container_width=True,
            )
    else:
        st.success("No hay productos que requieran reposición en este momento.")


def render_ai_assistant() -> None:
    _hero(
        "INTELIGENCIA ARTIFICIAL",
        "🤖 Asistente Administrativo y Reposición Inteligente",
        "Análisis en lenguaje natural sobre datos reales de SQLite sin cifras inventadas",
    )

    if "ai_history" not in st.session_state:
        st.session_state["ai_history"] = []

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

        with st.form("ai_query_form", clear_on_submit=True):
            custom_q = st.text_input(
                "O escribe tu propia consulta administrativa:",
                placeholder="Ej. ¿Cómo está el rendimiento de la categoría Repostería?",
            )
            ask_btn = st.form_submit_button("Analizar con IA", type="primary")

        question_to_run = selected_preset or (custom_q if ask_btn else None)

        if question_to_run:
            with st.spinner("Consultando datos de SQLite y analizando con IA..."):
                response = ask_admin_assistant(question_to_run)
            st.session_state["ai_history"].append(
                {"question": question_to_run, "response": response}
            )

        if st.session_state["ai_history"]:
            h_top, h_clr = st.columns([4, 1])
            h_top.markdown("#### Historial de análisis")
            if h_clr.button("Limpiar historial"):
                st.session_state["ai_history"] = []
                st.rerun()

            for entry in reversed(st.session_state["ai_history"]):
                with st.chat_message("user"):
                    st.markdown(entry["question"])
                with st.chat_message("assistant"):
                    resp = entry["response"]
                    if resp["ok"]:
                        st.markdown(resp["content"])
                        st.caption(f"Modelo utilizado: `{resp['model']}`")
                    else:
                        st.error(resp["error"])
                    if resp.get("context"):
                        with st.expander("🔍 Ver datos reales de SQLite enviados al modelo"):
                            st.json(resp["context"])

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
