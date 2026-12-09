"""
app.py
Olist E-Commerce BI, Predictive Analytics & Conversational BI Application.
Designed for generous whitespace, uncluttered bordered containers,
2-column chart balance, and crisp interactive Plotly visuals.

Launch locally with:
    streamlit run app.py
"""

from __future__ import annotations

import warnings
warnings.filterwarnings("ignore")

import pandas as pd
import streamlit as st

from src.charts import (
    NAVY,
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

# ── Page Configuration ─────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Olist Executive BI & ML Studio",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


def _spacer(px_height: int = 24) -> None:
    st.markdown(f"<div style='height: {px_height}px;'></div>", unsafe_allow_html=True)


def _plot(fig) -> None:
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


# ── Custom Spacious Executive CSS ──────────────────────────────────────────────
st.markdown(
    """
    <style>
    .stApp {
        background-color: #F8FAFC;
    }
    .block-container {
        padding-top: 2.5rem;
        padding-bottom: 2.5rem;
        padding-left: 2.5rem;
        padding-right: 2.5rem;
    }
    div[data-testid="metric-container"] {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 18px 20px;
        box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
    }
    div[data-testid="metric-container"] label {
        font-size: 0.78rem;
        font-weight: 700;
        color: #64748B;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    div[data-testid="metric-container"] div[data-testid="stMetricValue"] {
        font-size: 1.65rem;
        font-weight: 800;
        color: #0F172A;
    }
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0F172A 0%, #1E293B 100%);
    }
    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3,
    section[data-testid="stSidebar"] label,
    section[data-testid="stSidebar"] .stMarkdown p,
    section[data-testid="stSidebar"] .stCaption {
        color: #F1F5F9 !important;
    }
    section[data-testid="stSidebar"] div[data-testid="stDateInput"] > div > div,
    section[data-testid="stSidebar"] div[data-baseweb="select"] > div {
        background-color: #FFFFFF !important;
        border: 1px solid #94A3B8 !important;
        border-radius: 8px !important;
    }
    section[data-testid="stSidebar"] div[data-testid="stDateInput"] input,
    section[data-testid="stSidebar"] div[data-baseweb="input"] input,
    section[data-testid="stSidebar"] div[data-baseweb="select"] input {
        color: #0F172A !important;
        -webkit-text-fill-color: #0F172A !important;
        font-weight: 600 !important;
    }
    section[data-testid="stSidebar"] span[data-baseweb="tag"] {
        background-color: #1E3A8A !important;
        color: #FFFFFF !important;
    }
    section[data-testid="stSidebar"] span[data-baseweb="tag"] span {
        color: #FFFFFF !important;
    }
    section[data-testid="stSidebar"] svg {
        fill: #475569;
    }
    button[data-baseweb="tab"] {
        font-size: 0.94rem;
        font-weight: 600;
        padding: 10px 18px;
    }
    button[data-baseweb="tab"][aria-selected="true"] {
        color: #1E3A8A !important;
        border-bottom: 3px solid #1E3A8A !important;
    }
    .status-badge {
        background: rgba(13, 148, 136, 0.16);
        border: 1px solid rgba(45, 212, 191, 0.35);
        border-radius: 10px;
        padding: 10px 12px;
        font-size: 0.78rem;
        color: #CCFBF1 !important;
        line-height: 1.45;
    }
    .takeaway-text {
        color: #475569;
        font-size: 0.88rem;
        margin-top: -6px;
        margin-bottom: 10px;
    }
    .stChatMessage {
        padding: 14px 18px;
        border-radius: 12px;
        margin-bottom: 10px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ── Cached Loaders & ML Pipelines ──────────────────────────────────────────────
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


with st.spinner("Loading and validating grain-safe Olist dataset..."):
    master_df, data_source = load_master_data()


# ── Global Sidebar ─────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 📊 Olist BI Studio")
    st.caption("Brazilian E-Commerce Intelligence")
    st.divider()

    st.markdown("### 🎛️ Global Filters")

    min_dt = master_df["order_purchase_timestamp"].min().date()
    max_dt = master_df["order_purchase_timestamp"].max().date()
    date_range = st.date_input(
        "Purchase Date Range",
        value=(min_dt, max_dt),
        min_value=min_dt,
        max_value=max_dt,
    )

    all_states = master_df["customer_state"].value_counts().index.tolist()
    selected_states = st.multiselect(
        "Customer States",
        options=all_states,
        default=all_states[:12],
    )

    all_categories = sorted(master_df["primary_category"].dropna().unique().tolist())
    selected_categories = st.multiselect(
        "Product Categories (empty = all)",
        options=all_categories,
        default=[],
    )

    all_statuses = sorted(master_df["order_status"].dropna().unique().tolist())
    selected_statuses = st.multiselect(
        "Order Status",
        options=all_statuses,
        default=all_statuses,
    )

    filtered_df = master_df.copy()
    if isinstance(date_range, (list, tuple)) and len(date_range) == 2:
        start_d = pd.Timestamp(date_range[0])
        end_d = pd.Timestamp(date_range[1]) + pd.Timedelta(days=1)
        filtered_df = filtered_df[
            (filtered_df["order_purchase_timestamp"] >= start_d)
            & (filtered_df["order_purchase_timestamp"] < end_d)
        ]
    if selected_states:
        filtered_df = filtered_df[filtered_df["customer_state"].isin(selected_states)]
    if selected_categories:
        filtered_df = filtered_df[filtered_df["primary_category"].isin(selected_categories)]
    if selected_statuses:
        filtered_df = filtered_df[filtered_df["order_status"].isin(selected_statuses)]

    if filtered_df.empty:
        st.warning("No orders matched the active filters. Showing full dataset.")
        filtered_df = master_df.copy()

    _spacer(18)
    st.divider()
    st.markdown(
        f"""
        <div class="status-badge">
            <b>Dataset Status</b><br>
            {data_source}<br>
            <b>Active Slice:</b> {filtered_df['order_id'].nunique():,} / {len(master_df):,} orders
        </div>
        """,
        unsafe_allow_html=True,
    )


# ── Page Header & Navigation Tabs ──────────────────────────────────────────────
st.title("Olist E-Commerce BI & Predictive Studio")
st.caption(
    "Strict 1-row-per-order grain • Leak-free scikit-learn ML pipelines • Deterministic Conversational BI"
)
_spacer(10)

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📈 Executive Overview",
    "🚚 Operations & Delivery",
    "👥 Customer Segments (RFM)",
    "🔮 What-If Simulator",
    "💬 BI Assistant",
])

baseline_kpis = get_kpis(master_df)
filtered_kpis = get_kpis(filtered_df)


# ══════════════════════════════════════════════════════════════════════════════
#  TAB 1 — Executive Overview
# ══════════════════════════════════════════════════════════════════════════════
with tab1:
    _spacer(12)
    monthly_df = get_monthly_sales(filtered_df)
    order_share = (
        (filtered_kpis["total_orders"] / baseline_kpis["total_orders"] * 100.0)
        if baseline_kpis["total_orders"]
        else 0.0
    )
    aov_delta = filtered_kpis["avg_order_value"] - baseline_kpis["avg_order_value"]
    ontime_delta_pp = (
        filtered_kpis["on_time_delivery_rate"] - baseline_kpis["on_time_delivery_rate"]
    ) * 100.0

    rev_mom_delta = "—"
    if len(monthly_df) >= 2 and monthly_df["total_revenue"].iloc[-2] > 0:
        mom = (monthly_df["total_revenue"].iloc[-1] / monthly_df["total_revenue"].iloc[-2] - 1.0) * 100.0
        rev_mom_delta = f"{mom:+.1f}% MoM"

    # Row 1: 4 Spacious KPI Cards
    k1, k2, k3, k4 = st.columns(4, gap="large")
    k1.metric("Total Orders", f"{filtered_kpis['total_orders']:,}", f"{order_share:.1f}% of total")
    k2.metric("Total Revenue", f"R$ {filtered_kpis['total_revenue']:,.2f}", rev_mom_delta)
    k3.metric("Average Order Value", f"R$ {filtered_kpis['avg_order_value']:,.2f}", f"R$ {aov_delta:+,.2f} vs baseline")
    k4.metric("On-Time Delivery Rate", f"{filtered_kpis['on_time_delivery_rate']*100:.1f}%", f"{ontime_delta_pp:+.1f} pp vs baseline")

    _spacer(24)

    # Row 2: Full-Width Dual-Axis Combo Chart
    with st.container(border=True):
        st.subheader("Revenue & Order Momentum")
        st.markdown(
            "<p class='takeaway-text'>Tracks monthly item revenue alongside a 3-month rolling average and order volume trend.</p>",
            unsafe_allow_html=True,
        )
        _plot(chart_monthly_combo(monthly_df))

    _spacer(24)

    # Row 3: 2 Equal Columns
    col_l, col_r = st.columns(2, gap="large")
    with col_l:
        with st.container(border=True):
            st.subheader("Category Revenue Leaders")
            st.markdown(
                "<p class='takeaway-text'>Top 10 categories ranked by total revenue and shaded by unique order volume.</p>",
                unsafe_allow_html=True,
            )
            cat_df = get_category_performance(filtered_df)
            _plot(chart_category_pareto(cat_df))

    with col_r:
        with st.container(border=True):
            st.subheader("Payment Mix & Installments")
            st.markdown(
                "<p class='takeaway-text'>Hierarchical share of payment volume across methods and credit installment tiers.</p>",
                unsafe_allow_html=True,
            )
            _plot(chart_payment_sunburst(filtered_df))


# ══════════════════════════════════════════════════════════════════════════════
#  TAB 2 — Operations & Delivery Analytics
# ══════════════════════════════════════════════════════════════════════════════
with tab2:
    _spacer(12)
    delivered_sub = filtered_df[
        filtered_df["is_delivered"] & filtered_df["delivery_days"].notna() & (filtered_df["delivery_days"] > 0)
    ]

    if delivered_sub.empty:
        st.info("No delivered orders match the selected sidebar filters.")
    else:
        # Row 1: 2 Equal Columns
        r1_l, r1_r = st.columns(2, gap="large")
        with r1_l:
            with st.container(border=True):
                st.subheader("Regional Delivery Performance")
                st.markdown(
                    "<p class='takeaway-text'>Negative bars indicate early deliveries; positive coral bars highlight late-prone states.</p>",
                    unsafe_allow_html=True,
                )
                state_deliv = get_delivery_by_state(filtered_df)
                _plot(chart_state_delay_diverging(state_deliv))

        with r1_r:
            with st.container(border=True):
                st.subheader("Timeliness Impact on Customer Ratings")
                st.markdown(
                    "<p class='takeaway-text'>1-star reviews spike sharply once deliveries slip more than 3 days past SLA.</p>",
                    unsafe_allow_html=True,
                )
                _plot(chart_review_vs_timeliness(filtered_df))

        _spacer(24)

        # Row 2: 2 Equal Columns
        r2_l, r2_r = st.columns(2, gap="large")
        with r2_l:
            with st.container(border=True):
                st.subheader("Fulfillment Duration by Category")
                st.markdown(
                    "<p class='takeaway-text'>Median and interquartile spread of delivery days across the top 8 product categories.</p>",
                    unsafe_allow_html=True,
                )
                _plot(chart_category_duration_distribution(filtered_df))

        with r2_r:
            with st.container(border=True):
                st.subheader("Freight Cost vs. Route Distance")
                st.markdown(
                    "<p class='takeaway-text'>Linear OLS trendline illustrates how inter-state shipping distance drives freight pricing.</p>",
                    unsafe_allow_html=True,
                )
                _plot(chart_freight_vs_distance_ols(filtered_df))


# ══════════════════════════════════════════════════════════════════════════════
#  TAB 3 — Customer Segments (RFM)
# ══════════════════════════════════════════════════════════════════════════════
with tab3:
    _spacer(12)
    delivered_rfm = filtered_df[filtered_df["is_delivered"] & filtered_df["item_subtotal"].notna()]
    if delivered_rfm["customer_unique_id"].nunique() < 20:
        st.warning("Fewer than 20 customers in active filter; displaying RFM segmentation on full dataset.")
        rfm_source = master_df
    else:
        rfm_source = filtered_df

    with st.spinner("Computing log-scaled K-Means RFM segments (K=2..7 validation)..."):
        rfm_res = compute_rfm_segments(rfm_source)

    rfm_df = rfm_res["rfm_df"]
    summary_df = rfm_res["summary_df"]

    # Row 1: 4 Segment Summary Cards
    seg_cols = st.columns(4, gap="large")
    for idx, (_, row) in enumerate(summary_df.head(4).iterrows()):
        with seg_cols[idx]:
            st.metric(
                label=str(row["segment"]),
                value=f"{int(row['customers']):,} buyers",
                delta=f"{row['revenue_share_pct']:.1f}% rev • Avg R$ {row['avg_monetary']:,.0f}",
            )

    _spacer(24)

    # Row 2: 2 Equal Columns (3D RFM & 2D Bubble)
    s_l, s_r = st.columns(2, gap="large")
    with s_l:
        with st.container(border=True):
            st.subheader("3D RFM Persona Space")
            st.markdown(
                "<p class='takeaway-text'>Visualizes K-Means separation across Recency, Frequency, and Monetary axes.</p>",
                unsafe_allow_html=True,
            )
            _plot(chart_rfm_3d(rfm_df))

    with s_r:
        with st.container(border=True):
            st.subheader("Recency vs. Monetary Matrix")
            st.markdown(
                "<p class='takeaway-text'>Bubble size reflects order frequency relative to median recency and spend quadrants.</p>",
                unsafe_allow_html=True,
            )
            _plot(chart_rfm_2d_bubble(rfm_df))

    _spacer(24)

    # Row 3: 2 Equal Columns (Cluster Validation & Styled Action Plan Table)
    v_l, v_r = st.columns(2, gap="large")
    with v_l:
        with st.container(border=True):
            st.subheader("Cluster Validation (Elbow & Silhouette)")
            st.markdown(
                f"<p class='takeaway-text'>Evaluates cluster compactness and separation across K=2..7, confirming K={rfm_res['optimal_k']}.</p>",
                unsafe_allow_html=True,
            )
            _plot(
                chart_cluster_validation(
                    rfm_res["inertia_values"],
                    rfm_res["silhouette_scores"],
                    rfm_res["optimal_k"],
                )
            )

    with v_r:
        with st.container(border=True):
            st.subheader("Segment Action Plan")
            st.markdown(
                "<p class='takeaway-text'>Headcount, revenue contribution, average spend, and targeted retention playbook.</p>",
                unsafe_allow_html=True,
            )
            action_tbl = summary_df.copy()
            action_tbl["avg_recency"] = action_tbl["avg_recency"].round(1)
            action_tbl["avg_frequency"] = action_tbl["avg_frequency"].round(2)
            action_tbl["avg_monetary"] = action_tbl["avg_monetary"].apply(lambda v: f"R$ {v:,.2f}")
            action_tbl = action_tbl[
                ["segment", "customers", "revenue_share_pct", "avg_monetary", "retention_strategy"]
            ]
            action_tbl.columns = ["Segment", "Customers", "Rev Share (%)", "Avg Spend", "Retention Strategy"]
            st.dataframe(action_tbl, use_container_width=True, hide_index=True, height=390)


# ══════════════════════════════════════════════════════════════════════════════
#  TAB 4 — What-If Predictive Simulator
# ══════════════════════════════════════════════════════════════════════════════
with tab4:
    _spacer(12)
    with st.spinner("Training leak-free Regression & Classification pipelines..."):
        reg_res, clf_res = train_ml_bundle(len(master_df))

    # 2-Column Simulator Split ([1, 1.3], gap="large")
    sim_left, sim_right = st.columns([1, 1.3], gap="large")

    with sim_left:
        with st.container(border=True):
            st.subheader("Order Simulation Parameters")
            st.markdown(
                "<p class='takeaway-text'>Adjust route, SLA window, package specs, and pricing to run live inference.</p>",
                unsafe_allow_html=True,
            )
            state_list = sorted(master_df["customer_state"].unique().tolist())
            cat_list = sorted(master_df["primary_category"].unique().tolist())

            with st.form("what_if_simulator_form"):
                st.markdown("**Route & Timing**")
                rt1, rt2 = st.columns(2, gap="medium")
                with rt1:
                    seller_state = st.selectbox(
                        "Origin State (Seller)",
                        state_list,
                        index=state_list.index("SP") if "SP" in state_list else 0,
                    )
                with rt2:
                    customer_state = st.selectbox(
                        "Destination State",
                        state_list,
                        index=state_list.index("RJ") if "RJ" in state_list else 0,
                    )
                category = st.selectbox("Product Category", cat_list)
                est_days = st.slider("Estimated SLA Window (days)", min_value=5, max_value=50, value=15, step=1)

                st.divider()
                st.markdown("**Package & Pricing**")
                pk1, pk2 = st.columns(2, gap="medium")
                with pk1:
                    weight_g = st.number_input("Weight (g)", min_value=50, max_value=50000, value=1500, step=100)
                    length_cm = st.number_input("Length (cm)", min_value=5, max_value=150, value=30, step=2)
                    item_price = st.number_input("Item Subtotal (R$)", min_value=10.0, max_value=5000.0, value=180.0, step=10.0)
                with pk2:
                    height_cm = st.number_input("Height (cm)", min_value=2, max_value=120, value=15, step=2)
                    width_cm = st.number_input("Width (cm)", min_value=5, max_value=150, value=25, step=2)
                    freight_val = st.number_input("Freight Cost (R$)", min_value=5.0, max_value=300.0, value=28.0, step=2.0)

                total_items = st.slider("Total Items in Order", min_value=1, max_value=15, value=1, step=1)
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
            st.subheader("Live Prediction & Risk Attribution")
            st.markdown(
                f"<p class='takeaway-text'>Route: <b>{s_st} → {c_st}</b> ({pred['distance_km']:,.1f} km • "
                f"{'Same-State' if pred['is_same_state'] else 'Inter-State'} • Volume {pred['total_volume_cm3']:,.0f} cm³)</p>",
                unsafe_allow_html=True,
            )
            g_left, g_right = st.columns(2, gap="large")
            with g_left:
                _plot(chart_delivery_bullet_gauge(pred["predicted_days"], float(promised_days)))
            with g_right:
                _plot(chart_risk_dial_gauge(pred["late_probability"]))

            if not pred["drivers_df"].empty:
                _plot(chart_prediction_drivers(pred["drivers_df"]))
            else:
                st.info("Input profile matches the standard SP→SP baseline.")

    _spacer(24)

    # Model Evaluation & Validation Diagnostics (2 Equal Columns per row)
    with st.expander("📐 Model Evaluation Benchmarks & Diagnostics (DummyRegressor Baseline vs. Class-Balanced RF)", expanded=True):
        m1, m2, m3, m4 = st.columns(4, gap="large")
        m1.metric("Regression RMSE", f"{reg_res['model_rmse']:.2f} d", f"{reg_res['rmse_improvement_pct']:+.1f}% vs Dummy ({reg_res['baseline_rmse']:.2f}d)")
        m2.metric("Regression R² / MAE", f"{reg_res['r2']:.3f}", f"MAE: {reg_res['model_mae']:.2f} days")
        m3.metric("Classifier F1 / ROC-AUC", f"{clf_res['f1']*100:.1f}%", f"ROC-AUC: {clf_res['roc_auc']:.3f}")
        m4.metric("Precision / Recall", f"{clf_res['precision']*100:.1f}%", f"Recall: {clf_res['recall']*100:.1f}% • Acc: {clf_res['accuracy']*100:.1f}%")

        _spacer(16)
        d_left, d_right = st.columns(2, gap="large")
        with d_left:
            with st.container(border=True):
                st.subheader("Annotated Confusion Matrix")
                _plot(chart_confusion_matrix(clf_res["confusion_matrix"]))
        with d_right:
            with st.container(border=True):
                st.subheader("Late Risk Classifier Feature Importance")
                _plot(chart_feature_importance(clf_res["feature_importance_df"], "Late Risk Classifier Feature Importance", TEAL))


# ══════════════════════════════════════════════════════════════════════════════
#  TAB 5 — Conversational BI Assistant
# ══════════════════════════════════════════════════════════════════════════════
with tab5:
    _spacer(12)
    _, chat_center, _ = st.columns([0.5, 5, 0.5])

    with chat_center:
        with st.container(border=True):
            st.subheader("💬 Conversational BI Assistant")
            st.markdown(
                "<p class='takeaway-text'>Deterministic intent & entity router (no raw SQL) supporting state, year, and category queries.</p>",
                unsafe_allow_html=True,
            )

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

            assistant = BI_Assistant(filtered_df, rfm_summary_df=summary_df)
            pill_cols = st.columns(3, gap="medium")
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

            _spacer(16)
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
