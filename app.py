"""Aplicación web principal de Luna Café en Streamlit."""

from __future__ import annotations

from datetime import datetime, timedelta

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
    get_sales_report_rows,
    get_top_customers,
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
    update_product,
    update_product_stock,
)
from src.orders import (
    VALID_PAYMENT_METHODS,
    calculate_order_total,
    cancel_order,
    close_cash_register,
    create_order,
    get_active_cash_session,
    get_cash_summary,
    get_order_details,
    list_orders,
    open_cash_register,
)

st.set_page_config(
    page_title="Luna Café | Gestión Editorial",
    page_icon="🌙",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_db()

# Paleta editorial:
# Azul noche: #18263D | Pergamino: #E9DFC9 | Crema tarjeta: #F5EFE2
# Oro envejecido: #B99A65 | Verde salvia: #706F5B | Tinta sepia: #493C36
st.markdown(
    """<style>
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@600;700&family=Inter:wght@400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    color: #493C36;
}
.stApp {
    background-color: #E9DFC9;
}
header[data-testid="stHeader"] {
    background: rgba(233, 223, 201, 0.85);
    backdrop-filter: blur(6px);
}
.block-container {
    padding-top: 3.6rem;
    padding-bottom: 2.4rem;
    max-width: 1380px;
}

/* Barra lateral Azul Noche */
section[data-testid="stSidebar"] {
    background-color: #18263D;
    border-right: 1px solid #2A3C5A;
}
section[data-testid="stSidebar"] * {
    color: #E9DFC9;
}
section[data-testid="stSidebar"] hr {
    border-color: rgba(185, 154, 101, 0.3);
}

/* Navegación lateral (React Aria data-testid="stRadioOption") */
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] > div > div:first-child {
    display: none !important;
}
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] {
    width: 100%;
    padding: 0.62rem 0.9rem !important;
    border-radius: 8px !important;
    margin-bottom: 0.25rem !important;
    border-left: 3px solid transparent !important;
    transition: background-color 0.15s ease, border-color 0.15s ease;
    cursor: pointer;
}
section[data-testid="stSidebar"] label[data-testid="stRadioOption"]:hover {
    background-color: #21324F !important;
}
section[data-testid="stSidebar"] label[data-testid="stRadioOption"][data-selected="true"] {
    background-color: #243757 !important;
    border-left: 3px solid #B99A65 !important;
}
section[data-testid="stSidebar"] label[data-testid="stRadioOption"][data-selected="true"] p {
    color: #F5EFE2 !important;
    font-weight: 600 !important;
}

/* Pills horizontales para filtros de categoría */
div[data-testid="stMainBlockContainer"] div[data-testid="stRadioGroup"][aria-orientation="horizontal"] label[data-testid="stRadioOption"] > div > div:first-child {
    display: none !important;
}
div[data-testid="stMainBlockContainer"] div[data-testid="stRadioGroup"][aria-orientation="horizontal"] label[data-testid="stRadioOption"] {
    background-color: #FAF6EC !important;
    border: 1px solid #CBB994 !important;
    padding: 0.32rem 0.85rem !important;
    border-radius: 999px !important;
    margin-right: 0.35rem !important;
    margin-bottom: 0.35rem !important;
}
div[data-testid="stMainBlockContainer"] div[data-testid="stRadioGroup"][aria-orientation="horizontal"] label[data-testid="stRadioOption"] p {
    color: #493C36 !important;
    font-size: 0.84rem !important;
}
div[data-testid="stMainBlockContainer"] div[data-testid="stRadioGroup"][aria-orientation="horizontal"] label[data-testid="stRadioOption"][data-selected="true"] {
    background-color: #18263D !important;
    border-color: #18263D !important;
}
div[data-testid="stMainBlockContainer"] div[data-testid="stRadioGroup"][aria-orientation="horizontal"] label[data-testid="stRadioOption"][data-selected="true"] p {
    color: #E9DFC9 !important;
    font-weight: 600 !important;
}

/* Tipografía Serif para encabezados */
h1, h2, h3, .luna-serif {
    font-family: 'Cormorant Garamond', Georgia, serif !important;
    color: #18263D;
    letter-spacing: 0.01em;
}

/* Barra superior discreta */
.luna-topbar {
    background-color: #F5EFE2;
    border: 1px solid #CBB994;
    border-radius: 10px;
    padding: 0.95rem 1.35rem;
    margin-bottom: 0.75rem;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.75rem;
}
.luna-topbar-title {
    font-family: 'Cormorant Garamond', Georgia, serif;
    font-size: 1.72rem;
    font-weight: 700;
    color: #18263D;
    margin: 0;
    line-height: 1.15;
}
.luna-topbar-sub {
    font-size: 0.86rem;
    color: #706F5B;
    margin-top: 0.2rem;
}
.luna-topbar-meta {
    text-align: right;
    font-size: 0.82rem;
    color: #493C36;
    flex-shrink: 0;
}
.luna-status-pill {
    display: inline-block;
    padding: 0.18rem 0.65rem;
    border-radius: 999px;
    font-size: 0.76rem;
    font-weight: 600;
    border: 1px solid #B99A65;
    background-color: #EFE6D3;
    color: #493C36;
    margin-top: 0.25rem;
}

/* Tarjetas de métricas con altura uniforme */
div[data-testid="stMetric"] {
    background-color: #F5EFE2;
    border: 1px solid #CBB994;
    border-top: 3px solid #B99A65;
    padding: 0.9rem 1.05rem;
    border-radius: 10px;
    min-height: 132px;
}
div[data-testid="stMetricLabel"] {
    color: #706F5B !important;
    font-size: 0.84rem !important;
    font-weight: 600 !important;
}
div[data-testid="stMetricValue"] {
    color: #18263D !important;
    font-family: 'Cormorant Garamond', Georgia, serif !important;
    font-weight: 700 !important;
}

/* Contenedores con borde fino */
div[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: #F5EFE2;
    border-color: #CBB994 !important;
    border-radius: 10px !important;
}

/* Tarjetas de producto en POS con altura uniforme */
.pos-card {
    background-color: #FAF6EC;
    border: 1px solid #D3C3A3;
    border-radius: 9px;
    padding: 0.8rem 0.9rem 0.65rem 0.9rem;
    margin-bottom: 0.35rem;
    min-height: 114px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
}
.pos-cat {
    font-size: 0.72rem;
    color: #706F5B;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    margin-bottom: 0.2rem;
}
.pos-title {
    font-family: 'Cormorant Garamond', Georgia, serif;
    font-size: 1.08rem;
    font-weight: 700;
    color: #18263D;
    line-height: 1.18;
    word-break: normal;
    overflow-wrap: break-word;
}
.pos-footer {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-top: 0.45rem;
    padding-top: 0.35rem;
    border-top: 1px solid #E5DAC4;
    gap: 0.35rem;
}
.pos-price {
    color: #18263D;
    font-weight: 700;
    font-size: 0.92rem;
    white-space: nowrap;
}
.pos-stock {
    font-size: 0.75rem;
    white-space: nowrap;
}

.empty-cart-box {
    border: 1px dashed #B99A65;
    border-radius: 9px;
    padding: 1.35rem 1rem;
    text-align: center;
    color: #706F5B;
    font-size: 0.86rem;
    background-color: #FAF6EC;
    margin: 0.5rem 0 0.8rem 0;
}

.ornament-divider {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 0.75rem;
    margin: 0.25rem 0 0.95rem 0;
    color: #B99A65;
}
.ornament-line {
    height: 1px;
    flex: 1;
    background: linear-gradient(90deg, transparent, #B99A65, transparent);
}

/* Botones sobrios */
.stButton > button {
    border-radius: 8px;
    font-weight: 500;
    border: 1px solid #CBB994;
    background-color: #FAF6EC;
    color: #493C36;
}
.stButton > button:hover {
    border-color: #B99A65;
    background-color: #EFE6D3;
    color: #18263D;
}
.stButton > button[kind="primary"] {
    background-color: #18263D;
    border-color: #18263D;
    color: #E9DFC9;
}
.stButton > button[kind="primary"]:hover {
    background-color: #223554;
    border-color: #B99A65;
    color: #FFFFFF;
}
</style>""",
    unsafe_allow_html=True,
)

# HTML sin indentación para evitar que Markdown lo interprete como bloque <pre><code>
MOON_ENGRAVING_SVG = (
    '<svg width="38" height="38" viewBox="0 0 40 40" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<circle cx="20" cy="20" r="18" stroke="#B99A65" stroke-width="1" stroke-dasharray="2 2"/>'
    '<path d="M23.5 10.5C17.9 11.1 14 16 14.5 21.5C15 26.8 19.6 30.8 25 30.5C21.3 29.2 18.8 25.6 18.8 21.3C18.8 16.5 20.8 12.6 23.5 10.5Z" '
    'stroke="#B99A65" stroke-width="1.35" fill="rgba(185,154,101,0.16)"/>'
    '<path d="M28 13V17M26 15H30" stroke="#B99A65" stroke-width="1.1" stroke-linecap="round"/>'
    '<circle cx="12" cy="12" r="1" fill="#B99A65"/>'
    '</svg>'
)

BOTANICAL_DIVIDER_SVG = (
    '<div class="ornament-divider">'
    '<div class="ornament-line"></div>'
    '<svg width="56" height="14" viewBox="0 0 56 14" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<circle cx="12" cy="7" r="3" stroke="#B99A65" stroke-width="1"/>'
    '<path d="M28 1.5L29.2 5.8L33.5 7L29.2 8.2L28 12.5L26.8 8.2L22.5 7L26.8 5.8L28 1.5Z" stroke="#B99A65" stroke-width="1"/>'
    '<path d="M44 4C42.3 4.5 41.3 6 41.5 7.7C41.7 9.3 43.2 10.4 44.8 10.1C43.5 9.6 42.8 8.4 42.8 7C42.8 5.6 43.3 4.6 44 4Z" stroke="#B99A65" stroke-width="1"/>'
    '</svg>'
    '<div class="ornament-line"></div>'
    '</div>'
)


def _stock_status_label(stock: int, min_stock: int) -> str:
    if stock == 0:
        return "🔴 Crítico"
    if stock <= min_stock:
        return "🟠 Bajo"
    return "🟢 Óptimo"


def _topbar(title: str, subtitle: str) -> None:
    alerts_count = len(get_active_alerts())
    today_str = datetime.now().strftime("%d/%m/%Y")
    status_text = (
        f"⚠️ {alerts_count} alerta(s) activas" if alerts_count else "🌿 Inventario en orden"
    )
    html = (
        '<div class="luna-topbar">'
        '<div>'
        f'<div class="luna-topbar-title">{title}</div>'
        f'<div class="luna-topbar-sub">{subtitle}</div>'
        '</div>'
        '<div class="luna-topbar-meta">'
        f'<div>📅 {today_str} · Administración</div>'
        f'<div class="luna-status-pill">{status_text}</div>'
        '</div>'
        '</div>'
        f'{BOTANICAL_DIVIDER_SVG}'
    )
    st.markdown(html, unsafe_allow_html=True)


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
        brand_html = (
            '<div style="display:flex; align-items:center; gap:0.75rem; padding:0.35rem 0.2rem 0.6rem 0.2rem;">'
            f'{MOON_ENGRAVING_SVG}'
            '<div>'
            '<div style="font-family:\'Cormorant Garamond\', Georgia, serif; font-size:1.5rem; font-weight:700; color:#E9DFC9; line-height:1.05;">'
            'Luna Café'
            '</div>'
            '<div style="font-size:0.74rem; color:#B99A65; letter-spacing:0.06em;">'
            'CAFETERÍA &amp; PASTELERÍA'
            '</div>'
            '</div>'
            '</div>'
        )
        st.markdown(brand_html, unsafe_allow_html=True)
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
        st.caption(f"Ventas acumuladas: **S/ {kpis['total_sales']:,.2f}**")
        st.caption(f"Pedidos registrados: **{kpis['total_orders']}**")

        alerts = get_active_alerts()
        if alerts:
            st.caption(f"⚠️ **{len(alerts)}** producto(s) requieren reposición")
        else:
            st.caption("✅ Inventario saludable")

        if get_openai_api_key() or get_openai_base_url():
            st.caption("✦ Motor IA: Disponible")
        else:
            st.caption("✦ Motor IA: Sin clave configurada")

    return page


def render_dashboard() -> None:
    _topbar(
        "Panel General — Luna Café",
        "Indicadores de ventas, rotación de carta, clientes y estado del inventario en tiempo real",
    )

    with st.container(border=True):
        d1, d2, d3 = st.columns([1, 1, 1.2])
        today = datetime.now().date()
        start_dt = d1.date_input("Desde", value=today - timedelta(days=30), key="dash_start")
        end_dt = d2.date_input("Hasta", value=today, key="dash_end")
        start_str = start_dt.strftime("%Y-%m-%d")
        end_str = end_dt.strftime("%Y-%m-%d")
        report_rows = get_sales_report_rows(start_date=start_str, end_date=end_str)
        with d3:
            st.markdown("<div style='height:1.65rem;'></div>", unsafe_allow_html=True)
            if report_rows:
                csv_sales = pd.DataFrame(report_rows).to_csv(index=False).encode("utf-8")
                st.download_button(
                    "⬇️ Exportar Ventas (.csv)",
                    data=csv_sales,
                    file_name=f"ventas_luna_cafe_{start_str}_{end_str}.csv",
                    mime="text/csv",
                    use_container_width=True,
                )
            else:
                st.caption("Sin ventas en el rango seleccionado.")

    kpis = get_dashboard_kpis(start_date=start_str, end_date=end_str)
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
            alert_cols = st.columns(2)
            for idx, alert in enumerate(alerts):
                with alert_cols[idx % 2]:
                    if alert["alert_level"] == "CRÍTICO":
                        st.error(f"**{alert['alert_level']}** — {alert['message']}")
                    else:
                        st.warning(f"**{alert['alert_level']}** — {alert['message']}")

    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        with st.container(border=True):
            st.subheader("Tendencia de Ventas Diarias")
            daily_sales = get_daily_sales(start_date=start_str, end_date=end_str)
            if daily_sales:
                df_daily = pd.DataFrame(daily_sales)
                fig_daily = px.area(
                    df_daily,
                    x="sale_date",
                    y="revenue",
                    markers=True,
                    labels={"sale_date": "Fecha", "revenue": "Ingresos (S/)"},
                    color_discrete_sequence=["#18263D"],
                )
                fig_daily.update_traces(fillcolor="rgba(185, 154, 101, 0.28)", line_color="#18263D")
                fig_daily.update_layout(
                    height=320,
                    margin=dict(l=20, r=20, t=15, b=20),
                    xaxis=dict(automargin=True),
                    yaxis=dict(automargin=True),
                    plot_bgcolor="rgba(0,0,0,0)",
                    paper_bgcolor="rgba(0,0,0,0)",
                    font=dict(color="#493C36"),
                )
                st.plotly_chart(fig_daily, use_container_width=True)
            else:
                st.info("Aún no hay ventas en este rango.")

    with chart_col2:
        with st.container(border=True):
            st.subheader("Productos Más Vendidos")
            top_products = get_top_selling_products(limit=6, start_date=start_str, end_date=end_str)
            if top_products:
                df_top = pd.DataFrame(top_products)
                fig_top = px.bar(
                    df_top.sort_values("units_sold", ascending=True),
                    x="units_sold",
                    y="name",
                    orientation="h",
                    labels={"units_sold": "Unidades vendidas", "name": ""},
                    color="revenue",
                    color_continuous_scale=["#D3C3A3", "#B99A65", "#18263D"],
                )
                fig_top.update_layout(
                    height=320,
                    margin=dict(l=15, r=20, t=15, b=20),
                    xaxis=dict(automargin=True),
                    yaxis=dict(automargin=True),
                    coloraxis_showscale=False,
                    plot_bgcolor="rgba(0,0,0,0)",
                    paper_bgcolor="rgba(0,0,0,0)",
                    font=dict(color="#493C36"),
                )
                st.plotly_chart(fig_top, use_container_width=True)
            else:
                st.info("Sin datos de productos vendidos.")

    cat_col, inv_col = st.columns([1, 1.55])

    with cat_col:
        with st.container(border=True):
            st.subheader("Ingresos por Categoría")
            cat_sales = get_sales_by_category(start_date=start_str, end_date=end_str)
            if cat_sales:
                df_cat = pd.DataFrame(cat_sales)
                fig_cat = px.pie(
                    df_cat,
                    names="category",
                    values="revenue",
                    hole=0.5,
                    color_discrete_sequence=["#18263D", "#B99A65", "#706F5B", "#493C36"],
                )
                fig_cat.update_traces(textposition="inside", textinfo="percent")
                fig_cat.update_layout(
                    height=320,
                    margin=dict(l=15, r=15, t=15, b=40),
                    legend=dict(orientation="h", yanchor="top", y=-0.08, xanchor="center", x=0.5),
                    paper_bgcolor="rgba(0,0,0,0)",
                    font=dict(color="#493C36"),
                )
                st.plotly_chart(fig_cat, use_container_width=True)

    with inv_col:
        with st.container(border=True):
            h_col1, h_col2 = st.columns([2, 1])
            h_col1.subheader("Estado del Inventario")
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
                st.dataframe(view_df, use_container_width=True, hide_index=True, height=285)

    with st.container(border=True):
        st.subheader("Clientes Frecuentes")
        customers = get_top_customers(limit=10, start_date=start_str, end_date=end_str)
        if customers:
            df_cust = pd.DataFrame(customers).rename(
                columns={
                    "customer_name": "Cliente",
                    "orders_count": "Pedidos",
                    "total_spent": "Total Comprado (S/)",
                    "last_order_at": "Último Pedido",
                }
            )
            st.dataframe(df_cust, use_container_width=True, hide_index=True)
        else:
            st.info("No hay clientes registrados en este rango de fechas.")


def render_orders() -> None:
    _topbar(
        "Caja y Gestión de Pedidos",
        "Control de turno de caja, toma de pedidos, método de pago y descuento automático en SQLite",
    )

    if "cart" not in st.session_state:
        st.session_state["cart"] = []

    # Bloque de Caja del Turno
    active_cash = get_active_cash_session()
    with st.container(border=True):
        if active_cash is None:
            c_info, c_amt, c_btn = st.columns([2.2, 1, 1])
            c_info.markdown(
                "**🔓 Caja Cerrada** — Inicia el turno con tu fondo de caja para llevar el cuadre de efectivo."
            )
            open_amt = c_amt.number_input(
                "Monto inicial (S/)", min_value=0.0, value=100.0, step=10.0, label_visibility="collapsed"
            )
            if c_btn.button("Abrir Caja", type="primary", use_container_width=True):
                open_cash_register(opening_amount=float(open_amt))
                st.success(f"Caja abierta con S/ {open_amt:,.2f}.")
                st.rerun()
        else:
            cash_sum = get_cash_summary(active_cash["id"])
            m1, m2, m3, m4, m5 = st.columns(5)
            m1.metric("Caja Abierta (Fondo)", f"S/ {active_cash['opening_amount']:,.2f}")
            m2.metric("Ventas Efectivo", f"S/ {cash_sum['cash_sales']:,.2f}")
            m3.metric("Ventas Tarjeta", f"S/ {cash_sum['card_sales']:,.2f}")
            m4.metric("Ventas Yape / Plin", f"S/ {cash_sum['digital_sales']:,.2f}")
            m5.metric("Efectivo Esperado", f"S/ {cash_sum['expected_cash']:,.2f}")

            with st.expander("🔒 Cerrar Turno de Caja"):
                cc1, cc2, cc3 = st.columns([1, 1.5, 1])
                counted = cc1.number_input(
                    "Efectivo contado (S/)",
                    min_value=0.0,
                    value=float(cash_sum["expected_cash"]),
                    step=5.0,
                )
                close_notes = cc2.text_input("Observaciones de cierre", placeholder="Ej. Sin novedades")
                with cc3:
                    st.markdown("<div style='height:1.65rem;'></div>", unsafe_allow_html=True)
                    if st.button("Confirmar Cierre de Caja", use_container_width=True):
                        closed = close_cash_register(
                            active_cash["id"], closing_amount=float(counted), notes=close_notes
                        )
                        diff = round(float(counted) - closed["expected_cash"], 2)
                        st.success(
                            f"Caja cerrada. Ventas del turno: S/ {closed['total_sales']:,.2f} "
                            f"({closed['orders_count']} pedidos). Diferencia en efectivo: S/ {diff:+.2f}."
                        )
                        st.rerun()

    products = list_products()
    available_products = [p for p in products if p["stock"] > 0]

    left_col, right_col = st.columns([1.45, 1])

    with left_col:
        with st.container(border=True):
            st.subheader("Carta de Productos (1 clic para agregar)")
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

                grid_cols = st.columns(3)
                for idx, prod in enumerate(filtered_avail):
                    with grid_cols[idx % 3]:
                        stock_color = "#B45309" if prod["stock"] <= prod["min_stock"] else "#706F5B"
                        card_html = (
                            '<div class="pos-card">'
                            f'<div class="pos-cat">{prod["category"]}</div>'
                            f'<div class="pos-title">{prod["name"]}</div>'
                            '<div class="pos-footer">'
                            f'<span class="pos-price">S/ {prod["price"]:.2f}</span>'
                            f'<span class="pos-stock" style="color:{stock_color};">{prod["stock"]} {prod["unit"]}</span>'
                            '</div>'
                            '</div>'
                        )
                        st.markdown(card_html, unsafe_allow_html=True)
                        if st.button("+ Agregar", key=f"quick_{prod['id']}", use_container_width=True):
                            _add_to_cart(prod["id"], 1, int(prod["stock"]))
                            st.rerun()

                with st.expander("Agregar por cantidad específica"):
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

        with st.container(border=True):
            st.subheader("Historial Reciente de Pedidos")
            orders = list_orders(limit=20)
            if orders:
                df_orders = pd.DataFrame(orders).rename(
                    columns={
                        "id": "ID",
                        "customer_name": "Cliente",
                        "payment_method": "Pago",
                        "total": "Total (S/)",
                        "total_items": "Ítems",
                        "status": "Estado",
                        "created_at": "Fecha",
                    }
                )
                st.dataframe(
                    df_orders[["ID", "Cliente", "Pago", "Ítems", "Total (S/)", "Estado", "Fecha"]],
                    use_container_width=True,
                    hide_index=True,
                    height=210,
                )
                sel_col, act_col = st.columns([1.4, 1])
                selected_order_id = sel_col.selectbox(
                    "Consultar / gestionar pedido #",
                    [o["id"] for o in orders],
                )
                selected_order = next(o for o in orders if o["id"] == selected_order_id)
                with act_col:
                    st.markdown("<div style='height:1.65rem;'></div>", unsafe_allow_html=True)
                    if selected_order["status"] != "Anulado":
                        if st.button("↩️ Anular pedido", use_container_width=True):
                            cancel_order(int(selected_order_id))
                            st.warning(f"Pedido #{selected_order_id} anulado y stock restaurado.")
                            st.rerun()
                    else:
                        st.caption("Pedido ya anulado.")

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
                st.caption("Sin pedidos registrados aún.")

    with right_col:
        with st.container(border=True):
            st.subheader("Pedido Actual")
            customer_name = st.text_input("Nombre del cliente", value="Cliente General")
            payment_method = st.selectbox("Método de pago", list(VALID_PAYMENT_METHODS))

            if st.session_state["cart"]:
                summary = calculate_order_total(st.session_state["cart"])
                for item in summary["items"]:
                    st.markdown(
                        f"**{item['name']}** — {item['quantity']} × S/ {item['unit_price']:.2f} "
                        f"= **S/ {item['subtotal']:.2f}**"
                    )
                    b_minus, b_plus, b_del = st.columns(3)
                    if b_minus.button("−1", key=f"dec_{item['product_id']}", use_container_width=True):
                        for c in st.session_state["cart"]:
                            if c["product_id"] == item["product_id"]:
                                c["quantity"] -= 1
                        st.session_state["cart"] = [c for c in st.session_state["cart"] if c["quantity"] > 0]
                        st.rerun()
                    if b_plus.button("+1", key=f"inc_{item['product_id']}", use_container_width=True):
                        _add_to_cart(item["product_id"], 1, item["available_stock"])
                        st.rerun()
                    if b_del.button("✕", key=f"rem_{item['product_id']}", use_container_width=True):
                        st.session_state["cart"] = [
                            c for c in st.session_state["cart"] if c["product_id"] != item["product_id"]
                        ]
                        st.rerun()

                st.divider()
                t1, t2 = st.columns([1, 1])
                t1.markdown("### TOTAL")
                t2.markdown(
                    f"<h3 style='text-align:right; color:#18263D;'>S/ {summary['total']:,.2f}</h3>",
                    unsafe_allow_html=True,
                )

                if st.button("✅ Confirmar y Registrar Pedido", type="primary", use_container_width=True):
                    try:
                        order_res = create_order(
                            items=st.session_state["cart"],
                            customer_name=customer_name,
                            payment_method=payment_method,
                        )
                        st.session_state["cart"] = []
                        st.session_state["last_receipt"] = order_res
                        st.success(
                            f"Pedido #{order_res['order_id']} registrado por S/ {order_res['total']:.2f} "
                            f"({order_res['payment_method']}). Inventario actualizado automáticamente."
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

                if st.button("🗑️ Vaciar carrito", use_container_width=True):
                    st.session_state["cart"] = []
                    st.rerun()
            else:
                st.markdown(
                    '<div class="empty-cart-box">✦ Selecciona productos de la carta para armar el pedido ✦</div>',
                    unsafe_allow_html=True,
                )
                t1, t2 = st.columns([1, 1])
                t1.markdown("### TOTAL")
                t2.markdown(
                    "<h3 style='text-align:right; color:#706F5B;'>S/ 0.00</h3>",
                    unsafe_allow_html=True,
                )

            if st.session_state.get("last_receipt"):
                rec = st.session_state["last_receipt"]
                with st.expander(f"🧾 Comprobante Pedido #{rec['order_id']}", expanded=False):
                    st.write(f"**Cliente:** {rec['customer_name']}")
                    st.write(f"**Pago:** {rec['payment_method']} · **Fecha:** {rec['created_at']}")
                    for it in rec["items"]:
                        st.write(f"- {it['quantity']} × {it['name']}: S/ {it['subtotal']:.2f}")
                    st.write(f"**Total:** S/ {rec['total']:.2f}")


def render_inventory_automation() -> None:
    _topbar(
        "Inventario y Automatización",
        "Control de existencias, detección de stock mínimo y reportes de reposición",
    )

    alerts = get_active_alerts()
    if alerts:
        with st.container(border=True):
            st.subheader(f"Alertas Automáticas Activas ({len(alerts)})")
            cols = st.columns(2)
            for idx, alert in enumerate(alerts):
                with cols[idx % 2]:
                    if alert["alert_level"] == "CRÍTICO":
                        st.error(f"**{alert['alert_level']}** — {alert['message']}")
                    else:
                        st.warning(f"**{alert['alert_level']}** — {alert['message']}")
    else:
        st.success("✅ No hay alertas activas. Todos los productos superan su stock mínimo.")

    with st.container(border=True):
        f1, f2, f3 = st.columns([1.2, 1, 1])
        search_term = f1.text_input("Buscar producto", placeholder="Ej. Cappuccino, Croissant...")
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

    act_col1, act_col2 = st.columns(2)
    all_products = list_products()

    with act_col1:
        with st.container(border=True):
            st.subheader("Reponer o Ajustar Stock")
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
        with st.container(border=True):
            st.subheader("Registrar Nuevo Producto")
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

    if all_products:
        with st.container(border=True):
            st.subheader("✏️ Editar Producto Existente")
            edit_map = {f"{p['name']} ({p['category']} — S/ {p['price']:.2f})": p for p in all_products}
            edit_label = st.selectbox("Seleccionar producto a editar", list(edit_map.keys()))
            ep = edit_map[edit_label]
            with st.form("edit_product_form"):
                ec1, ec2 = st.columns(2)
                ed_name = ec1.text_input("Nombre", value=ep["name"])
                cats = ["Café Caliente", "Café Frío", "Té e Infusiones", "Repostería"]
                cat_idx = cats.index(ep["category"]) if ep["category"] in cats else 0
                ed_cat = ec2.selectbox("Categoría", cats, index=cat_idx)
                ec3, ec4, ec5 = st.columns(3)
                ed_price = ec3.number_input("Precio (S/)", min_value=0.5, value=float(ep["price"]), step=0.5)
                ed_min = ec4.number_input("Stock mínimo", min_value=0, value=int(ep["min_stock"]), step=1)
                ed_unit = ec5.text_input("Unidad", value=ep["unit"])
                if st.form_submit_button("Guardar cambios del producto", use_container_width=True):
                    try:
                        update_product(ep["id"], ed_name, ed_cat, ed_price, int(ed_min), ed_unit)
                        st.success(f"Producto '{ed_name}' actualizado correctamente.")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Error al actualizar producto: {exc}")

    with st.container(border=True):
        st.subheader("Reporte Automatizado de Reposición")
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
    _topbar(
        "Asistente Administrativo y Reposición Inteligente",
        "Análisis en lenguaje natural sobre datos reales de SQLite sin cifras inventadas",
    )

    if "ai_history" not in st.session_state:
        st.session_state["ai_history"] = []

    tab1, tab2 = st.tabs(["Consultas Administrativas (IA)", "Reposición Inteligente (Innovación)"])

    with tab1:
        with st.container(border=True):
            st.subheader("Consultas rápidas sugeridas")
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
            h_top.subheader("Historial de análisis")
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
                        with st.expander("Ver datos reales de SQLite enviados al modelo"):
                            st.json(resp["context"])

    with tab2:
        with st.container(border=True):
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
