"""
app.py
Olist E-Commerce BI & Predictive Analytics Dashboard.
Styled after an executive Power BI layout:
  - Deep Navy (#061539) left sidebar navigation & top header bar
  - Light off-white (#F4F6F9) canvas with crisp white bordered cards (#FFFFFF)
  - Royal Blue (#0066FF), Teal (#008080), Green (#10B981), Purple (#7C3AED), Amber (#F59E0B)
  - Preserves all grain-safe data engineering, ML benchmarks, What-If Simulator,
    RFM K-Means clustering, and deterministic BI Assistant.

Launch locally with:
    streamlit run app.py
"""

from __future__ import annotations

import warnings
warnings.filterwarnings("ignore")

import pandas as pd
import streamlit as st

from src.charts import (
    AMBER,
    DEEP_NAVY,
    GREEN,
    PURPLE,
    ROYAL_BLUE,
    TEAL,
    chart_category_duration_distribution,
    chart_category_pareto,
    chart_cluster_validation,
    chart_confusion_matrix,
    chart_delivery_bullet_gauge,
    chart_feature_importance,
    chart_freight_vs_distance_ols,
    chart_monthly_combo,
    chart_payment_sunburst,
    chart_pbi_brazil_map,
    chart_pbi_donut,
    chart_pbi_hbar,
    chart_pbi_monthly_area,
    chart_pbi_orders_vs_delivery,
    chart_prediction_drivers,
    chart_review_vs_timeliness,
    chart_rfm_2d_bubble,
    chart_rfm_3d,
    chart_risk_dial_gauge,
    chart_state_delay_diverging,
)
from src.chatbot import BI_Assistant
from src.data_loader import (
    build_master_dataset,
    get_category_performance,
    get_delivery_by_state,
    get_kpis,
    get_monthly_orders_vs_delivery,
    get_monthly_sales,
    haversine_km,
    load_olist_data,
)
from src.models import (
    predict_order_risk,
    run_rfm_clustering,
    train_classification_model,
    train_regression_model,
)

# ── Page Config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Olist E-Commerce BI Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ── Formatting & SVG Helpers ───────────────────────────────────────────────────
def _fmt_compact_brl(val: float) -> str:
    if abs(val) >= 1_000_000:
        return f"R$ {val / 1_000_000:.2f}M"
    if abs(val) >= 1_000:
        return f"R$ {val / 1_000:.1f}K"
    return f"R$ {val:,.0f}"


def _sparkline_svg(values: list[float], color: str = "#10B981") -> str:
    if not values or len(values) < 2:
        values = [1.0, 1.2, 1.1, 1.4, 1.3, 1.5]
    mn, mx = min(values), max(values)
    span = (mx - mn) or 1.0
    w, h = 92, 30
    pts = []
    for i, v in enumerate(values):
        x = round(i * (w / (len(values) - 1)), 1)
        y = round(h - 4 - ((v - mn) / span) * (h - 8), 1)
        pts.append(f"{x},{y}")
    poly = " ".join(pts)
    area = f"0,{h} {poly} {w},{h}"
    return (
        f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg">'
        f'<polygon points="{area}" fill="{color}" fill-opacity="0.12"/>'
        f'<polyline fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" points="{poly}"/>'
        f'</svg>'
    )


def _kpi_card_html(title: str, value: str, delta_text: str, is_positive: bool, icon_bg: str, svg_icon: str) -> str:
    arrow = "▲" if is_positive else "▼"
    delta_color = "#10B981" if is_positive else "#EF4444"
    return f"""
    <div class="pbi-kpi-card">
        <div class="pbi-kpi-icon" style="background:{icon_bg};">{svg_icon}</div>
        <div class="pbi-kpi-body">
            <div class="pbi-kpi-label">{title}</div>
            <div class="pbi-kpi-value">{value}</div>
            <div class="pbi-kpi-delta" style="color:{delta_color};">{arrow} {delta_text}</div>
        </div>
    </div>
    """


def _plot(fig) -> None:
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def _spacer(px_height: int = 16) -> None:
    st.markdown(f"<div style='height:{px_height}px;'></div>", unsafe_allow_html=True)


# ── SVG Icons ──────────────────────────────────────────────────────────────────
_ICON_DOLLAR = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" stroke-width="2.2"><line x1="12" y1="2" x2="12" y2="22"/><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/></svg>'
_ICON_TREND = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" stroke-width="2.2"><polyline points="23 6 13.5 15.5 8.5 10.5 1 18"/><polyline points="17 6 23 6 23 12"/></svg>'
_ICON_CART = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" stroke-width="2.2"><circle cx="9" cy="21" r="1"/><circle cx="20" cy="21" r="1"/><path d="M1 1h4l2.68 13.39a2 2 0 0 0 2 1.61h9.72a2 2 0 0 0 2-1.61L23 6H6"/></svg>'
_ICON_USERS = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" stroke-width="2.2"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>'
_ICON_PCT = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" stroke-width="2.2"><line x1="19" y1="5" x2="5" y2="19"/><circle cx="6.5" cy="6.5" r="2.5"/><circle cx="17.5" cy="17.5" r="2.5"/></svg>'


# ── Power BI Global CSS ────────────────────────────────────────────────────────
st.markdown(
    """
    <style>
    /* Canvas & layout spacing */
    .stApp {
        background-color: #F4F6F9;
    }
    .block-container {
        padding-top: 1.25rem;
        padding-bottom: 2rem;
        padding-left: 1.75rem;
        padding-right: 1.75rem;
    }

    /* Dark Navy Sidebar (#061539) */
    section[data-testid="stSidebar"] {
        background-color: #061539 !important;
        border-right: 1px solid #0E2356;
    }
    section[data-testid="stSidebar"] > div {
        background-color: #061539 !important;
    }
    section[data-testid="stSidebar"] .stMarkdown p,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3,
    section[data-testid="stSidebar"] .stCaption {
        color: #E2E8F0 !important;
    }
    section[data-testid="stSidebar"] button[kind="secondary"] {
        background-color: transparent !important;
        color: #CBD5E1 !important;
        border: none !important;
        border-radius: 8px !important;
        justify-content: flex-start !important;
        padding: 0.6rem 0.9rem !important;
        font-weight: 500 !important;
        font-size: 0.92rem !important;
        transition: background-color 0.15s ease;
    }
    section[data-testid="stSidebar"] button[kind="secondary"]:hover {
        background-color: rgba(255, 255, 255, 0.08) !important;
        color: #FFFFFF !important;
    }
    section[data-testid="stSidebar"] button[kind="primary"] {
        background-color: #0066FF !important;
        color: #FFFFFF !important;
        border: none !important;
        border-radius: 8px !important;
        justify-content: flex-start !important;
        padding: 0.6rem 0.9rem !important;
        font-weight: 600 !important;
        font-size: 0.92rem !important;
        box-shadow: 0 4px 12px rgba(0, 102, 255, 0.35);
    }

    /* Top Header Bar (#061539) scoped via key */
    .st-key-pbi_top_header {
        background-color: #061539;
        border-radius: 12px;
        padding: 16px 22px 14px 22px;
        margin-bottom: 14px;
        box-shadow: 0 4px 16px rgba(6, 21, 57, 0.16);
    }
    .st-key-pbi_top_header label,
    .st-key-pbi_top_header p {
        color: #94A3B8 !important;
        font-size: 0.74rem !important;
        font-weight: 600 !important;
        margin-bottom: 2px !important;
    }
    .st-key-pbi_top_header div[data-testid="stDateInput"] > div > div,
    .st-key-pbi_top_header div[data-baseweb="select"] > div {
        background-color: #0B1F4D !important;
        border: 1px solid #243E78 !important;
        border-radius: 8px !important;
        min-height: 38px !important;
    }
    .st-key-pbi_top_header div[data-testid="stDateInput"] input,
    .st-key-pbi_top_header div[data-baseweb="select"] span,
    .st-key-pbi_top_header div[data-baseweb="select"] input {
        color: #FFFFFF !important;
        -webkit-text-fill-color: #FFFFFF !important;
        font-size: 0.84rem !important;
        font-weight: 500 !important;
    }
    .st-key-pbi_top_header svg {
        fill: #CBD5E1 !important;
        color: #CBD5E1 !important;
    }

    /* White Chart Containers */
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #FFFFFF;
        border: 1px solid #E5E7EB !important;
        border-radius: 12px !important;
        box-shadow: 0 2px 8px rgba(6, 21, 57, 0.05);
        padding: 12px 14px 8px 14px !important;
    }
    .pbi-card-title {
        font-size: 0.95rem;
        font-weight: 700;
        color: #0F172A;
        margin-bottom: 4px;
    }

    /* Row 1: 5 Equal KPI Cards */
    .pbi-kpi-card {
        background: #FFFFFF;
        border: 1px solid #E5E7EB;
        border-radius: 12px;
        padding: 14px 16px;
        box-shadow: 0 2px 8px rgba(6, 21, 57, 0.05);
        display: flex;
        align-items: center;
        gap: 14px;
        height: 100%;
    }
    .pbi-kpi-icon {
        width: 46px;
        height: 46px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }
    .pbi-kpi-label {
        font-size: 0.78rem;
        font-weight: 600;
        color: #64748B;
        line-height: 1.2;
    }
    .pbi-kpi-value {
        font-size: 1.45rem;
        font-weight: 800;
        color: #0F172A;
        line-height: 1.25;
        margin-top: 2px;
    }
    .pbi-kpi-delta {
        font-size: 0.75rem;
        font-weight: 600;
        margin-top: 2px;
    }

    /* Top 10 Ranked Progress List */
    .pbi-rank-row {
        display: grid;
        grid-template-columns: 1.25fr 1.1fr 0.65fr;
        align-items: center;
        gap: 8px;
        padding: 4px 0;
        font-size: 0.75rem;
        border-bottom: 1px solid #F1F5F9;
    }
    .pbi-rank-name {
        color: #1E293B;
        font-weight: 500;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }
    .pbi-bar-bg {
        background: #EFF6FF;
        height: 10px;
        border-radius: 4px;
        overflow: hidden;
    }
    .pbi-bar-fill {
        background: linear-gradient(90deg, #60A5FA 0%, #0066FF 100%);
        height: 100%;
        border-radius: 4px;
    }
    .pbi-rank-val {
        text-align: right;
        font-weight: 700;
        color: #0F172A;
    }

    /* Row 4 Clean Summary Table with Bold Totals */
    .pbi-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 0.78rem;
    }
    .pbi-table th {
        text-align: left;
        color: #64748B;
        font-weight: 700;
        padding: 7px 6px;
        border-bottom: 1px solid #E2E8F0;
        background: #F8FAFC;
    }
    .pbi-table td {
        padding: 7px 6px;
        color: #1E293B;
        border-bottom: 1px solid #F1F5F9;
    }
    .pbi-table tr.pbi-total-row td {
        font-weight: 800;
        color: #0F172A;
        border-top: 2px solid #CBD5E1;
        border-bottom: none;
        background: #F8FAFC;
    }

    /* Row 4 Compact KPI Summary with Sparklines */
    .pbi-spark-row {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 10px 4px;
        border-bottom: 1px solid #F1F5F9;
    }
    .pbi-spark-row:last-child {
        border-bottom: none;
    }
    .pbi-spark-left {
        display: flex;
        align-items: center;
        gap: 10px;
    }
    .pbi-spark-icon {
        width: 34px;
        height: 34px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
    }

    /* Bottom Insight Banner */
    .pbi-insight-banner {
        background-color: #061539;
        color: #F8FAFC;
        border-radius: 10px;
        padding: 13px 20px;
        font-size: 0.88rem;
        display: flex;
        align-items: center;
        gap: 10px;
        margin-top: 14px;
        box-shadow: 0 4px 12px rgba(6, 21, 57, 0.14);
    }
    .pbi-insight-tag {
        color: #FBBF24;
        font-weight: 800;
        white-space: nowrap;
    }

    /* Streamlit standard metrics on secondary pages */
    div[data-testid="metric-container"] {
        background: #FFFFFF;
        border: 1px solid #E5E7EB;
        border-radius: 12px;
        padding: 16px 18px;
        box-shadow: 0 2px 8px rgba(6, 21, 57, 0.04);
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ── Cached Data & ML Loaders ───────────────────────────────────────────────────
@st.cache_data(show_spinner=False)
def load_master_data() -> tuple[pd.DataFrame, str]:
    raw_tables, source_label = load_olist_data()
    master = build_master_dataset(raw_tables)
    return master, source_label


@st.cache_resource(show_spinner=False)
def train_ml_bundle(row_count: int) -> tuple[dict, dict]:
    master, _ = load_master_data()
    reg_res = train_regression_model(master)
    clf_res = train_classification_model(master)
    return reg_res, clf_res


@st.cache_data(show_spinner=False)
def compute_rfm_segments(df_subset: pd.DataFrame) -> dict:
    return run_rfm_clustering(df_subset, target_k=4)


with st.spinner("Loading grain-safe Olist dataset..."):
    master_df, data_source = load_master_data()

latest_dt_str = master_df["order_purchase_timestamp"].max().strftime("%d %b %Y %H:%M")


# ── Left Vertical Sidebar Navigation (#061539) ─────────────────────────────────
if "active_page" not in st.session_state:
    st.session_state.active_page = "Overview"

NAV_ITEMS = [
    ("Overview", "🏠  Overview"),
    ("Sales & Orders", "📈  Sales & Orders"),
    ("Products & Categories", "🛍️  Products & Categories"),
    ("Customers (RFM)", "👥  Customers (RFM)"),
    ("Delivery & Logistics", "🚚  Delivery & Logistics"),
    ("AI Assistant", "🤖  AI Assistant"),
]

with st.sidebar:
    st.markdown(
        """
        <div style="display:flex;align-items:center;gap:10px;padding:6px 4px 14px 4px;">
            <div style="width:28px;height:28px;border-radius:6px;background:linear-gradient(135deg,#F59E0B,#FBBF24);display:flex;align-items:center;justify-content:center;font-weight:900;color:#061539;font-size:15px;">📊</div>
            <div>
                <div style="color:#FFFFFF;font-weight:800;font-size:1.08rem;line-height:1.1;">Olist BI</div>
                <div style="color:#94A3B8;font-size:0.72rem;">Analytics Studio</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    for page_key, label in NAV_ITEMS:
        btn_type = "primary" if st.session_state.active_page == page_key else "secondary"
        if st.button(label, key=f"nav_{page_key}", type=btn_type, use_container_width=True):
            st.session_state.active_page = page_key
            st.rerun()

    _spacer(140)
    st.markdown(
        f"""
        <div style="border-top:1px solid #1E3A8A;padding-top:12px;font-size:0.76rem;color:#94A3B8;line-height:1.5;">
            <div style="color:#CBD5E1;font-weight:600;">Data as of:</div>
            <div>{latest_dt_str}</div>
            <div style="margin-top:4px;font-size:0.70rem;color:#64748B;">{data_source}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.button("↻  Refresh Data", key="refresh_cache_btn", type="secondary", use_container_width=True):
        st.cache_data.clear()
        st.rerun()


# ── Top Header Bar (#061539) with 3 Dark Filter Controls ───────────────────────
with st.container(key="pbi_top_header"):
    hdr_left, hdr_f1, hdr_f2, hdr_f3 = st.columns([2.3, 1.15, 0.95, 1.05], gap="medium")

    with hdr_left:
        st.markdown(
            """
            <div style="padding-top:4px;">
                <div style="color:#FFFFFF;font-size:1.55rem;font-weight:800;letter-spacing:0.03em;line-height:1.15;">
                    OLIST E-COMMERCE DASHBOARD
                </div>
                <div style="color:#CBD5E1;font-size:0.86rem;margin-top:4px;">
                    Overview of Sales, Delivery &amp; Customer Performance
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    min_dt = master_df["order_purchase_timestamp"].min().date()
    max_dt = master_df["order_purchase_timestamp"].max().date()
    with hdr_f1:
        date_range = st.date_input(
            "Date Range",
            value=(min_dt, max_dt),
            min_value=min_dt,
            max_value=max_dt,
            key="hdr_date_range",
        )

    state_opts = ["All"] + master_df["customer_state"].value_counts().index.tolist()
    with hdr_f2:
        selected_state = st.selectbox("State / Region", options=state_opts, index=0, key="hdr_state")

    cat_opts = ["All"] + sorted(master_df["primary_category"].dropna().unique().tolist())
    with hdr_f3:
        selected_cat = st.selectbox("Product Category", options=cat_opts, index=0, key="hdr_category")


# ── Apply Global Header Filters ────────────────────────────────────────────────
filtered_df = master_df.copy()
if isinstance(date_range, (list, tuple)) and len(date_range) == 2:
    start_d = pd.Timestamp(date_range[0])
    end_d = pd.Timestamp(date_range[1]) + pd.Timedelta(days=1)
    filtered_df = filtered_df[
        (filtered_df["order_purchase_timestamp"] >= start_d)
        & (filtered_df["order_purchase_timestamp"] < end_d)
    ]
if selected_state != "All":
    filtered_df = filtered_df[filtered_df["customer_state"] == selected_state]
if selected_cat != "All":
    filtered_df = filtered_df[filtered_df["primary_category"] == selected_cat]

if filtered_df.empty:
    st.warning("No orders matched the selected header filters. Reverting to full dataset.")
    filtered_df = master_df.copy()


# ── Shared Aggregations ────────────────────────────────────────────────────────
baseline_kpis = get_kpis(master_df)
kpis = get_kpis(filtered_df)
monthly_df = get_monthly_sales(filtered_df)
cat_df = get_category_performance(filtered_df)
state_deliv_df = get_delivery_by_state(filtered_df)
orders_deliv_df = get_monthly_orders_vs_delivery(filtered_df)
rfm_res = compute_rfm_segments(filtered_df if filtered_df["customer_unique_id"].nunique() >= 20 else master_df)
rfm_df = rfm_res["rfm_df"]
rfm_summary_df = rfm_res["summary_df"]

# Compute period-over-period / vs-baseline deltas
rev_delta_pct = 0.0
if len(monthly_df) >= 2 and monthly_df["total_revenue"].iloc[-2] > 0:
    rev_delta_pct = (monthly_df["total_revenue"].iloc[-1] / monthly_df["total_revenue"].iloc[-2] - 1.0) * 100.0
aov_delta_pct = (
    ((kpis["avg_order_value"] / baseline_kpis["avg_order_value"]) - 1.0) * 100.0
    if baseline_kpis["avg_order_value"]
    else 0.0
)
ord_delta_pct = 0.0
if len(monthly_df) >= 2 and monthly_df["total_orders"].iloc[-2] > 0:
    ord_delta_pct = (monthly_df["total_orders"].iloc[-1] / monthly_df["total_orders"].iloc[-2] - 1.0) * 100.0
cust_share_pct = (
    (kpis["total_customers"] / baseline_kpis["total_customers"]) * 100.0
    if baseline_kpis["total_customers"]
    else 100.0
)
ontime_pp = (kpis["on_time_delivery_rate"] - baseline_kpis["on_time_delivery_rate"]) * 100.0


# ══════════════════════════════════════════════════════════════════════════════
#  PAGE 1: OVERVIEW (Exact 4-Row Power BI Grid + Bottom Insight Banner)
# ══════════════════════════════════════════════════════════════════════════════
if st.session_state.active_page == "Overview":
    # ── Row 1: 5 Equal-Width KPI Cards ─────────────────────────────────────────
    r1_cols = st.columns(5, gap="small")
    cards = [
        (
            "Total Revenue",
            _fmt_compact_brl(kpis["total_revenue"]),
            f"{rev_delta_pct:+.1f}% vs prior mo",
            rev_delta_pct >= 0,
            ROYAL_BLUE,
            _ICON_DOLLAR,
        ),
        (
            "Avg Order Value",
            f"R$ {kpis['avg_order_value']:,.2f}",
            f"{aov_delta_pct:+.1f}% vs avg",
            aov_delta_pct >= 0,
            GREEN,
            _ICON_TREND,
        ),
        (
            "Total Orders",
            f"{kpis['total_orders']:,}",
            f"{ord_delta_pct:+.1f}% vs prior mo",
            ord_delta_pct >= 0,
            PURPLE,
            _ICON_CART,
        ),
        (
            "Total Customers",
            f"{kpis['total_customers']:,}",
            f"{cust_share_pct:.1f}% of base",
            True,
            AMBER,
            _ICON_USERS,
        ),
        (
            "On-Time Delivery",
            f"{kpis['on_time_delivery_rate'] * 100:.1f}%",
            f"{ontime_pp:+.1f} pp vs avg",
            ontime_pp >= 0,
            TEAL,
            _ICON_PCT,
        ),
    ]
    for col, card in zip(r1_cols, cards):
        col.markdown(_kpi_card_html(*card), unsafe_allow_html=True)

    _spacer(12)

    # ── Row 2: 3 Charts (Monthly Trend | Donut Categories | Top States HBar) ───
    r2_c1, r2_c2, r2_c3 = st.columns([1.15, 1.0, 1.0], gap="medium")

    with r2_c1:
        with st.container(border=True):
            st.markdown('<div class="pbi-card-title">Monthly Revenue Trend</div>', unsafe_allow_html=True)
            _plot(chart_pbi_monthly_area(monthly_df))

    with r2_c2:
        with st.container(border=True):
            st.markdown('<div class="pbi-card-title">Sales by Top Categories</div>', unsafe_allow_html=True)
            top3_cat = cat_df.head(3).copy()
            other_rev = float(cat_df.iloc[3:]["total_revenue"].sum()) if len(cat_df) > 3 else 0.0
            donut_labels = top3_cat["primary_category"].tolist()
            donut_vals = top3_cat["total_revenue"].tolist()
            if other_rev > 0:
                donut_labels.append("Other")
                donut_vals.append(other_rev)
            _plot(chart_pbi_donut(donut_labels, donut_vals, [ROYAL_BLUE, DEEP_NAVY, AMBER, TEAL]))

    with r2_c3:
        with st.container(border=True):
            st.markdown('<div class="pbi-card-title">Sales by Top States</div>', unsafe_allow_html=True)
            top_states_rev = (
                filtered_df.groupby("customer_state", as_index=False)
                .agg(revenue=("item_subtotal", "sum"))
                .sort_values("revenue", ascending=False)
                .head(5)
            )
            _plot(chart_pbi_hbar(top_states_rev["customer_state"], top_states_rev["revenue"]))

    _spacer(10)

    # ── Row 3: 4 Charts (Top 5 Sub-Cat | Brazil Map | Top 10 Sellers | Segments) ─
    r3_c1, r3_c2, r3_c3, r3_c4 = st.columns([1.0, 1.05, 1.0, 1.0], gap="medium")

    with r3_c1:
        with st.container(border=True):
            st.markdown('<div class="pbi-card-title">Top 5 Categories by Sales</div>', unsafe_allow_html=True)
            top5_cat = cat_df.head(5)
            _plot(chart_pbi_hbar(top5_cat["primary_category"], top5_cat["total_revenue"], height=265))

    with r3_c2:
        with st.container(border=True):
            st.markdown('<div class="pbi-card-title">Orders &amp; Sales by State</div>', unsafe_allow_html=True)
            _plot(chart_pbi_brazil_map(filtered_df))

    with r3_c3:
        with st.container(border=True):
            st.markdown('<div class="pbi-card-title">Top 10 Sellers by Revenue</div>', unsafe_allow_html=True)
            if "primary_seller_id" in filtered_df.columns:
                top_sellers = (
                    filtered_df.groupby(["primary_seller_id", "seller_state"], as_index=False)
                    .agg(revenue=("item_subtotal", "sum"))
                    .sort_values("revenue", ascending=False)
                    .head(10)
                )
                seller_labels = [f"{r['primary_seller_id']} ({r['seller_state']})" for _, r in top_sellers.iterrows()]
            else:
                top_sellers = (
                    filtered_df.groupby("seller_state", as_index=False)
                    .agg(revenue=("item_subtotal", "sum"))
                    .sort_values("revenue", ascending=False)
                    .head(10)
                )
                seller_labels = [f"State {r['seller_state']}" for _, r in top_sellers.iterrows()]

            max_s_rev = float(top_sellers["revenue"].max()) if not top_sellers.empty else 1.0
            rows_html = ""
            for rank, (lbl, (_, sr)) in enumerate(zip(seller_labels, top_sellers.iterrows()), 1):
                pct_w = round((sr["revenue"] / max_s_rev) * 100.0, 1)
                rows_html += (
                    f'<div class="pbi-rank-row">'
                    f'<div class="pbi-rank-name">{rank}. {lbl}</div>'
                    f'<div class="pbi-bar-bg"><div class="pbi-bar-fill" style="width:{pct_w}%;"></div></div>'
                    f'<div class="pbi-rank-val">{_fmt_compact_brl(sr["revenue"])}</div>'
                    f'</div>'
                )
            st.markdown(f'<div style="height:265px;overflow-y:auto;">{rows_html}</div>', unsafe_allow_html=True)

    with r3_c4:
        with st.container(border=True):
            st.markdown('<div class="pbi-card-title">Revenue by Customer Segment</div>', unsafe_allow_html=True)
            _plot(
                chart_pbi_donut(
                    rfm_summary_df["segment"].tolist(),
                    rfm_summary_df["total_revenue"].tolist(),
                    [ROYAL_BLUE, DEEP_NAVY, AMBER, TEAL],
                    height=265,
                )
            )

    _spacer(10)

    # ── Row 4: 3 Cards (Summary Table | Orders vs Delivery Combo | Sparkline KPI)
    r4_c1, r4_c2, r4_c3 = st.columns([1.05, 1.15, 0.95], gap="medium")

    with r4_c1:
        with st.container(border=True):
            st.markdown('<div class="pbi-card-title">Top Categories Performance</div>', unsafe_allow_html=True)
            top_tbl = cat_df.head(5).copy()
            tot_orders_sum = int(cat_df["total_orders"].sum())
            tot_rev_sum = float(cat_df["total_revenue"].sum())
            overall_rating = float(filtered_df["review_score"].mean())

            tbody = ""
            for _, row in top_tbl.iterrows():
                tbody += (
                    f"<tr>"
                    f"<td>{row['primary_category']}</td>"
                    f"<td>{int(row['total_orders']):,}</td>"
                    f"<td>R$ {row['total_revenue']:,.0f}</td>"
                    f"<td>{row['avg_review_score']:.2f} ★</td>"
                    f"</tr>"
                )
            tbody += (
                f"<tr class='pbi-total-row'>"
                f"<td>Total (All Categories)</td>"
                f"<td>{tot_orders_sum:,}</td>"
                f"<td>R$ {tot_rev_sum:,.0f}</td>"
                f"<td>{overall_rating:.2f} ★</td>"
                f"</tr>"
            )
            st.markdown(
                f"<div style='height:270px;overflow-y:auto;'>"
                f"<table class='pbi-table'>"
                f"<thead><tr><th>Category</th><th>Orders</th><th>Revenue</th><th>Rating</th></tr></thead>"
                f"<tbody>{tbody}</tbody>"
                f"</table></div>",
                unsafe_allow_html=True,
            )

    with r4_c2:
        with st.container(border=True):
            st.markdown('<div class="pbi-card-title">Monthly Orders vs. On-Time Delivery Rate</div>', unsafe_allow_html=True)
            _plot(chart_pbi_orders_vs_delivery(orders_deliv_df))

    with r4_c3:
        with st.container(border=True):
            st.markdown('<div class="pbi-card-title">KPI Summary</div>', unsafe_allow_html=True)
            rev_spark = _sparkline_svg(monthly_df["total_revenue"].tail(12).tolist(), GREEN)
            aov_spark = _sparkline_svg(monthly_df["avg_order_value"].fillna(0).tail(12).tolist(), GREEN)
            deliv_spark = _sparkline_svg(orders_deliv_df["on_time_pct"].tail(12).tolist(), ROYAL_BLUE)

            st.markdown(
                f"""
                <div style="height:270px;display:flex;flex-direction:column;justify-content:space-around;">
                    <div class="pbi-spark-row">
                        <div class="pbi-spark-left">
                            <div class="pbi-spark-icon" style="background:{ROYAL_BLUE};">{_ICON_DOLLAR}</div>
                            <div>
                                <div class="pbi-kpi-label">Total Revenue</div>
                                <div style="font-size:1.1rem;font-weight:800;color:#0F172A;">
                                    {_fmt_compact_brl(kpis['total_revenue'])}
                                    <span style="font-size:0.74rem;color:#10B981;font-weight:600;"> ▲ {rev_delta_pct:+.1f}%</span>
                                </div>
                            </div>
                        </div>
                        {rev_spark}
                    </div>
                    <div class="pbi-spark-row">
                        <div class="pbi-spark-left">
                            <div class="pbi-spark-icon" style="background:{GREEN};">{_ICON_TREND}</div>
                            <div>
                                <div class="pbi-kpi-label">Average Order Value</div>
                                <div style="font-size:1.1rem;font-weight:800;color:#0F172A;">
                                    R$ {kpis['avg_order_value']:,.2f}
                                    <span style="font-size:0.74rem;color:#10B981;font-weight:600;"> ▲ {aov_delta_pct:+.1f}%</span>
                                </div>
                            </div>
                        </div>
                        {aov_spark}
                    </div>
                    <div class="pbi-spark-row">
                        <div class="pbi-spark-left">
                            <div class="pbi-spark-icon" style="background:{AMBER};">{_ICON_PCT}</div>
                            <div>
                                <div class="pbi-kpi-label">On-Time Delivery</div>
                                <div style="font-size:1.1rem;font-weight:800;color:#0F172A;">
                                    {kpis['on_time_delivery_rate']*100:.1f}%
                                    <span style="font-size:0.74rem;color:{'#10B981' if ontime_pp >= 0 else '#EF4444'};font-weight:600;">
                                        {'▲' if ontime_pp >= 0 else '▼'} {ontime_pp:+.1f} pp
                                    </span>
                                </div>
                            </div>
                        </div>
                        {deliv_spark}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    # ── Row 5: Bottom Dynamic Insight Banner ───────────────────────────────────
    top_state_row = (
        filtered_df.groupby("customer_state", as_index=False)
        .agg(revenue=("item_subtotal", "sum"))
        .sort_values("revenue", ascending=False)
        .iloc[0]
    )
    top_cat_name = cat_df.iloc[0]["primary_category"] if not cat_df.empty else "N/A"
    trend_word = "grown" if rev_delta_pct >= 0 else "softened"
    st.markdown(
        f"""
        <div class="pbi-insight-banner">
            <span style="font-size:1.15rem;">💡</span>
            <span class="pbi-insight-tag">Insight:</span>
            <span>
                Monthly revenue has {trend_word} by <b>{rev_delta_pct:+.1f}%</b> vs. the prior month,
                while <b>{top_state_row['customer_state']}</b> leads all states ({_fmt_compact_brl(top_state_row['revenue'])})
                and <b>{top_cat_name}</b> is the top-performing product category at a
                <b>{kpis['on_time_delivery_rate']*100:.1f}%</b> on-time delivery rate.
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ══════════════════════════════════════════════════════════════════════════════
#  PAGE 2: SALES & ORDERS
# ══════════════════════════════════════════════════════════════════════════════
elif st.session_state.active_page == "Sales & Orders":
    with st.container(border=True):
        st.subheader("Monthly Revenue, 3-Month Rolling Average & Order Volume")
        _plot(chart_monthly_combo(monthly_df))

    _spacer(14)
    c1, c2 = st.columns(2, gap="large")
    with c1:
        with st.container(border=True):
            st.subheader("Payment Method → Installment Tier Sunburst")
            _plot(chart_payment_sunburst(filtered_df))
    with c2:
        with st.container(border=True):
            st.subheader("Monthly Performance Ledger")
            tbl = monthly_df.copy()
            tbl["total_revenue"] = tbl["total_revenue"].apply(lambda v: f"R$ {v:,.2f}")
            tbl["avg_order_value"] = tbl["avg_order_value"].apply(lambda v: f"R$ {v:,.2f}")
            tbl["rolling_3m_revenue"] = tbl["rolling_3m_revenue"].apply(lambda v: f"R$ {v:,.2f}")
            tbl.columns = ["Month", "Orders", "Revenue", "AOV", "3M Rolling Avg"]
            st.dataframe(tbl, use_container_width=True, hide_index=True, height=430)


# ══════════════════════════════════════════════════════════════════════════════
#  PAGE 3: PRODUCTS & CATEGORIES
# ══════════════════════════════════════════════════════════════════════════════
elif st.session_state.active_page == "Products & Categories":
    c1, c2 = st.columns(2, gap="large")
    with c1:
        with st.container(border=True):
            st.subheader("Top 10 Categories Pareto (Revenue & Order Volume)")
            _plot(chart_category_pareto(cat_df))
    with c2:
        with st.container(border=True):
            st.subheader("Delivery Duration Distribution (Top 8 Categories)")
            _plot(chart_category_duration_distribution(filtered_df))

    _spacer(14)
    with st.container(border=True):
        st.subheader("Complete Category Scorecard")
        cat_tbl = cat_df.copy()
        cat_tbl["total_revenue"] = cat_tbl["total_revenue"].apply(lambda v: f"R$ {v:,.2f}")
        cat_tbl["avg_review_score"] = cat_tbl["avg_review_score"].round(2)
        cat_tbl.columns = ["Category", "Total Revenue", "Unique Orders", "Avg Review Score"]
        st.dataframe(cat_tbl, use_container_width=True, hide_index=True)


# ══════════════════════════════════════════════════════════════════════════════
#  PAGE 4: CUSTOMERS (RFM)
# ══════════════════════════════════════════════════════════════════════════════
elif st.session_state.active_page == "Customers (RFM)":
    seg_cols = st.columns(4, gap="medium")
    for idx, (_, row) in enumerate(rfm_summary_df.head(4).iterrows()):
        seg_cols[idx].metric(
            label=str(row["segment"]),
            value=f"{int(row['customers']):,} buyers",
            delta=f"{row['revenue_share_pct']:.1f}% rev • Avg R$ {row['avg_monetary']:,.0f}",
        )

    _spacer(14)
    c1, c2 = st.columns(2, gap="large")
    with c1:
        with st.container(border=True):
            st.subheader("3D RFM Customer Persona Space")
            _plot(chart_rfm_3d(rfm_df))
    with c2:
        with st.container(border=True):
            st.subheader("2D Recency vs. Monetary Strategic Matrix")
            _plot(chart_rfm_2d_bubble(rfm_df))

    _spacer(14)
    v1, v2 = st.columns(2, gap="large")
    with v1:
        with st.container(border=True):
            st.subheader("Cluster Validation (Elbow & Silhouette K=2..7)")
            _plot(
                chart_cluster_validation(
                    rfm_res["inertia_values"],
                    rfm_res["silhouette_scores"],
                    rfm_res["optimal_k"],
                )
            )
    with v2:
        with st.container(border=True):
            st.subheader("Segment Action Plan")
            act = rfm_summary_df.copy()
            act["avg_monetary"] = act["avg_monetary"].apply(lambda v: f"R$ {v:,.2f}")
            act = act[["segment", "customers", "revenue_share_pct", "avg_monetary", "retention_strategy"]]
            act.columns = ["Segment", "Customers", "Rev Share (%)", "Avg Spend", "Retention Strategy"]
            st.dataframe(act, use_container_width=True, hide_index=True, height=410)


# ══════════════════════════════════════════════════════════════════════════════
#  PAGE 5: DELIVERY & LOGISTICS (Operations + Predictive ML Simulator)
# ══════════════════════════════════════════════════════════════════════════════
elif st.session_state.active_page == "Delivery & Logistics":
    d1, d2 = st.columns(2, gap="large")
    with d1:
        with st.container(border=True):
            st.subheader("State-Wise Delivery Delay (Early vs. Late)")
            _plot(chart_state_delay_diverging(state_deliv_df))
    with d2:
        with st.container(border=True):
            st.subheader("Delivery Timeliness vs. Review Score (100% Stacked)")
            _plot(chart_review_vs_timeliness(filtered_df))

    _spacer(14)
    with st.container(border=True):
        st.subheader("Freight Cost vs. Shipping Distance (with OLS Trendline)")
        _plot(chart_freight_vs_distance_ols(filtered_df))

    _spacer(16)
    with st.spinner("Loading leak-free ML models..."):
        reg_res, clf_res = train_ml_bundle(len(master_df))

    sim_left, sim_right = st.columns([1, 1.3], gap="large")
    with sim_left:
        with st.container(border=True):
            st.subheader("🔮 What-If Delivery & Late Risk Simulator")
            state_list = sorted(master_df["customer_state"].unique().tolist())
            cat_list = sorted(master_df["primary_category"].unique().tolist())

            with st.form("what_if_form_pbi"):
                rt1, rt2 = st.columns(2, gap="medium")
                with rt1:
                    seller_state = st.selectbox("Origin State", state_list, index=state_list.index("SP") if "SP" in state_list else 0)
                with rt2:
                    customer_state = st.selectbox("Destination State", state_list, index=state_list.index("RJ") if "RJ" in state_list else 0)
                category = st.selectbox("Product Category", cat_list)
                est_days = st.slider("Estimated SLA Window (days)", 5, 50, 15, 1)

                pk1, pk2 = st.columns(2, gap="medium")
                with pk1:
                    weight_g = st.number_input("Weight (g)", 50, 50000, 1500, 100)
                    length_cm = st.number_input("Length (cm)", 5, 150, 30, 2)
                    item_price = st.number_input("Item Subtotal (R$)", 10.0, 5000.0, 180.0, 10.0)
                with pk2:
                    height_cm = st.number_input("Height (cm)", 2, 120, 15, 2)
                    width_cm = st.number_input("Width (cm)", 5, 150, 25, 2)
                    freight_val = st.number_input("Freight Cost (R$)", 5.0, 300.0, 28.0, 2.0)

                total_items = st.slider("Total Items", 1, 15, 1, 1)
                submitted = st.form_submit_button("🚀 Predict Delivery & Late Risk", use_container_width=True, type="primary")

    if submitted or "sim_prediction" not in st.session_state:
        st.session_state.sim_prediction = (
            predict_order_risk(
                reg_res,
                clf_res,
                {
                    "seller_state": seller_state,
                    "customer_state": customer_state,
                    "primary_category": category,
                    "total_weight_g": weight_g,
                    "length_cm": length_cm,
                    "height_cm": height_cm,
                    "width_cm": width_cm,
                    "total_freight": freight_val,
                    "item_subtotal": item_price,
                    "estimated_days": est_days,
                    "total_items": total_items,
                },
            ),
            est_days,
            seller_state,
            customer_state,
        )

    pred, promised_days, s_st, c_st = st.session_state.sim_prediction
    with sim_right:
        with st.container(border=True):
            st.subheader(f"Live Prediction: {s_st} → {c_st} ({pred['distance_km']:,.1f} km)")
            g1, g2 = st.columns(2, gap="medium")
            with g1:
                _plot(chart_delivery_bullet_gauge(pred["predicted_days"], float(promised_days)))
            with g2:
                _plot(chart_risk_dial_gauge(pred["late_probability"]))
            if not pred["drivers_df"].empty:
                _plot(chart_prediction_drivers(pred["drivers_df"]))

    _spacer(14)
    with st.expander("📐 Model Benchmarks & Diagnostics (DummyRegressor vs. Class-Balanced RandomForest)", expanded=False):
        m1, m2, m3, m4 = st.columns(4, gap="medium")
        m1.metric("Regression RMSE", f"{reg_res['model_rmse']:.2f} d", f"{reg_res['rmse_improvement_pct']:+.1f}% vs Dummy")
        m2.metric("Regression R² / MAE", f"{reg_res['r2']:.3f}", f"MAE: {reg_res['model_mae']:.2f} d")
        m3.metric("Classifier F1 / AUC", f"{clf_res['f1']*100:.1f}%", f"ROC-AUC: {clf_res['roc_auc']:.3f}")
        m4.metric("Precision / Recall", f"{clf_res['precision']*100:.1f}%", f"Recall: {clf_res['recall']*100:.1f}%")

        b1, b2 = st.columns(2, gap="large")
        with b1:
            _plot(chart_confusion_matrix(clf_res["confusion_matrix"]))
        with b2:
            _plot(chart_feature_importance(clf_res["feature_importance_df"], "Classifier Feature Importance", TEAL))


# ══════════════════════════════════════════════════════════════════════════════
#  PAGE 6: AI ASSISTANT
# ══════════════════════════════════════════════════════════════════════════════
elif st.session_state.active_page == "AI Assistant":
    _, chat_center, _ = st.columns([0.4, 5.2, 0.4])
    with chat_center:
        with st.container(border=True):
            st.subheader("🤖 Conversational BI Assistant")
            st.caption("Deterministic intent & entity router supporting state, year, and category queries (zero raw SQL).")

            if "chat_history" not in st.session_state:
                st.session_state.chat_history = [
                    {
                        "role": "assistant",
                        "content": (
                            "Hello! Ask me about **monthly sales trends**, **top categories**, "
                            "**state delivery delays**, **payment breakdowns**, or **RFM customer segments**."
                        ),
                        "table": None,
                        "figure": None,
                    }
                ]

            starters = [
                "Show monthly sales trends",
                "What are the top selling categories?",
                "Summarize delivery delays across states",
                "Show RFM customer cluster breakdown",
                "Break down payment methods",
                "Give me an executive KPI summary for SP",
            ]
            assistant = BI_Assistant(filtered_df, rfm_summary_df=rfm_summary_df)
            pill_cols = st.columns(3, gap="small")
            for idx, prompt_text in enumerate(starters):
                if pill_cols[idx % 3].button(prompt_text, key=f"pill_{idx}", use_container_width=True):
                    res = assistant.respond_rich(prompt_text)
                    st.session_state.chat_history.append({"role": "user", "content": prompt_text, "table": None, "figure": None})
                    st.session_state.chat_history.append({
                        "role": "assistant",
                        "content": res["text"],
                        "table": res["table"],
                        "figure": res["figure"],
                    })
                    st.rerun()

            st.divider()
            for msg in st.session_state.chat_history:
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])
                    if msg.get("table") is not None and not msg["table"].empty:
                        st.dataframe(msg["table"], use_container_width=True, hide_index=True)
                    if msg.get("figure") is not None:
                        _plot(msg["figure"])

            if user_query := st.chat_input("Ask a question (e.g., 'Monthly sales in RJ for 2018')..."):
                st.session_state.chat_history.append({"role": "user", "content": user_query, "table": None, "figure": None})
                res = assistant.respond_rich(user_query)
                st.session_state.chat_history.append({
                    "role": "assistant",
                    "content": res["text"],
                    "table": res["table"],
                    "figure": res["figure"],
                })
                st.rerun()
