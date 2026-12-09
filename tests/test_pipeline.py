"""
tests/test_pipeline.py
Automated verification for Olist join grain integrity, leak-free ML pipelines,
RFM cluster validation, Plotly chart factory, and deterministic BI Assistant.
"""

from __future__ import annotations

import pytest

from src.charts import (
    chart_category_pareto,
    chart_cluster_validation,
    chart_monthly_combo,
    chart_payment_sunburst,
    chart_review_vs_timeliness,
    chart_rfm_2d_bubble,
    chart_rfm_3d,
    chart_state_delay_diverging,
)
from src.chatbot import BI_Assistant
from src.data_loader import (
    build_master_dataset,
    generate_synthetic_data,
    get_category_performance,
    get_delivery_by_state,
    get_monthly_sales,
)
from src.models import (
    PRE_FULFILLMENT_FEATURES,
    predict_order_risk,
    run_rfm_clustering,
    train_classification_model,
    train_regression_model,
)


@pytest.fixture(scope="module")
def raw_and_master():
    raw = generate_synthetic_data(n_orders=6500)
    master = build_master_dataset(raw)
    return raw, master


def test_strict_grain_preservation(raw_and_master):
    raw, master = raw_and_master
    assert len(master) == len(raw["orders"]) == 6500
    assert master["order_id"].is_unique
    assert pytest.approx(master["item_subtotal"].sum(), rel=1e-6) == raw["order_items"]["price"].sum()
    assert pytest.approx(master["total_freight"].sum(), rel=1e-6) == raw["order_items"]["freight_value"].sum()
    assert pytest.approx(master["total_payment"].sum(), rel=1e-6) == raw["order_payments"]["payment_value"].sum()


def test_no_target_leakage():
    forbidden = {
        "delivery_days", "delay_days", "is_late",
        "order_delivered_customer_date", "review_score",
    }
    assert forbidden.isdisjoint(set(PRE_FULFILLMENT_FEATURES))


def test_ml_and_rfm_workflows(raw_and_master):
    _, master = raw_and_master
    reg = train_regression_model(master)
    clf = train_classification_model(master)
    rfm = run_rfm_clustering(master, target_k=4)

    assert reg["model_rmse"] < reg["baseline_rmse"]
    assert reg["rmse_improvement_pct"] > 0
    assert 0.0 <= clf["roc_auc"] <= 1.0
    assert rfm["optimal_k"] == 4
    assert set(rfm["summary_df"]["segment"]) == {
        "Champions",
        "Loyal Repeat Buyers",
        "Promising Recent Shoppers",
        "At-Risk / Hibernating",
    }

    pred = predict_order_risk(
        reg, clf,
        {
            "seller_state": "SP",
            "customer_state": "AM",
            "primary_category": "moveis_decoracao",
            "total_weight_g": 4500,
            "length_cm": 50,
            "height_cm": 30,
            "width_cm": 40,
            "total_freight": 65.0,
            "item_subtotal": 450.0,
            "estimated_days": 15,
        },
    )
    assert pred["predicted_days"] >= 1.0
    assert 0.0 <= pred["late_probability"] <= 1.0
    assert pred["distance_km"] > 2000


def test_charts_and_chatbot(raw_and_master):
    _, master = raw_and_master
    rfm = run_rfm_clustering(master, target_k=4)

    assert chart_monthly_combo(get_monthly_sales(master)) is not None
    assert chart_category_pareto(get_category_performance(master)) is not None
    assert chart_payment_sunburst(master) is not None
    assert chart_state_delay_diverging(get_delivery_by_state(master)) is not None
    assert chart_review_vs_timeliness(master) is not None
    assert chart_rfm_3d(rfm["rfm_df"]) is not None
    assert chart_rfm_2d_bubble(rfm["rfm_df"]) is not None
    assert chart_cluster_validation(rfm["inertia_values"], rfm["silhouette_scores"], 4) is not None

    bot = BI_Assistant(master, rfm_summary_df=rfm["summary_df"])
    res = bot.respond_rich("Show monthly sales in SP for 2018")
    assert res["intent"] == "monthly_sales"
    assert res["table"] is not None
    assert res["figure"] is not None
