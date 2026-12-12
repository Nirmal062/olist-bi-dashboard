"""
src/charts.py
Plotly visualization factory styled after the executive Power BI theme:
  - Navy (#061539), Royal Blue (#0066FF), Teal (#008080),
    Emerald Green (#10B981), Purple (#7C3AED), Amber (#F59E0B)
  - Preserves all analytical, operational, RFM, and ML diagnostic charts
    alongside dedicated compact Power BI Overview widgets.
"""

from __future__ import annotations

from typing import Dict, Sequence

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from src.data_loader import STATE_COORDS

# ── Executive Power BI Palette ─────────────────────────────────────────────────
DEEP_NAVY = "#061539"
NAVY = "#0A2463"
ROYAL_BLUE = "#0066FF"
TEAL = "#008080"
GREEN = "#10B981"
PURPLE = "#7C3AED"
AMBER = "#F59E0B"
CORAL = "#EF4444"
SLATE = "#64748B"
INK = "#0F172A"

SEGMENT_COLORS: Dict[str, str] = {
    "Champions": ROYAL_BLUE,
    "Loyal Repeat Buyers": DEEP_NAVY,
    "Promising Recent Shoppers": AMBER,
    "At-Risk / Hibernating": TEAL,
}


def _fmt_short_brl(val: float) -> str:
    if val >= 1_000_000:
        return f"R$ {val / 1_000_000:.2f}M"
    if val >= 1_000:
        return f"R$ {val / 1_000:.1f}K"
    return f"R$ {val:,.0f}"


def _apply_clean_layout(
    fig: go.Figure,
    height: int = 440,
    unified_x: bool = False,
    show_legend: bool = True,
    top_margin: int = 48,
    right_margin: int = 32,
    bottom_margin: int = 44,
    left_margin: int = 44,
    x_is_category: bool = False,
    y_is_category: bool = False,
) -> go.Figure:
    fig.update_layout(
        title=None,
        template="plotly_white",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=height,
        margin=dict(l=left_margin, r=right_margin, t=top_margin, b=bottom_margin),
        showlegend=show_legend,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.03,
            xanchor="left",
            x=0.0,
            bgcolor="rgba(0,0,0,0)",
            font=dict(size=11, color="#334155"),
        ),
        font=dict(family="Inter, sans-serif", color="#1E293B", size=11),
        hovermode="x unified" if unified_x else "closest",
    )

    x_cfg = dict(
        automargin=True,
        showgrid=False,
        zeroline=False,
        linecolor="rgba(148,163,184,0.35)",
    )
    if not x_is_category:
        x_cfg["nticks"] = 7
    else:
        x_cfg["tickmode"] = "linear"
    fig.update_xaxes(**x_cfg)

    y_cfg = dict(
        automargin=True,
        showgrid=not y_is_category,
        gridcolor="rgba(148,163,184,0.18)",
        griddash="dot",
        zeroline=False,
    )
    if not y_is_category:
        y_cfg["nticks"] = 6
    else:
        y_cfg["tickmode"] = "linear"
    fig.update_yaxes(**y_cfg)
    return fig


# ══════════════════════════════════════════════════════════════════════════════
#  Power BI Overview Grid Charts (Rows 2, 3, 4)
# ══════════════════════════════════════════════════════════════════════════════
def chart_pbi_monthly_area(monthly_df: pd.DataFrame) -> go.Figure:
    """Row 2 Left: Smooth dual-line area chart (Current vs. Rolling Baseline)."""
    df = monthly_df.copy()
    df["prev_baseline"] = df["total_revenue"].shift(1).fillna(df["rolling_3m_revenue"])

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df["order_year_month"],
            y=df["total_revenue"],
            name="Total Revenue",
            mode="lines+markers",
            line=dict(color=ROYAL_BLUE, width=2.5, shape="spline"),
            marker=dict(size=5, color=DEEP_NAVY),
            fill="tozeroy",
            fillcolor="rgba(0, 102, 255, 0.10)",
            hovertemplate="Current: R$ %{y:,.0f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=df["order_year_month"],
            y=df["prev_baseline"],
            name="Prior Month / Baseline",
            mode="lines",
            line=dict(color="#60A5FA", width=1.8, dash="dot", shape="spline"),
            hovertemplate="Prior: R$ %{y:,.0f}<extra></extra>",
        )
    )

    fig = _apply_clean_layout(
        fig, height=275, unified_x=True, top_margin=36, bottom_margin=36, left_margin=40, right_margin=16
    )
    fig.update_xaxes(tickangle=-25, nticks=8)
    return fig


def chart_pbi_donut(
    labels: Sequence[str],
    values: Sequence[float],
    colors: Sequence[str] | None = None,
    height: int = 275,
) -> go.Figure:
    """Row 2 Middle & Row 3 Card 4: Donut chart with external labels and right legend."""
    palette = list(colors) if colors else [ROYAL_BLUE, DEEP_NAVY, AMBER, TEAL, PURPLE]
    total = sum(values) or 1.0
    text_labels = [f"{_fmt_short_brl(v)}<br>({v / total * 100:.1f}%)" for v in values]

    fig = go.Figure(
        go.Pie(
            labels=list(labels),
            values=list(values),
            hole=0.58,
            sort=False,
            text=text_labels,
            textinfo="text",
            textposition="outside",
            textfont=dict(size=10, color=INK),
            marker=dict(colors=palette[: len(labels)], line=dict(color="#FFFFFF", width=2)),
            hovertemplate="<b>%{label}</b><br>R$ %{value:,.0f} (%{percent})<extra></extra>",
        )
    )
    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=height,
        margin=dict(l=24, r=105, t=24, b=24),
        showlegend=True,
        legend=dict(
            orientation="v",
            yanchor="middle",
            y=0.5,
            xanchor="left",
            x=1.02,
            font=dict(size=10.5, color="#334155"),
            bgcolor="rgba(0,0,0,0)",
        ),
    )
    return fig


def chart_pbi_hbar(
    labels: Sequence[str],
    values: Sequence[float],
    height: int = 275,
    bar_color: str = ROYAL_BLUE,
) -> go.Figure:
    """Row 2 Right & Row 3 Card 1: Horizontal bar chart with end-of-bar formatted values."""
    rev_labels = list(labels)[::-1]
    rev_values = list(values)[::-1]
    max_val = max(rev_values) if rev_values else 100.0
    text_vals = [f" {_fmt_short_brl(v)}" for v in rev_values]

    fig = go.Figure(
        go.Bar(
            x=rev_values,
            y=rev_labels,
            orientation="h",
            marker=dict(color=bar_color, cornerradius=3),
            text=text_vals,
            textposition="outside",
            textfont=dict(size=10.5, color=INK),
            cliponaxis=False,
            hovertemplate="<b>%{y}</b><br>R$ %{x:,.0f}<extra></extra>",
        )
    )
    fig = _apply_clean_layout(
        fig,
        height=height,
        show_legend=False,
        top_margin=16,
        bottom_margin=32,
        left_margin=16,
        right_margin=64,
        y_is_category=True,
    )
    fig.update_xaxes(
        range=[0, max_val * 1.28],
        nticks=4,
        showgrid=True,
        gridcolor="rgba(148,163,184,0.16)",
        griddash="dot",
    )
    return fig


def chart_pbi_brazil_map(df: pd.DataFrame) -> go.Figure:
    """Row 3 Card 2: Offline-safe Brazil state geo map colored & sized by revenue."""
    state_agg = (
        df.groupby("customer_state", as_index=False)
        .agg(revenue=("item_subtotal", "sum"), orders=("order_id", "nunique"))
    )
    state_agg["lat"] = state_agg["customer_state"].map(lambda s: STATE_COORDS.get(s, (-14.2, -51.9))[0])
    state_agg["lon"] = state_agg["customer_state"].map(lambda s: STATE_COORDS.get(s, (-14.2, -51.9))[1])

    max_rev = float(state_agg["revenue"].max()) if not state_agg.empty else 1.0
    sizes = (10 + (state_agg["revenue"] / max_rev) * 24).tolist()

    fig = go.Figure(
        go.Scattergeo(
            lon=state_agg["lon"],
            lat=state_agg["lat"],
            text=state_agg["customer_state"],
            mode="markers+text",
            textposition="top center",
            textfont=dict(size=8.5, color=INK),
            customdata=np.stack([state_agg["revenue"], state_agg["orders"]], axis=-1),
            marker=dict(
                size=sizes,
                color=state_agg["revenue"],
                colorscale=[[0.0, "#BFDBFE"], [0.5, ROYAL_BLUE], [1.0, DEEP_NAVY]],
                line=dict(width=1, color="#FFFFFF"),
                colorbar=dict(
                    title="Rev",
                    thickness=8,
                    len=0.55,
                    orientation="h",
                    y=-0.08,
                    x=0.5,
                    xanchor="center",
                ),
            ),
            hovertemplate=(
                "<b>State: %{text}</b><br>"
                "Revenue: R$ %{customdata[0]:,.0f}<br>"
                "Orders: %{customdata[1]:,}<extra></extra>"
            ),
        )
    )
    fig.update_geos(
        scope="south america",
        resolution=50,
        showcoastlines=True,
        coastlinecolor="#CBD5E1",
        showcountries=True,
        countrycolor="#CBD5E1",
        showland=True,
        landcolor="#E2E8F0",
        showocean=True,
        oceancolor="rgba(0,0,0,0)",
        bgcolor="rgba(0,0,0,0)",
        lataxis_range=[-34.5, 6.0],
        lonaxis_range=[-74.5, -34.0],
    )
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        height=265,
        margin=dict(l=4, r=4, t=8, b=28),
    )
    return fig


def chart_pbi_orders_vs_delivery(orders_deliv_df: pd.DataFrame) -> go.Figure:
    """Row 4 Middle: Combo Royal Blue bars (Monthly Orders) + Green line (On-Time %)."""
    fig = make_subplots(specs=[[{"secondary_y": True}]])

    fig.add_trace(
        go.Bar(
            x=orders_deliv_df["order_year_month"],
            y=orders_deliv_df["total_orders"],
            name="Monthly Orders",
            marker=dict(color=ROYAL_BLUE, cornerradius=2),
            hovertemplate="Orders: %{y:,}<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=orders_deliv_df["order_year_month"],
            y=orders_deliv_df["on_time_pct"],
            name="On-Time Delivery %",
            mode="lines+markers",
            line=dict(color=GREEN, width=2.4),
            marker=dict(size=6, color=GREEN, line=dict(color="#FFFFFF", width=1)),
            hovertemplate="On-Time: %{y:.1f}%<extra></extra>",
        ),
        secondary_y=True,
    )

    fig = _apply_clean_layout(
        fig, height=270, unified_x=True, top_margin=36, bottom_margin=36, left_margin=36, right_margin=36
    )
    fig.update_yaxes(title_text="Orders", secondary_y=False, nticks=5, showgrid=True, gridcolor="rgba(148,163,184,0.18)", griddash="dot")
    fig.update_yaxes(title_text="On-Time %", secondary_y=True, nticks=5, range=[0, 105], showgrid=False)
    fig.update_xaxes(tickangle=-25, nticks=8, showgrid=False)
    return fig


# ══════════════════════════════════════════════════════════════════════════════
#  Dedicated Analytical, Operational, RFM & ML Diagnostic Charts
# ══════════════════════════════════════════════════════════════════════════════
def chart_monthly_combo(monthly_df: pd.DataFrame) -> go.Figure:
    fig = make_subplots(specs=[[{"secondary_y": True}]])

    fig.add_trace(
        go.Bar(
            x=monthly_df["order_year_month"],
            y=monthly_df["total_revenue"],
            name="Monthly Revenue (R$)",
            marker_color="rgba(0, 102, 255, 0.24)",
            marker_line_color=ROYAL_BLUE,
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
            line=dict(color=DEEP_NAVY, width=3),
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

    fig = _apply_clean_layout(fig, height=440, unified_x=True, top_margin=52)
    fig.update_yaxes(title_text="Revenue (R$)", secondary_y=False, nticks=7, showgrid=True, gridcolor="rgba(148,163,184,0.16)", griddash="dot")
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
        color_continuous_scale=["#BFDBFE", ROYAL_BLUE, DEEP_NAVY],
        labels={"total_revenue": "Revenue (R$)", "primary_category": "", "total_orders": "Orders"},
    )
    fig.update_traces(
        textposition="outside",
        cliponaxis=False,
        hovertemplate="<b>%{y}</b><br>Revenue: R$ %{x:,.0f}<br>Orders: %{marker.color:,}<extra></extra>",
    )
    fig.update_coloraxes(colorbar=dict(title="Orders", thickness=12, len=0.72, x=1.04, xanchor="left"))
    fig = _apply_clean_layout(fig, height=460, show_legend=False, top_margin=24, right_margin=105, y_is_category=True)
    fig.update_xaxes(range=[0, max_rev * 1.28], showgrid=True, gridcolor="rgba(148,163,184,0.16)", griddash="dot")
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
            "credit_card": ROYAL_BLUE,
            "boleto": TEAL,
            "voucher": AMBER,
            "debit_card": PURPLE,
        },
        hover_data={"orders": ":,"},
    )
    fig.update_traces(
        textinfo="label+percent parent",
        hovertemplate="<b>%{label}</b><br>Payment Volume: R$ %{value:,.0f}<extra></extra>",
    )
    return _apply_clean_layout(fig, height=460, show_legend=False, top_margin=20, right_margin=20)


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
    fig = _apply_clean_layout(fig, height=450, show_legend=False, top_margin=24, right_margin=32, y_is_category=True)
    fig.update_xaxes(title_text="Avg Delay vs. Estimate (Days)", showgrid=True, gridcolor="rgba(148,163,184,0.16)", griddash="dot")
    return fig


def chart_review_vs_timeliness(df: pd.DataFrame) -> go.Figure:
    delivered = df[df["is_delivered"] & df["delay_days"].notna()].copy()
    delivered["timeliness_bucket"] = np.where(
        delivered["delay_days"] <= 0,
        "On-Time / Early",
        np.where(delivered["delay_days"] <= 3, "1–3 Days Late", "4+ Days Late"),
    )
    delivered["star"] = delivered["review_score"].round().clip(1, 5).astype(int).astype(str) + " ★"

    counts = delivered.groupby(["timeliness_bucket", "star"], as_index=False).agg(orders=("order_id", "nunique"))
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
            "4 ★": ROYAL_BLUE,
            "5 ★": GREEN,
        },
        text=counts["pct"].apply(lambda v: f"{v:.0f}%" if v >= 7 else ""),
        labels={"timeliness_bucket": "", "pct": "Share (%)", "star": ""},
    )
    fig.update_traces(textposition="inside", hovertemplate="<b>%{x}</b><br>%{fullData.name}: %{y:.1f}%<extra></extra>")
    return _apply_clean_layout(fig, height=450, top_margin=52, x_is_category=True)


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
        color_discrete_sequence=[ROYAL_BLUE, DEEP_NAVY, TEAL, AMBER, PURPLE, GREEN, CORAL, SLATE],
        labels={"primary_category": "", "delivery_days": "Delivery Days"},
        points=False,
    )
    fig = _apply_clean_layout(fig, height=440, show_legend=False, top_margin=24, x_is_category=True)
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
        color_discrete_map={"Same-State": TEAL, "Inter-State": ROYAL_BLUE},
        opacity=0.6,
        labels={"distance_km": "Shipping Distance (km)", "total_freight": "Freight Cost (R$)", "color": ""},
    )
    return _apply_clean_layout(fig, height=440, top_margin=50)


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
    fig = _apply_clean_layout(fig, height=460, top_margin=64)
    fig.update_layout(margin=dict(l=20, r=20, t=64, b=20))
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
        labels={"recency": "Recency (Days Since Purchase)", "monetary": "Monetary Spend (R$)", "frequency": "Orders", "segment": ""},
    )
    fig.add_vline(x=med_r, line_dash="dash", line_color=SLATE, annotation_text="Median Recency", annotation_position="top right")
    fig.add_hline(y=med_m, line_dash="dash", line_color=SLATE, annotation_text="Median Spend", annotation_position="bottom right")
    return _apply_clean_layout(fig, height=460, top_margin=64)


def chart_cluster_validation(inertias: Dict[int, float], silhouettes: Dict[int, float], optimal_k: int) -> go.Figure:
    ks = sorted(inertias.keys())
    fig = make_subplots(specs=[[{"secondary_y": True}]])

    fig.add_trace(
        go.Scatter(x=ks, y=[inertias[k] for k in ks], name="Elbow Inertia", mode="lines+markers", line=dict(color=ROYAL_BLUE, width=2.6)),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(x=ks, y=[silhouettes[k] for k in ks], name="Silhouette Score", mode="lines+markers", line=dict(color=TEAL, width=2.6, dash="dot")),
        secondary_y=True,
    )
    fig.add_vline(x=optimal_k, line_dash="dash", line_color=CORAL, annotation_text=f"K={optimal_k}", annotation_position="top right")
    fig = _apply_clean_layout(fig, height=440, unified_x=True, top_margin=52)
    fig.update_xaxes(title_text="Number of Clusters (K)", dtick=1, showgrid=False)
    fig.update_yaxes(title_text="Inertia", secondary_y=False, nticks=6, showgrid=True, gridcolor="rgba(148,163,184,0.16)", griddash="dot")
    fig.update_yaxes(title_text="Silhouette Score", secondary_y=True, nticks=5, tickformat=".2f", showgrid=False)
    return fig


def chart_delivery_bullet_gauge(predicted_days: float, estimated_days: float) -> go.Figure:
    max_axis = max(45, int(max(predicted_days, estimated_days) * 1.35))
    fig = go.Figure(
        go.Indicator(
            mode="number+gauge+delta",
            value=predicted_days,
            delta={"reference": estimated_days, "increasing": {"color": CORAL}, "decreasing": {"color": GREEN}},
            title={"text": f"Predicted Days vs. SLA ({estimated_days:.0f}d)", "font": {"size": 14}},
            number={"suffix": " d", "font": {"size": 28, "color": INK}},
            gauge={
                "shape": "bullet",
                "axis": {"range": [0, max_axis], "nticks": 6},
                "threshold": {"line": {"color": DEEP_NAVY, "width": 3}, "thickness": 0.85, "value": estimated_days},
                "steps": [
                    {"range": [0, estimated_days], "color": "rgba(16, 185, 129, 0.22)"},
                    {"range": [estimated_days, max_axis], "color": "rgba(239, 68, 68, 0.18)"},
                ],
                "bar": {"color": ROYAL_BLUE},
            },
        )
    )
    fig = _apply_clean_layout(fig, height=220, show_legend=False, top_margin=55, bottom_margin=30)
    return fig


def chart_risk_dial_gauge(late_probability: float) -> go.Figure:
    pct = late_probability * 100.0
    dial_color = GREEN if pct < 30 else (AMBER if pct < 60 else CORAL)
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
                    {"range": [0, 30], "color": "rgba(16, 185, 129, 0.16)"},
                    {"range": [30, 60], "color": "rgba(245, 158, 11, 0.16)"},
                    {"range": [60, 100], "color": "rgba(239, 68, 68, 0.16)"},
                ],
            },
        )
    )
    return _apply_clean_layout(fig, height=275, show_legend=False, top_margin=55, bottom_margin=20)


def chart_prediction_drivers(drivers_df: pd.DataFrame) -> go.Figure:
    df_sorted = drivers_df.sort_values("impact_days", key=lambda s: s.abs(), ascending=True)
    colors = [CORAL if v > 0 else GREEN for v in df_sorted["impact_days"]]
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
    fig.add_vline(x=0, line_color=DEEP_NAVY, line_width=1.5)
    fig = _apply_clean_layout(fig, height=310, show_legend=False, top_margin=32, right_margin=65, y_is_category=True)
    fig.update_xaxes(title_text="Impact on Predicted Days (vs. SP→SP Baseline)", showgrid=True, gridcolor="rgba(148,163,184,0.16)", griddash="dot")
    return fig


def chart_confusion_matrix(cm: np.ndarray) -> go.Figure:
    fig = px.imshow(
        cm,
        text_auto=True,
        color_continuous_scale=["#EFF6FF", "#93C5FD", DEEP_NAVY],
        x=["Pred On-Time", "Pred Late"],
        y=["Actual On-Time", "Actual Late"],
    )
    fig.update_layout(coloraxis_showscale=False)
    fig = _apply_clean_layout(fig, height=440, show_legend=False, top_margin=32, x_is_category=True, y_is_category=True)
    fig.update_yaxes(showgrid=False)
    return fig


def chart_feature_importance(fi_df: pd.DataFrame, title: str, color: str = ROYAL_BLUE) -> go.Figure:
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
    fig = _apply_clean_layout(fig, height=440, show_legend=False, top_margin=32, y_is_category=True)
    fig.update_xaxes(showgrid=True, gridcolor="rgba(148,163,184,0.16)", griddash="dot")
    return fig
