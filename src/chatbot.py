"""
src/chatbot.py
Deterministic, rule-based conversational BI router.
Maps natural-language user questions (with optional state/year/category entity
extraction) to verified analytical functions—returning concise insights,
a structured Pandas DataFrame table, and an inline Plotly micro-chart.
Zero raw SQL generation.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from src.data_loader import CATEGORIES, PAYMENT_TYPES, STATES
from src.models import SEGMENT_STRATEGIES

NAVY = "#1E3A8A"
TEAL = "#0D9488"
AMBER = "#D97706"
CORAL = "#E11D48"


class BI_Assistant:
    """Deterministic keyword-intent + entity-aware BI assistant."""

    _INTENTS: Dict[str, List[str]] = {
        "monthly_sales": [
            "monthly", "month", "sales trend", "revenue over time",
            "monthly revenue", "growth", "trend",
        ],
        "top_products": [
            "top product", "best selling", "popular product",
            "top category", "best category", "categories", "category",
        ],
        "delivery_delay": [
            "delay", "late delivery", "delivery time", "on-time",
            "on time", "delivery performance", "shipping", "late",
        ],
        "customer_segments": [
            "customer segment", "cluster", "rfm", "customer group",
            "segmentation", "champions", "segments",
        ],
        "payment_analysis": [
            "payment", "installment", "credit", "boleto", "voucher", "payment method",
        ],
        "state_analysis": [
            "state", "region", "geography", "location", "brazil",
        ],
        "review_analysis": [
            "review", "rating", "score", "satisfaction", "feedback", "star",
        ],
        "kpis": [
            "kpi", "overview", "summary", "total revenue", "total orders", "average order", "aov",
        ],
        "help": [
            "help", "what can you", "commands", "options",
        ],
    }

    def __init__(self, master_df: pd.DataFrame, rfm_summary_df: Optional[pd.DataFrame] = None) -> None:
        self.df = master_df.copy()
        self.rfm_summary_df = rfm_summary_df.copy() if rfm_summary_df is not None else None

    def _extract_entities(self, query: str) -> Dict[str, Any]:
        q_lower = query.lower()
        ambiguous = {"AM", "TO", "GO", "MA", "PA", "PI", "SE", "PE", "AL", "AC", "AP"}
        detected_states: List[str] = []

        for st_code in STATES:
            if st_code in ambiguous:
                if re.search(rf"\b(?:in|for|from|state)\s+{st_code.lower()}\b", q_lower) or re.search(
                    rf"\b{st_code}\b", query
                ):
                    detected_states.append(st_code)
            elif re.search(rf"\b{st_code}\b", query.upper()):
                detected_states.append(st_code)

        years = sorted({int(y) for y in re.findall(r"\b(201[6-8])\b", query)})
        cats = [c for c in CATEGORIES if c in q_lower or c.replace("_", " ") in q_lower]
        payments = [p for p in PAYMENT_TYPES if p in q_lower or p.replace("_", " ") in q_lower]

        return {"states": detected_states, "years": years, "categories": cats, "payments": payments}

    def _apply_entities(self, entities: Dict[str, Any]) -> Tuple[pd.DataFrame, str]:
        sub = self.df
        tags: List[str] = []
        if entities["states"]:
            sub = sub[sub["customer_state"].isin(entities["states"])]
            tags.append(f"State: {', '.join(entities['states'])}")
        if entities["years"]:
            sub = sub[sub["order_year"].isin(entities["years"])]
            tags.append(f"Year: {', '.join(map(str, entities['years']))}")
        if entities["categories"]:
            sub = sub[sub["primary_category"].isin(entities["categories"])]
            tags.append(f"Category: {', '.join(entities['categories'])}")
        if entities["payments"]:
            sub = sub[sub["primary_payment_method"].isin(entities["payments"])]
            tags.append(f"Payment: {', '.join(entities['payments'])}")

        scope = f" ({'; '.join(tags)})" if tags else ""
        return sub, scope

    def _intent_match(self, query: str) -> str:
        q = query.lower()
        scores = {
            intent: sum(1 for kw in kws if kw in q)
            for intent, kws in self._INTENTS.items()
        }
        best = max(scores, key=lambda k: scores[k])
        return best if scores[best] > 0 else "unknown"

    @staticmethod
    def _style_micro_chart(fig: go.Figure, title: str) -> go.Figure:
        fig.update_layout(
            title=dict(text=title, font=dict(size=14, color="#0F172A"), x=0.0, xanchor="left"),
            template="plotly_white",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            height=340,
            margin=dict(l=50, r=30, t=55, b=55),
            legend=dict(orientation="h", yanchor="top", y=-0.12, xanchor="center", x=0.5),
        )
        fig.update_xaxes(automargin=True, showgrid=False)
        fig.update_yaxes(automargin=True, nticks=6, showgrid=True, gridcolor="rgba(100,116,139,0.16)", griddash="dot")
        return fig

    def _handle_monthly_sales(self, df: pd.DataFrame, scope: str) -> Tuple[str, Optional[pd.DataFrame], Optional[go.Figure]]:
        if df.empty:
            return f"No records matched{scope}.", None, None
        monthly = (
            df.groupby("order_year_month", as_index=False)
            .agg(Orders=("order_id", "nunique"), Revenue=("item_subtotal", "sum"))
            .sort_values("order_year_month")
        )
        monthly["AOV"] = (monthly["Revenue"] / monthly["Orders"]).round(2)
        top3 = monthly.sort_values("Revenue", ascending=False).head(3)

        lines = [f"📅 **Monthly Sales Summary{scope}** — Top 3 revenue months:"]
        for _, r in top3.iterrows():
            lines.append(f"- **{r['order_year_month']}**: R$ {r['Revenue']:,.2f} ({int(r['Orders']):,} orders)")

        fig = px.bar(monthly, x="order_year_month", y="Revenue", color_discrete_sequence=[NAVY])
        fig.update_xaxes(tickangle=-30, title="")
        return "\n".join(lines), monthly.tail(8), self._style_micro_chart(fig, f"Monthly Revenue{scope}")

    def _handle_top_products(self, df: pd.DataFrame, scope: str) -> Tuple[str, Optional[pd.DataFrame], Optional[go.Figure]]:
        if df.empty:
            return f"No records matched{scope}.", None, None
        top = (
            df.groupby("primary_category", as_index=False)
            .agg(
                Revenue=("item_subtotal", "sum"),
                Orders=("order_id", "nunique"),
                Avg_Review=("review_score", "mean"),
            )
            .sort_values("Revenue", ascending=False)
            .head(8)
        )
        top["Avg_Review"] = top["Avg_Review"].round(2)

        lines = [f"🏆 **Top Categories by Revenue{scope}:**"]
        for idx, (_, r) in enumerate(top.head(5).iterrows(), 1):
            lines.append(f"{idx}. **{r['primary_category']}** — R$ {r['Revenue']:,.2f} ({int(r['Orders']):,} orders)")

        fig = px.bar(
            top.sort_values("Revenue", ascending=True),
            x="Revenue", y="primary_category", orientation="h",
            color_discrete_sequence=[TEAL],
        )
        fig.update_yaxes(title="")
        return "\n".join(lines), top, self._style_micro_chart(fig, f"Top Categories{scope}")

    def _handle_delivery_delay(self, df: pd.DataFrame, scope: str) -> Tuple[str, Optional[pd.DataFrame], Optional[go.Figure]]:
        deliv = df[df["is_delivered"] & df["delivery_days"].notna() & (df["delivery_days"] > 0)]
        if deliv.empty:
            return f"No delivered orders available{scope}.", None, None

        avg_days = deliv["delivery_days"].mean()
        avg_delay = deliv["delay_days"].mean()
        on_time = (deliv["is_late"] == 0).mean() * 100.0

        by_state = (
            deliv.groupby("customer_state", as_index=False)
            .agg(
                Avg_Delay=("delay_days", "mean"),
                Avg_Days=("delivery_days", "mean"),
                Late_Pct=("is_late", lambda s: s.mean() * 100.0),
                Orders=("order_id", "nunique"),
            )
            .sort_values("Avg_Delay", ascending=False)
            .head(10)
            .round(2)
        )

        text = (
            f"🚚 **Delivery Performance{scope}:**\n"
            f"- Average delivery duration: **{avg_days:.1f} days**\n"
            f"- Average delay vs. estimate: **{avg_delay:+.1f} days**\n"
            f"- On-time delivery rate: **{on_time:.1f}%**"
        )
        sorted_st = by_state.sort_values("Avg_Delay", ascending=True)
        fig = px.bar(
            sorted_st,
            x="Avg_Delay", y="customer_state", orientation="h",
            color=sorted_st["Avg_Delay"] > 0,
            color_discrete_map={True: CORAL, False: TEAL},
        )
        fig.update_layout(showlegend=False)
        fig.update_yaxes(title="")
        return text, by_state, self._style_micro_chart(fig, f"State Delay Snapshot{scope}")

    def _handle_customer_segments(self, df: pd.DataFrame, scope: str) -> Tuple[str, Optional[pd.DataFrame], Optional[go.Figure]]:
        if self.rfm_summary_df is not None and not scope:
            summary = self.rfm_summary_df.copy()
        else:
            deliv = df[df["is_delivered"] & df["item_subtotal"].notna()]
            if deliv.empty:
                return f"No delivered orders for segmentation{scope}.", None, None
            cust_col = "customer_unique_id" if "customer_unique_id" in deliv.columns else "customer_id"
            max_dt = deliv["order_purchase_timestamp"].max()
            rfm = deliv.groupby(cust_col, as_index=False).agg(
                recency=("order_purchase_timestamp", lambda x: (max_dt - x.max()).days),
                frequency=("order_id", "nunique"),
                monetary=("item_subtotal", "sum"),
            )
            rfm["segment"] = pd.qcut(
                rfm["monetary"].rank(method="first"),
                4,
                labels=[
                    "At-Risk / Hibernating",
                    "Promising Recent Shoppers",
                    "Loyal Repeat Buyers",
                    "Champions",
                ],
                duplicates="drop",
            )
            summary = (
                rfm.groupby("segment", observed=False, as_index=False)
                .agg(
                    customers=(cust_col, "count"),
                    avg_recency=("recency", "mean"),
                    avg_frequency=("frequency", "mean"),
                    avg_monetary=("monetary", "mean"),
                    total_revenue=("monetary", "sum"),
                )
            )
            summary["retention_strategy"] = summary["segment"].map(SEGMENT_STRATEGIES)

        lines = [f"👥 **RFM Customer Segment Summary{scope}:**"]
        for _, r in summary.iterrows():
            lines.append(
                f"- **{r['segment']}**: {int(r['customers']):,} customers | Avg Spend: R$ {r['avg_monetary']:,.2f}"
            )

        fig = px.bar(
            summary,
            x="segment", y="total_revenue", color="segment",
            color_discrete_map={
                "Champions": TEAL,
                "Loyal Repeat Buyers": NAVY,
                "Promising Recent Shoppers": AMBER,
                "At-Risk / Hibernating": CORAL,
            },
        )
        fig.update_layout(showlegend=False)
        fig.update_xaxes(title="")
        return "\n".join(lines), summary.round(2), self._style_micro_chart(fig, "Revenue by RFM Segment")

    def _handle_payment_analysis(self, df: pd.DataFrame, scope: str) -> Tuple[str, Optional[pd.DataFrame], Optional[go.Figure]]:
        if df.empty:
            return f"No records matched{scope}.", None, None
        pay = (
            df.groupby("primary_payment_method", as_index=False)
            .agg(
                Orders=("order_id", "nunique"),
                Total_Payment=("total_payment", "sum"),
                Avg_Installments=("max_installments", "mean"),
            )
            .sort_values("Total_Payment", ascending=False)
            .round(2)
        )
        lines = [f"💳 **Payment Method Breakdown{scope}:**"]
        for _, r in pay.iterrows():
            lines.append(
                f"- **{r['primary_payment_method']}**: {int(r['Orders']):,} orders | R$ {r['Total_Payment']:,.2f} (avg {r['Avg_Installments']:.1f}x)"
            )
        fig = px.pie(
            pay, names="primary_payment_method", values="Total_Payment", hole=0.45,
            color_discrete_sequence=[NAVY, TEAL, AMBER, "#64748B"],
        )
        return "\n".join(lines), pay, self._style_micro_chart(fig, f"Payment Share{scope}")

    def _handle_state_analysis(self, df: pd.DataFrame, scope: str) -> Tuple[str, Optional[pd.DataFrame], Optional[go.Figure]]:
        if df.empty:
            return f"No records matched{scope}.", None, None
        top = (
            df.groupby("customer_state", as_index=False)
            .agg(Orders=("order_id", "nunique"), Revenue=("item_subtotal", "sum"))
            .sort_values("Orders", ascending=False)
            .head(10)
            .round(2)
        )
        lines = [f"🗺️ **Top States by Order Volume{scope}:**"]
        for idx, (_, r) in enumerate(top.head(5).iterrows(), 1):
            lines.append(f"{idx}. **{r['customer_state']}** — {int(r['Orders']):,} orders (R$ {r['Revenue']:,.2f})")
        fig = px.bar(top, x="customer_state", y="Orders", color_discrete_sequence=[NAVY])
        return "\n".join(lines), top, self._style_micro_chart(fig, "Top 10 States by Orders")

    def _handle_review_analysis(self, df: pd.DataFrame, scope: str) -> Tuple[str, Optional[pd.DataFrame], Optional[go.Figure]]:
        if df.empty:
            return f"No records matched{scope}.", None, None
        dist = (
            df["review_score"].round().clip(1, 5).astype(int)
            .value_counts()
            .sort_index()
            .rename_axis("Star_Score")
            .reset_index(name="Orders")
        )
        dist["Share_Pct"] = (dist["Orders"] / dist["Orders"].sum() * 100.0).round(1)
        fig = px.bar(dist, x="Star_Score", y="Orders", color_discrete_sequence=[TEAL])
        text = f"⭐ **Review Score Distribution{scope}** — Average: **{df['review_score'].mean():.2f} / 5.0**"
        return text, dist, self._style_micro_chart(fig, f"Review Distribution{scope}")

    def _handle_kpis(self, df: pd.DataFrame, scope: str) -> Tuple[str, Optional[pd.DataFrame], Optional[go.Figure]]:
        if df.empty:
            return f"No records matched{scope}.", None, None
        orders = df["order_id"].nunique()
        rev = df["item_subtotal"].sum()
        aov = rev / orders if orders else 0.0
        deliv = df[df["is_delivered"] & df["delivery_days"].notna() & (df["delivery_days"] > 0)]
        on_time = (deliv["is_late"] == 0).mean() * 100.0 if len(deliv) else 0.0
        avg_rev = df["review_score"].mean()

        summary_tbl = pd.DataFrame([
            {"Metric": "Total Orders", "Value": f"{orders:,}"},
            {"Metric": "Total Revenue", "Value": f"R$ {rev:,.2f}"},
            {"Metric": "Average Order Value", "Value": f"R$ {aov:,.2f}"},
            {"Metric": "On-Time Delivery Rate", "Value": f"{on_time:.1f}%"},
            {"Metric": "Avg Review Score", "Value": f"{avg_rev:.2f} / 5.0"},
        ])
        text = (
            f"📊 **Executive KPI Snapshot{scope}:**\n"
            f"- Total Orders: **{orders:,}**\n"
            f"- Total Revenue: **R$ {rev:,.2f}**\n"
            f"- Average Order Value: **R$ {aov:,.2f}**\n"
            f"- On-Time Delivery: **{on_time:.1f}%** | Avg Review: **{avg_rev:.2f} ⭐**"
        )
        return text, summary_tbl, None

    def _handle_help(self, df: pd.DataFrame, scope: str) -> Tuple[str, Optional[pd.DataFrame], Optional[go.Figure]]:
        return (
            "🤖 **I support deterministic BI queries (with optional state/year/category filters):**\n"
            "- **Monthly Sales:** _'Show monthly sales trends in SP for 2018'_\n"
            "- **Top Categories:** _'What are the top selling categories?'_\n"
            "- **Delivery Delays:** _'Summarize delivery delays across states'_\n"
            "- **Customer Segments:** _'Show RFM customer cluster breakdown'_\n"
            "- **Payment Methods:** _'Break down payment methods and installments'_\n"
            "- **KPIs / Reviews:** _'Give me an executive KPI summary for RJ'_"
        ), None, None

    def respond_rich(self, query: str) -> Dict[str, Any]:
        entities = self._extract_entities(query)
        sub_df, scope = self._apply_entities(entities)
        intent = self._intent_match(query)

        if intent == "unknown" and any(entities.values()):
            intent = "kpis"

        handlers = {
            "monthly_sales": self._handle_monthly_sales,
            "top_products": self._handle_top_products,
            "delivery_delay": self._handle_delivery_delay,
            "customer_segments": self._handle_customer_segments,
            "payment_analysis": self._handle_payment_analysis,
            "state_analysis": self._handle_state_analysis,
            "review_analysis": self._handle_review_analysis,
            "kpis": self._handle_kpis,
            "help": self._handle_help,
        }

        if intent in handlers:
            text, table_df, fig = handlers[intent](sub_df, scope)
        else:
            text, table_df, fig = (
                "I couldn't match a BI topic to that question. Type **'help'** or click one of the starter prompts above.",
                None,
                None,
            )

        return {"intent": intent, "text": text, "table": table_df, "figure": fig}

    def respond(self, query: str) -> Tuple[str, Optional[go.Figure]]:
        res = self.respond_rich(query)
        return res["text"], res["figure"]
