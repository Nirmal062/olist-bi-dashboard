"""
src/models.py
Supervised and unsupervised scikit-learn workflows:
  1. Delivery Duration Regression (benchmarked against DummyRegressor)
  2. Late Delivery Risk Classification (class-balanced, strictly zero leakage)
  3. RFM Customer Segmentation (log-scaled + StandardScaler + K-Means K=2..7 validation)
  4. Real-time What-If inference with local perturbation feature drivers
"""

from __future__ import annotations

from typing import Dict, List

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import GradientBoostingRegressor, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
    silhouette_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.data_loader import haversine_km

# Strictly pre-fulfillment features — zero post-purchase target leakage
NUMERIC_FEATURES: List[str] = [
    "total_freight",
    "item_subtotal",
    "total_weight_g",
    "total_volume_cm3",
    "distance_km",
    "is_same_state",
    "estimated_days",
    "purchase_month",
    "purchase_dayofweek",
    "total_items",
    "freight_to_price_ratio",
]

CATEGORICAL_FEATURES: List[str] = [
    "primary_category",
    "seller_state",
    "customer_state",
]

PRE_FULFILLMENT_FEATURES: List[str] = NUMERIC_FEATURES + CATEGORICAL_FEATURES

SEGMENT_LABELS = [
    "Champions",
    "Loyal Repeat Buyers",
    "Promising Recent Shoppers",
    "At-Risk / Hibernating",
]

SEGMENT_STRATEGIES: Dict[str, str] = {
    "Champions": "Reward with VIP early-access launches, referral perks, and zero-threshold free shipping.",
    "Loyal Repeat Buyers": "Cross-sell complementary categories and offer tiered loyalty cashback.",
    "Promising Recent Shoppers": "Nurture 2nd-order conversion with time-bound welcome-back bundles.",
    "At-Risk / Hibernating": "Deploy targeted win-back vouchers and monitor low-cost reactivation ROI.",
}


def _build_preprocessor() -> ColumnTransformer:
    num_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ])
    cat_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("ohe", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ])
    return ColumnTransformer(
        transformers=[
            ("num", num_pipe, NUMERIC_FEATURES),
            ("cat", cat_pipe, CATEGORICAL_FEATURES),
        ]
    )


def _prepare_delivered_orders(master_df: pd.DataFrame) -> pd.DataFrame:
    df = master_df[master_df["is_delivered"] & master_df["delivery_days"].notna()].copy()
    return df[(df["delivery_days"] > 0) & (df["delivery_days"] < 120)].copy()


def _group_feature_importances(pipeline: Pipeline) -> pd.DataFrame:
    estimator = pipeline.named_steps["model"]
    pre: ColumnTransformer = pipeline.named_steps["preprocessor"]
    raw_imp = getattr(estimator, "feature_importances_", None)
    if raw_imp is None:
        return pd.DataFrame({"feature": PRE_FULFILLMENT_FEATURES, "importance": 0.0})

    grouped: Dict[str, float] = {
        feat: float(raw_imp[i]) for i, feat in enumerate(NUMERIC_FEATURES)
    }

    ohe: OneHotEncoder = pre.named_transformers_["cat"].named_steps["ohe"]
    offset = len(NUMERIC_FEATURES)
    for col, cats in zip(CATEGORICAL_FEATURES, ohe.categories_):
        n_cats = len(cats)
        grouped[col] = float(raw_imp[offset: offset + n_cats].sum())
        offset += n_cats

    total = sum(grouped.values()) or 1.0
    rows = [{"feature": k, "importance": round(v / total, 4)} for k, v in grouped.items()]
    return pd.DataFrame(rows).sort_values("importance", ascending=False).reset_index(drop=True)


# ══════════════════════════════════════════════════════════════════════════════
#  1. Delivery Duration Regression (with DummyRegressor Benchmark)
# ══════════════════════════════════════════════════════════════════════════════
def train_regression_model(master_df: pd.DataFrame) -> dict:
    df = _prepare_delivered_orders(master_df)
    X = df[PRE_FULFILLMENT_FEATURES].copy()
    y = df["delivery_days"].values

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    # DummyRegressor baseline
    dummy = DummyRegressor(strategy="mean")
    dummy.fit(X_train, y_train)
    baseline_pred = dummy.predict(X_test)
    baseline_rmse = float(np.sqrt(mean_squared_error(y_test, baseline_pred)))
    baseline_mae = float(mean_absolute_error(y_test, baseline_pred))

    # GradientBoostingRegressor pipeline
    pipe = Pipeline([
        ("preprocessor", _build_preprocessor()),
        ("model", GradientBoostingRegressor(
            n_estimators=220,
            learning_rate=0.07,
            max_depth=4,
            subsample=0.85,
            random_state=42,
        )),
    ])
    pipe.fit(X_train, y_train)
    y_pred = pipe.predict(X_test)

    model_rmse = float(np.sqrt(mean_squared_error(y_test, y_pred)))
    model_mae = float(mean_absolute_error(y_test, y_pred))
    r2 = float(r2_score(y_test, y_pred))
    rmse_improvement_pct = (
        ((baseline_rmse - model_rmse) / baseline_rmse) * 100.0 if baseline_rmse > 0 else 0.0
    )

    return {
        "model": pipe,
        "feature_names": PRE_FULFILLMENT_FEATURES,
        "y_test": y_test,
        "y_pred": y_pred,
        "baseline_rmse": round(baseline_rmse, 3),
        "baseline_mae": round(baseline_mae, 3),
        "model_rmse": round(model_rmse, 3),
        "model_mae": round(model_mae, 3),
        "r2": round(r2, 4),
        "rmse_improvement_pct": round(rmse_improvement_pct, 1),
        "feature_importance_df": _group_feature_importances(pipe),
    }


# ══════════════════════════════════════════════════════════════════════════════
#  2. Late Delivery Risk Classification (Class-Balanced, Zero Leakage)
# ══════════════════════════════════════════════════════════════════════════════
def train_classification_model(master_df: pd.DataFrame) -> dict:
    df = _prepare_delivered_orders(master_df)
    df = df[df["is_late"].notna()].copy()
    df["is_late"] = df["is_late"].astype(int)

    X = df[PRE_FULFILLMENT_FEATURES].copy()
    y = df["is_late"].values

    strat = y if len(np.unique(y)) > 1 else None
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=strat
    )

    pipe = Pipeline([
        ("preprocessor", _build_preprocessor()),
        ("model", RandomForestClassifier(
            n_estimators=240,
            max_depth=10,
            min_samples_leaf=3,
            class_weight="balanced",
            random_state=42,
            n_jobs=-1,
        )),
    ])
    pipe.fit(X_train, y_train)
    y_pred = pipe.predict(X_test)
    y_proba = pipe.predict_proba(X_test)[:, 1] if len(np.unique(y_train)) > 1 else np.zeros(len(y_test))

    roc_auc = float(roc_auc_score(y_test, y_proba)) if len(np.unique(y_test)) > 1 else 0.5

    return {
        "model": pipe,
        "feature_names": PRE_FULFILLMENT_FEATURES,
        "y_test": y_test,
        "y_pred": y_pred,
        "y_proba": y_proba,
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        "roc_auc": round(roc_auc, 4),
        "confusion_matrix": confusion_matrix(y_test, y_pred, labels=[0, 1]),
        "feature_importance_df": _group_feature_importances(pipe),
    }


# ══════════════════════════════════════════════════════════════════════════════
#  3. Customer Segmentation (RFM Clustering, K=2..7 validation, K=4)
# ══════════════════════════════════════════════════════════════════════════════
def _assign_business_personas(rfm_df: pd.DataFrame) -> pd.Series:
    """
    Map the 4 K-Means clusters 1-to-1 to business segment personas using
    cluster centroid profiles:
      1. Highest combined (Frequency + Monetary - Recency) -> Champions
      2. Second highest Frequency/Monetary                 -> Loyal Repeat Buyers
      3. Of remaining 2: lower Recency (more recent)       -> Promising Recent Shoppers
      4. Remaining (highest Recency / lowest activity)     -> At-Risk / Hibernating
    """
    centroids = rfm_df.groupby("cluster").agg(
        recency=("recency", "mean"),
        frequency=("frequency", "mean"),
        monetary=("monetary", "mean"),
    )

    def _norm(s: pd.Series, invert: bool = False) -> pd.Series:
        span = s.max() - s.min()
        out = (s - s.min()) / span if span > 0 else pd.Series(0.5, index=s.index)
        return 1.0 - out if invert else out

    centroids["value_score"] = (
        _norm(centroids["frequency"]) * 0.45
        + _norm(centroids["monetary"]) * 0.40
        + _norm(centroids["recency"], invert=True) * 0.15
    )

    ordered = centroids.sort_values("value_score", ascending=False).index.tolist()
    mapping: Dict[int, str] = {}

    if len(ordered) >= 4:
        mapping[ordered[0]] = "Champions"
        mapping[ordered[1]] = "Loyal Repeat Buyers"
        rem = ordered[2:]
        rem_sorted_rec = sorted(rem, key=lambda cid: centroids.loc[cid, "recency"])
        mapping[rem_sorted_rec[0]] = "Promising Recent Shoppers"
        for cid in rem_sorted_rec[1:]:
            mapping[cid] = "At-Risk / Hibernating"
    else:
        for idx, cid in enumerate(ordered):
            mapping[cid] = SEGMENT_LABELS[idx]

    return rfm_df["cluster"].map(mapping)


def run_rfm_clustering(master_df: pd.DataFrame, target_k: int = 4) -> dict:
    delivered = master_df[
        master_df["is_delivered"] & master_df["item_subtotal"].notna()
    ].copy()
    cust_col = "customer_unique_id" if "customer_unique_id" in delivered.columns else "customer_id"
    max_date = delivered["order_purchase_timestamp"].max()

    rfm = (
        delivered.groupby(cust_col, as_index=False)
        .agg(
            recency=("order_purchase_timestamp", lambda x: max(0, int((max_date - x.max()).days))),
            frequency=("order_id", "nunique"),
            monetary=("item_subtotal", "sum"),
        )
        .rename(columns={cust_col: "customer_id"})
    )
    rfm = rfm[rfm["monetary"] > 0].copy()

    # Log-scaling + StandardScaler
    rfm_log = np.column_stack([
        np.log1p(rfm["recency"].values),
        np.log1p(rfm["frequency"].values),
        np.log1p(rfm["monetary"].values),
    ])
    scaler = StandardScaler()
    rfm_scaled = scaler.fit_transform(rfm_log)

    inertias: Dict[int, float] = {}
    silhouettes: Dict[int, float] = {}
    sample_n = min(len(rfm_scaled), 2500)

    for k in range(2, 8):
        if len(rfm_scaled) <= k:
            break
        km = KMeans(n_clusters=k, random_state=42, n_init=10)
        labels = km.fit_predict(rfm_scaled)
        inertias[k] = round(float(km.inertia_), 2)
        silhouettes[k] = round(
            float(silhouette_score(rfm_scaled, labels, sample_size=sample_n, random_state=42)),
            4,
        )

    optimal_k = min(target_k, max(2, len(rfm_scaled)))
    final_km = KMeans(n_clusters=optimal_k, random_state=42, n_init=10)
    rfm["cluster"] = final_km.fit_predict(rfm_scaled)
    rfm["segment"] = _assign_business_personas(rfm)

    # Normalized [0, 1] profile per segment for radar/grouped bar comparison
    summary = (
        rfm.groupby("segment", as_index=False)
        .agg(
            customers=("customer_id", "count"),
            avg_recency=("recency", "mean"),
            avg_frequency=("frequency", "mean"),
            avg_monetary=("monetary", "mean"),
            total_revenue=("monetary", "sum"),
        )
        .sort_values("avg_monetary", ascending=False)
        .reset_index(drop=True)
    )
    total_rev = summary["total_revenue"].sum() or 1.0
    summary["revenue_share_pct"] = (summary["total_revenue"] / total_rev * 100.0).round(1)
    summary["retention_strategy"] = summary["segment"].map(SEGMENT_STRATEGIES)

    return {
        "rfm_df": rfm,
        "summary_df": summary,
        "inertia_values": inertias,
        "silhouette_scores": silhouettes,
        "optimal_k": optimal_k,
        "scaler": scaler,
        "kmeans_model": final_km,
    }


# ══════════════════════════════════════════════════════════════════════════════
#  4. Interactive What-If Prediction + Local Drivers
# ══════════════════════════════════════════════════════════════════════════════
_DRIVER_LABELS = {
    "distance_km": "Shipping Distance (km)",
    "estimated_days": "Promised Delivery Window",
    "total_freight": "Freight Cost (R$)",
    "total_weight_g": "Package Weight (g)",
    "total_volume_cm3": "Package Volume (cm³)",
    "primary_category": "Product Category",
    "customer_state": "Destination State",
    "seller_state": "Origin State",
    "item_subtotal": "Item Price (R$)",
}


def predict_order_risk(
    reg_result: dict,
    clf_result: dict,
    params: dict,
) -> dict:
    """
    Compute real-time Haversine distance, volume, and freight ratio, then run
    both trained pipelines and compute local perturbation drivers.
    """
    seller_state = str(params.get("seller_state", "SP")).upper()
    customer_state = str(params.get("customer_state", "RJ")).upper()
    distance_km = haversine_km(seller_state, customer_state)
    is_same_state = int(seller_state == customer_state)

    length_cm = float(params.get("length_cm", 25.0))
    height_cm = float(params.get("height_cm", 15.0))
    width_cm = float(params.get("width_cm", 20.0))
    total_volume = length_cm * height_cm * width_cm
    item_subtotal = float(params.get("item_subtotal", 150.0))
    total_freight = float(params.get("total_freight", 25.0))

    row = {
        "total_freight": total_freight,
        "item_subtotal": item_subtotal,
        "total_weight_g": float(params.get("total_weight_g", 1000.0)),
        "total_volume_cm3": total_volume,
        "distance_km": distance_km,
        "is_same_state": is_same_state,
        "estimated_days": float(params.get("estimated_days", 15.0)),
        "purchase_month": int(params.get("purchase_month", 6)),
        "purchase_dayofweek": int(params.get("purchase_dayofweek", 2)),
        "total_items": int(params.get("total_items", 1)),
        "freight_to_price_ratio": round(total_freight / item_subtotal, 4) if item_subtotal > 0 else 0.0,
        "primary_category": str(params.get("primary_category", "cama_mesa_banho")),
        "seller_state": seller_state,
        "customer_state": customer_state,
    }

    baseline = {
        **row,
        "seller_state": "SP",
        "customer_state": "SP",
        "is_same_state": 1,
        "distance_km": haversine_km("SP", "SP"),
        "total_weight_g": 800.0,
        "total_volume_cm3": 6000.0,
        "total_freight": 18.0,
        "estimated_days": 15.0,
        "primary_category": "beleza_saude",
    }

    row_df = pd.DataFrame([row])[PRE_FULFILLMENT_FEATURES]
    base_df = pd.DataFrame([baseline])[PRE_FULFILLMENT_FEATURES]

    reg_pipe: Pipeline = reg_result["model"]
    clf_pipe: Pipeline = clf_result["model"]

    predicted_days = float(max(1.0, reg_pipe.predict(row_df)[0]))
    proba = clf_pipe.predict_proba(row_df)[0]
    late_prob = float(np.clip(proba[1] if len(proba) > 1 else 0.0, 0.0, 1.0))

    # Local feature driver perturbation vs SP->SP standard package baseline
    drivers = []
    for feat in [
        "distance_km", "estimated_days", "total_weight_g",
        "total_freight", "primary_category", "customer_state",
    ]:
        perturbed = row_df.copy()
        perturbed[feat] = base_df[feat].iloc[0]
        impact = float(predicted_days - max(1.0, reg_pipe.predict(perturbed)[0]))
        if abs(impact) >= 0.05:
            drivers.append({
                "feature": _DRIVER_LABELS.get(feat, feat),
                "impact_days": round(impact, 2),
            })
    drivers.sort(key=lambda d: abs(d["impact_days"]), reverse=True)

    return {
        "predicted_days": round(predicted_days, 2),
        "late_probability": round(late_prob, 4),
        "distance_km": distance_km,
        "is_same_state": bool(is_same_state),
        "total_volume_cm3": round(total_volume, 1),
        "drivers_df": pd.DataFrame(drivers[:6]),
    }
