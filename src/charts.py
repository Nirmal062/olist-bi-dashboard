"""
src/charts.py
Dedicated Plotly visualization factory enforcing an uncluttered executive aesthetic:
  - Colorblind-safe palette: Deep Navy (#1E3A8A), Teal (#0D9488),
    Soft Amber (#D97706), Coral Red (#E11D48), Muted Slate (#64748B)
  - Transparent chart backgrounds, minimum height 440px-480px
  - Generous margins + automargin=True; no redundant internal Plotly titles
    (card headers in app.py own the title/takeaway so legends never collide)
  - Categorical axes show every bar label cleanly (no nticks truncation)
"""

from __future__ import annotations

from typing import Dict

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

NAVY = "#1E3A8A"
TEAL = "#0D9488"
AMBER = "#D97706"
CORAL = "#E11D48"
SLATE = "#64748B"
INK = "#0F172A"

SEGMENT_COLORS: Dict[str, str] = {
    "Champions": TEAL,
    "Loyal Repeat Buyers": NAVY,
    "Promising Recent Shoppers": AMBER,
    "At-Risk / Hibernating": CORAL,
}


def _apply_clean_layout(
    fig: go.Figure,
    height: int = 460,
    unified_x: bool = False,
    show_legend: bool = True,
    top_margin: int = 56,
    right_margin: int = 36,
    x_is_category: bool = False,
    y_is_category: bool = False,
) -> go.Figure:
    fig.update_layout(
        title=None,
        template="plotly_white",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=max(440, height),
        margin=dict(l=50, r=right_margin, t=top_margin, b=50),
        showlegend=show_legend,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.03,
            xanchor="left",
            x=0.0,
            bgcolor="rgba(0,0,0,0)",
            font=dict(size=12),
        ),
        font=dict(family="Inter, sans-serif", color="#1E293B", size=12),
        hovermode="x unified" if unified_x else "closest",
    )

    x_cfg = dict(
        automargin=True,
        showgrid=False,
        zeroline=False,
        linecolor="rgba(100,116,139,0.28)",
    )
    if not x_is_category:
        x_cfg["nticks"] = 7
    else:
        x_cfg["tickmode"] = "linear"
    fig.update_xaxes(**x_cfg)

    y_cfg = dict(
        automargin=True,
        showgrid=not y_is_category,
        gridcolor="rgba(100,116,139,0.16)",
        griddash="dot",
        zeroline=False,
    )
    if not y_is_category:
        y_cfg["nticks"] = 7
    else:
        y_cfg["tickmode"] = "linear"
    fig.update_yaxes(**y_cfg)

    return fig


# ══════════════════════════════════════════════════════════════════════════════
#  TAB 1 — Executive Overview
# ══════════════════════════════════════════════════════════════════════════════
def chart_monthly_combo(monthly_df: pd.DataFrame) -> go.Figure:
    fig = make_subplots(specs=[[{"secondary_y": True}]])

    fig.add_trace(
        go.Bar(
            x=monthly_df["order_year_month"],
            y=monthly_df["total_revenue"],
            name="Monthly Revenue (R$)",
            marker_color="rgba(30, 58, 138, 0.24)",
            marker_line_color=NAVY,
            marker_line_width=1,
            hovertemplate="Revenue: R$ %{y:,.0f}<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=monthly_df["order_year_month"],
            y=monthly_df["rolling_3m_revenue"],
            name="3M Rolling Avg (R$)",
            mode="lines",
            line=dict(color=NAVY, width=3),
            hovertemplate="3M Avg: R$ %{y:,.0f}<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=monthly_df["order_year_month"],
            y=monthly_df["total_orders"],
            name="Order Volume",
            mode="lines+markers",
            line=dict(color=TEAL, width=2.4, dash="dot"),
            marker=dict(size=6),
            hovertemplate="Orders: %{y:,}<extra></extra>",
        ),
        secondary_y=True,
    )

    fig = _apply_clean_layout(fig, height=450, unified_x=True, top_margin=52)
    fig.update_yaxes(
        title_text="Revenue (R$)",
        secondary_y=False,
        nticks=7,
        showgrid=True,
        gridcolor="rgba(100,116,139,0.16)",
        griddash="dot",
    )
    fig.update_yaxes(title_text="Orders", secondary_y=True, nticks=7, showgrid=False)
    fig.update_xaxes(tickangle=-30, nticks=10, showgrid=False)
    return fig


def chart_category_pareto(cat_df: pd.DataFrame) -> go.Figure:
    top10 = cat_df.head(10).sort_values("total_revenue", ascending=True).copy()
    top10["label"] = top10["total_revenue"].apply(lambda v: f" R$ {v:,.0f}")
    max_rev = float(top10["total_revenue"].max()) if not top10.empty else 1000.0

    fig = px.bar(
        top10,
        x="total_revenue",
        y="primary_category",
        orientation="h",
        color="total_orders",
        text="label",
        color_continuous_scale=["#CCFBF1", TEAL, NAVY],
        labels={
            "total_revenue": "Revenue (R$)",
            "primary_category": "",
            "total_orders": "Orders",
        },
    )
    fig.update_traces(
        textposition="outside",
        cliponaxis=False,
        hovertemplate="<b>%{y}</b><br>Revenue: R$ %{x:,.0f}<br>Orders: %{marker.color:,}<extra></extra>",
    )
    fig.update_coloraxes(
        colorbar=dict(
            title="Orders",
            thickness=12,
            len=0.72,
            x=1.04,
            xanchor="left",
        )
    )
    fig = _apply_clean_layout(
        fig,
        height=470,
        show_legend=False,
        top_margin=30,
        right_margin=105,
        y_is_category=True,
    )
    fig.update_xaxes(
        range=[0, max_rev * 1.28],
        showgrid=True,
        gridcolor="rgba(100,116,139,0.16)",
        griddash="dot",
    )
    return fig


def chart_payment_sunburst(df: pd.DataFrame) -> go.Figure:
    pay_agg = (
        df.groupby(["primary_payment_method", "installment_tier"], as_index=False)
        .agg(revenue=("total_payment", "sum"), orders=("order_id", "nunique"))
    )
    fig = px.sunburst(
        pay_agg,
        path=["primary_payment_method", "installment_tier"],
        values="revenue",
        color="primary_payment_method",
        color_discrete_map={
            "credit_card": NAVY,
            "boleto": TEAL,
            "voucher": AMBER,
            "debit_card": SLATE,
        },
        hover_data={"orders": ":,"},
    )
    fig.update_traces(
        textinfo="label+percent parent",
        hovertemplate="<b>%{label}</b><br>Payment Volume: R$ %{value:,.0f}<extra></extra>",
    )
    return _apply_clean_layout(fig, height=470, show_legend=False, top_margin=24, right_margin=24)


# ══════════════════════════════════════════════════════════════════════════════
#  TAB 2 — Operations & Delivery Analytics
# ══════════════════════════════════════════════════════════════════════════════
def chart_state_delay_diverging(state_df: pd.DataFrame) -> go.Figure:
    top_states = state_df.head(15).sort_values("avg_delay_days", ascending=True).copy()
    colors = [CORAL if v > 0 else TEAL for v in top_states["avg_delay_days"]]

    fig = go.Figure(
        go.Bar(
            x=top_states["avg_delay_days"],
            y=top_states["customer_state"],
            orientation="h",
            marker_color=colors,
            customdata=np.stack([top_states["late_rate_pct"], top_states["total_orders"]], axis=-1),
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Avg Delay: %{x:+.1f} days<br>"
                "Late Rate: %{customdata[0]:.1f}%<br>"
                "Orders: %{customdata[1]:,}<extra></extra>"
            ),
        )
    )
    fig.add_vline(x=0, line_width=1.8, line_color=INK)
    fig = _apply_clean_layout(
        fig,
        height=470,
        show_legend=False,
        top_margin=30,
        right_margin=36,
        y_is_category=True,
    )
    fig.update_xaxes(
        title_text="Avg Delay vs. Estimate (Days)",
        showgrid=True,
        gridcolor="rgba(100,116,139,0.16)",
        griddash="dot",
    )
    return fig


def chart_review_vs_timeliness(df: pd.DataFrame) -> go.Figure:
    delivered = df[df["is_delivered"] & df["delay_days"].notna()].copy()
    delivered["timeliness_bucket"] = np.where(
        delivered["delay_days"] <= 0,
        "On-Time / Early",
        np.where(delivered["delay_days"] <= 3, "1–3 Days Late", "4+ Days Late"),
    )
    delivered["star"] = delivered["review_score"].round().clip(1, 5).astype(int).astype(str) + " ★"

    counts = (
        delivered.groupby(["timeliness_bucket", "star"], as_index=False)
        .agg(orders=("order_id", "nunique"))
    )
    totals = counts.groupby("timeliness_bucket")["orders"].transform("sum")
    counts["pct"] = (counts["orders"] / totals * 100.0).round(1)

    fig = px.bar(
        counts,
        x="timeliness_bucket",
        y="pct",
        color="star",
        barmode="stack",
        category_orders={
            "timeliness_bucket": ["On-Time / Early", "1–3 Days Late", "4+ Days Late"],
            "star": ["1 ★", "2 ★", "3 ★", "4 ★", "5 ★"],
        },
        color_discrete_map={
            "1 ★": CORAL,
            "2 ★": "#FB7185",
            "3 ★": AMBER,
            "4 ★": "#38BDF8",
            "5 ★": TEAL,
        },
        text=counts["pct"].apply(lambda v: f"{v:.0f}%" if v >= 7 else ""),
        labels={"timeliness_bucket": "", "pct": "Share (%)", "star": ""},
    )
    fig.update_traces(
        textposition="inside",
        hovertemplate="<b>%{x}</b><br>%{fullData.name}: %{y:.1f}%<extra></extra>",
    )
    return _apply_clean_layout(
        fig,
        height=470,
        top_margin=56,
        x_is_category=True,
    )


def chart_category_duration_distribution(df: pd.DataFrame) -> go.Figure:
    delivered = df[
        df["is_delivered"] & df["delivery_days"].notna() & (df["delivery_days"] > 0) & (df["delivery_days"] < 75)
    ].copy()
    top_cats = delivered["primary_category"].value_counts().head(8).index.tolist()
    sub = delivered[delivered["primary_category"].isin(top_cats)]

    fig = px.box(
        sub,
        x="primary_category",
        y="delivery_days",
        color="primary_category",
        color_discrete_sequence=[NAVY, TEAL, AMBER, CORAL, SLATE, "#0284C7", "#0F766E", "#4F46E5"],
        labels={"primary_category": "", "delivery_days": "Delivery Days"},
        points=False,
    )
    fig = _apply_clean_layout(fig, height=460, show_legend=False, top_margin=30, x_is_category=True)
    fig.update_xaxes(tickangle=-25)
    return fig


def chart_freight_vs_distance_ols(df: pd.DataFrame) -> go.Figure:
    sub = df[(df["total_freight"] > 0) & (df["distance_km"] > 0) & (df["total_weight_g"] > 0)].copy()
    if len(sub) > 850:
        sub = sub.sample(850, random_state=42)

    fig = px.scatter(
        sub,
        x="distance_km",
        y="total_freight",
        color=sub["is_same_state"].map({1: "Same-State", 0: "Inter-State"}),
        trendline="ols",
        color_discrete_map={"Same-State": TEAL, "Inter-State": NAVY},
        opacity=0.6,
        labels={
            "distance_km": "Shipping Distance (km)",
            "total_freight": "Freight Cost (R$)",
            "color": "",
        },
    )
    return _apply_clean_layout(fig, height=460, top_margin=54)


# ══════════════════════════════════════════════════════════════════════════════
#  TAB 3 — Customer Segments (RFM)
# ══════════════════════════════════════════════════════════════════════════════
def chart_rfm_3d(rfm_df: pd.DataFrame) -> go.Figure:
    sample = rfm_df.sample(min(len(rfm_df), 1100), random_state=42)
    fig = px.scatter_3d(
        sample,
        x="recency",
        y="frequency",
        z="monetary",
        color="segment",
        color_discrete_map=SEGMENT_COLORS,
        opacity=0.78,
        labels={"recency": "Recency (d)", "frequency": "Frequency", "monetary": "Monetary (R$)", "segment": ""},
    )
    fig.update_traces(marker=dict(size=4))
    fig = _apply_clean_layout(fig, height=480, top_margin=72)
    fig.update_layout(margin=dict(l=20, r=20, t=72, b=20))
    return fig


def chart_rfm_2d_bubble(rfm_df: pd.DataFrame) -> go.Figure:
    sample = rfm_df.sample(min(len(rfm_df), 1100), random_state=42)
    med_r = float(rfm_df["recency"].median())
    med_m = float(rfm_df["monetary"].median())

    fig = px.scatter(
        sample,
        x="recency",
        y="monetary",
        size="frequency",
        size_max=18,
        color="segment",
        color_discrete_map=SEGMENT_COLORS,
        opacity=0.72,
        labels={
            "recency": "Recency (Days Since Last Purchase)",
            "monetary": "Monetary Spend (R$)",
            "frequency": "Orders",
            "segment": "",
        },
    )
    fig.add_vline(
        x=med_r,
        line_dash="dash",
        line_color=SLATE,
        annotation_text="Median Recency",
        annotation_position="top right",
    )
    fig.add_hline(
        y=med_m,
        line_dash="dash",
        line_color=SLATE,
        annotation_text="Median Spend",
        annotation_position="bottom right",
    )
    return _apply_clean_layout(fig, height=480, top_margin=72)


def chart_cluster_validation(inertias: Dict[int, float], silhouettes: Dict[int, float], optimal_k: int) -> go.Figure:
    ks = sorted(inertias.keys())
    fig = make_subplots(specs=[[{"secondary_y": True}]])

    fig.add_trace(
        go.Scatter(
            x=ks, y=[inertias[k] for k in ks],
            name="Elbow Inertia", mode="lines+markers",
            line=dict(color=NAVY, width=2.6),
            marker=dict(size=7),
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=ks, y=[silhouettes[k] for k in ks],
            name="Silhouette Score", mode="lines+markers",
            line=dict(color=TEAL, width=2.6, dash="dot"),
            marker=dict(size=7),
        ),
        secondary_y=True,
    )
    fig.add_vline(
        x=optimal_k,
        line_dash="dash",
        line_color=CORAL,
        annotation_text=f"K={optimal_k}",
        annotation_position="top right",
    )
    fig = _apply_clean_layout(fig, height=450, unified_x=True, top_margin=56)
    fig.update_xaxes(title_text="Number of Clusters (K)", dtick=1, showgrid=False)
    fig.update_yaxes(
        title_text="Inertia",
        secondary_y=False,
        nticks=6,
        showgrid=True,
        gridcolor="rgba(100,116,139,0.16)",
        griddash="dot",
    )
    fig.update_yaxes(
        title_text="Silhouette Score",
        secondary_y=True,
        nticks=5,
        tickformat=".2f",
        showgrid=False,
    )
    return fig


# ══════════════════════════════════════════════════════════════════════════════
#  TAB 4 — Predictive Simulator & Model Diagnostics
# ══════════════════════════════════════════════════════════════════════════════
def chart_delivery_bullet_gauge(predicted_days: float, estimated_days: float) -> go.Figure:
    max_axis = max(45, int(max(predicted_days, estimated_days) * 1.35))
    fig = go.Figure(
        go.Indicator(
            mode="number+gauge+delta",
            value=predicted_days,
            delta={"reference": estimated_days, "increasing": {"color": CORAL}, "decreasing": {"color": TEAL}},
            title={"text": f"Predicted Days vs. SLA ({estimated_days:.0f}d)", "font": {"size": 14}},
            number={"suffix": " d", "font": {"size": 28, "color": INK}},
            gauge={
                "shape": "bullet",
                "axis": {"range": [0, max_axis], "nticks": 6},
                "threshold": {"line": {"color": INK, "width": 3}, "thickness": 0.85, "value": estimated_days},
                "steps": [
                    {"range": [0, estimated_days], "color": "rgba(13, 148, 136, 0.22)"},
                    {"range": [estimated_days, max_axis], "color": "rgba(225, 29, 72, 0.18)"},
                ],
                "bar": {"color": NAVY},
            },
        )
    )
    fig = _apply_clean_layout(fig, height=440, show_legend=False)
    fig.update_layout(height=220, margin=dict(l=50, r=40, t=55, b=30))
    return fig


def chart_risk_dial_gauge(late_probability: float) -> go.Figure:
    pct = late_probability * 100.0
    dial_color = TEAL if pct < 30 else (AMBER if pct < 60 else CORAL)
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=pct,
            number={"suffix": "%", "valueformat": ".1f", "font": {"size": 30, "color": INK}},
            title={"text": "Late Delivery Risk Probability", "font": {"size": 14}},
            gauge={
                "axis": {"range": [0, 100], "nticks": 6},
                "bar": {"color": dial_color},
                "steps": [
                    {"range": [0, 30], "color": "rgba(13, 148, 136, 0.16)"},
                    {"range": [30, 60], "color": "rgba(217, 119, 6, 0.16)"},
                    {"range": [60, 100], "color": "rgba(225, 29, 72, 0.16)"},
                ],
            },
        )
    )
    fig = _apply_clean_layout(fig, height=440, show_legend=False)
    fig.update_layout(height=280, margin=dict(l=40, r=40, t=55, b=20))
    return fig


def chart_prediction_drivers(drivers_df: pd.DataFrame) -> go.Figure:
    df_sorted = drivers_df.sort_values("impact_days", key=lambda s: s.abs(), ascending=True)
    colors = [CORAL if v > 0 else TEAL for v in df_sorted["impact_days"]]
    fig = go.Figure(
        go.Bar(
            x=df_sorted["impact_days"],
            y=df_sorted["feature"],
            orientation="h",
            marker_color=colors,
            text=df_sorted["impact_days"].apply(lambda v: f"{v:+.2f} d"),
            textposition="outside",
            cliponaxis=False,
            hovertemplate="<b>%{y}</b><br>Impact: %{x:+.2f} days<extra></extra>",
        )
    )
    fig.add_vline(x=0, line_color=INK, line_width=1.5)
    fig = _apply_clean_layout(
        fig,
        height=440,
        show_legend=False,
        top_margin=36,
        right_margin=65,
        y_is_category=True,
    )
    fig.update_layout(height=320)
    fig.update_xaxes(
        title_text="Impact on Predicted Days (vs. SP→SP Baseline)",
        showgrid=True,
        gridcolor="rgba(100,116,139,0.16)",
        griddash="dot",
    )
    return fig


def chart_confusion_matrix(cm: np.ndarray) -> go.Figure:
    fig = px.imshow(
        cm,
        text_auto=True,
        color_continuous_scale=["#EFF6FF", "#93C5FD", NAVY],
        x=["Pred On-Time", "Pred Late"],
        y=["Actual On-Time", "Actual Late"],
    )
    fig.update_layout(coloraxis_showscale=False)
    fig = _apply_clean_layout(
        fig,
        height=440,
        show_legend=False,
        top_margin=36,
        x_is_category=True,
        y_is_category=True,
    )
    fig.update_yaxes(showgrid=False)
    return fig


def chart_feature_importance(fi_df: pd.DataFrame, title: str, color: str = NAVY) -> go.Figure:
    top = fi_df.head(8).sort_values("importance", ascending=True)
    fig = px.bar(
        top,
        x="importance",
        y="feature",
        orientation="h",
        color_discrete_sequence=[color],
        labels={"importance": "Relative Importance", "feature": ""},
    )
    fig.update_traces(hovertemplate="<b>%{y}</b><br>Importance: %{x:.3f}<extra></extra>")
    fig = _apply_clean_layout(
        fig,
        height=440,
        show_legend=False,
        top_margin=36,
        y_is_category=True,
    )
    fig.update_xaxes(showgrid=True, gridcolor="rgba(100,116,139,0.16)", griddash="dot")
    return fig
