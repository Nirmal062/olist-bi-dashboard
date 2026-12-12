"""
src/data_loader.py
Handles Olist CSV ingestion from ./data/, schema-accurate synthetic fallback
generation (>=6,000 multi-item, multi-payment orders across 24 months and 20+
Brazilian states), strict 1-row-per-order aggregation to eliminate join fan-out,
timestamp parsing, and domain feature engineering.
"""

from __future__ import annotations

import datetime
import math
import os
import random
from pathlib import Path
from typing import Dict, Optional, Tuple

import numpy as np
import pandas as pd

# ── Reproducibility ────────────────────────────────────────────────────────────
random.seed(42)
np.random.seed(42)

# ── Brazilian State Centroids (lat, lon) & Macro-Regions ───────────────────────
STATE_COORDS: Dict[str, Tuple[float, float]] = {
    "AC": (-9.02, -70.81), "AL": (-9.57, -36.78), "AM": (-3.42, -65.86),
    "AP": (1.41, -51.77),  "BA": (-12.97, -38.51), "CE": (-5.50, -39.32),
    "DF": (-15.79, -47.88), "ES": (-19.18, -40.31), "GO": (-15.83, -49.84),
    "MA": (-4.96, -45.27), "MG": (-18.51, -44.55), "MS": (-20.77, -54.79),
    "MT": (-12.68, -56.92), "PA": (-3.41, -52.22), "PB": (-7.24, -36.78),
    "PE": (-8.81, -36.95), "PI": (-7.72, -42.73), "PR": (-24.89, -51.55),
    "RJ": (-22.91, -43.17), "RN": (-5.40, -36.95), "RO": (-10.83, -63.34),
    "RR": (2.74, -62.08),  "RS": (-30.03, -51.23), "SC": (-27.24, -50.22),
    "SE": (-10.57, -37.39), "SP": (-23.55, -46.63), "TO": (-10.18, -48.33),
}

STATES = list(STATE_COORDS.keys())

CATEGORIES = [
    "cama_mesa_banho", "beleza_saude", "esporte_lazer",
    "informatica_acessorios", "moveis_decoracao", "utilidades_domesticas",
    "relogios_presentes", "ferramentas_jardim", "automotivo", "brinquedos",
    "cool_stuff", "eletronicos", "livros_tecnicos", "fashion_calcados",
    "perfumaria", "telefonia", "papelaria",
]

_CATEGORY_HANDLING_DAYS = {
    "moveis_decoracao": 3.5, "ferramentas_jardim": 2.5, "automotivo": 2.0,
    "cama_mesa_banho": 1.5, "utilidades_domesticas": 1.5, "eletronicos": 1.0,
    "informatica_acessorios": 1.0, "esporte_lazer": 1.0, "cool_stuff": 1.0,
    "brinquedos": 0.5, "relogios_presentes": 0.5, "fashion_calcados": 0.5,
    "telefonia": 0.3, "papelaria": 0.2, "beleza_saude": 0.0,
    "perfumaria": 0.0, "livros_tecnicos": -0.5,
}

PAYMENT_TYPES = ["credit_card", "boleto", "voucher", "debit_card"]
ORDER_STATUSES = ["delivered", "shipped", "canceled", "invoiced"]

# 24-month window: Oct 2016 – Sep 2018 (matches official Olist timeframe)
START_DATE = datetime.datetime(2016, 10, 1)
END_DATE = datetime.datetime(2018, 9, 30)
DATE_RANGE_DAYS = (END_DATE - START_DATE).days

DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def haversine_km(state_a: Optional[str], state_b: Optional[str]) -> float:
    """Compute approximate Haversine distance (km) between two Brazilian state centroids."""
    if not state_a or not state_b:
        return 650.0
    sa = str(state_a).strip().upper()
    sb = str(state_b).strip().upper()
    if sa == sb:
        return 55.0
    c1 = STATE_COORDS.get(sa)
    c2 = STATE_COORDS.get(sb)
    if not c1 or not c2:
        return 650.0

    lat1, lon1 = map(math.radians, c1)
    lat2, lon2 = map(math.radians, c2)
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return round(6371.0 * 2.0 * math.asin(math.sqrt(a)), 1)


def _assign_installment_tier(installments: float) -> str:
    if pd.isna(installments) or installments <= 1:
        return "1x (Single)"
    if installments <= 4:
        return "2-4x"
    if installments <= 8:
        return "5-8x"
    return "9-12x+"


def _rand_date() -> datetime.datetime:
    # Realistic growth curve across 24 months
    u = random.random() ** 0.72
    offset = int(u * DATE_RANGE_DAYS)
    return START_DATE + datetime.timedelta(
        days=offset,
        hours=random.randint(0, 23),
        minutes=random.randint(0, 59),
    )


def generate_synthetic_data(n_orders: int = 6500) -> Dict[str, pd.DataFrame]:
    """
    Generate realistic synthetic Olist-schema DataFrames:
      - >=6,500 orders across 24 months and 27 Brazilian states (20+ actively sampled)
      - Multi-item orders (~8,600 item rows)
      - Multi-payment orders (~7,350 payment rows)
      - Realistic distance/weight/category delivery physics and RFM repeat buyers
    """
    random.seed(42)
    np.random.seed(42)

    n_customers = 3400
    n_products = 1800
    n_sellers = 700
    n_items = int(n_orders * 1.32)

    state_weight_map = {
        "SP": 32, "RJ": 13, "MG": 11, "RS": 6, "PR": 6, "SC": 5, "BA": 4,
        "GO": 3,  "DF": 3,  "PE": 3,  "CE": 2, "ES": 2, "PA": 2, "MT": 1,
        "MS": 1,  "MA": 1,  "RN": 1,  "PB": 1, "AL": 1, "SE": 1, "PI": 1,
        "AM": 1,  "TO": 1,  "RO": 1,  "AC": 1, "AP": 1, "RR": 1,
    }
    state_weights = [state_weight_map[s] for s in STATES]

    seller_weight_map = {
        **state_weight_map,
        "SP": 52, "PR": 10, "MG": 9, "RJ": 6, "SC": 6, "RS": 5,
    }
    seller_weights = [seller_weight_map[s] for s in STATES]

    # ── Customers (with customer_unique_id matching real Olist schema) ─────────
    customer_ids = [f"C{i:05d}" for i in range(n_customers)]
    customers = pd.DataFrame({
        "customer_id": customer_ids,
        "customer_unique_id": [f"CU{i:05d}" for i in range(n_customers)],
        "customer_state": random.choices(STATES, weights=state_weights, k=n_customers),
    })

    # ── Sellers ────────────────────────────────────────────────────────────────
    seller_ids = [f"S{i:04d}" for i in range(n_sellers)]
    sellers = pd.DataFrame({
        "seller_id": seller_ids,
        "seller_state": random.choices(STATES, weights=seller_weights, k=n_sellers),
    })

    # ── Products ───────────────────────────────────────────────────────────────
    product_ids = [f"P{i:05d}" for i in range(n_products)]
    products = pd.DataFrame({
        "product_id": product_ids,
        "product_category_name": random.choices(CATEGORIES, k=n_products),
        "product_weight_g": np.random.randint(150, 18000, n_products),
        "product_length_cm": np.random.randint(12, 80, n_products),
        "product_height_cm": np.random.randint(5, 55, n_products),
        "product_width_cm": np.random.randint(10, 60, n_products),
    })

    # ── Orders ─────────────────────────────────────────────────────────────────
    order_ids = [f"O{i:06d}" for i in range(n_orders)]
    statuses = random.choices(ORDER_STATUSES, weights=[87, 5, 5, 3], k=n_orders)
    purchase_dates = [_rand_date() for _ in range(n_orders)]

    # Realistic repeat-buyer distribution (1..12 orders, avoiding extreme 80-order outliers)
    cust_probs = np.clip(np.random.pareto(3.2, n_customers) + 0.55, 0.55, 6.0)
    cust_probs /= cust_probs.sum()
    assigned_customers = np.random.choice(customer_ids, size=n_orders, p=cust_probs)

    orders = pd.DataFrame({
        "order_id": order_ids,
        "customer_id": assigned_customers,
        "order_status": statuses,
        "order_purchase_timestamp": purchase_dates,
    })

    # ── Order Items (multi-item fan-out table) ─────────────────────────────────
    extra_orders = random.choices(order_ids, k=n_items - n_orders)
    item_order_ids = order_ids + extra_orders
    item_product_ids = random.choices(product_ids, k=n_items)
    item_seller_ids = random.choices(seller_ids, k=n_items)

    prod_lookup = products.set_index("product_id").to_dict("index")
    cust_state_lookup = dict(zip(customers["customer_id"], customers["customer_state"]))
    seller_state_lookup = dict(zip(sellers["seller_id"], sellers["seller_state"]))
    order_cust_lookup = dict(zip(orders["order_id"], orders["customer_id"]))

    prices, freights = [], []
    for oid, pid, sid in zip(item_order_ids, item_product_ids, item_seller_ids):
        p = prod_lookup[pid]
        c_state = cust_state_lookup[order_cust_lookup[oid]]
        s_state = seller_state_lookup[sid]
        dist = haversine_km(s_state, c_state)
        wt_kg = p["product_weight_g"] / 1000.0

        price = np.random.exponential(scale=115) + 18.0 + wt_kg * 5.5
        prices.append(round(float(np.clip(price, 12.0, 2400.0)), 2))

        freight = 8.5 + (dist / 155.0) + (wt_kg * 1.45) + np.random.normal(0, 2.2)
        freights.append(round(float(np.clip(freight, 5.0, 195.0)), 2))

    order_items = pd.DataFrame({
        "order_id": item_order_ids,
        "order_item_id": range(1, n_items + 1),
        "product_id": item_product_ids,
        "seller_id": item_seller_ids,
        "price": prices,
        "freight_value": freights,
    })

    # ── Correlated Delivery Timestamps ─────────────────────────────────────────
    items_enriched = order_items.merge(products, on="product_id", how="left")
    order_summary = items_enriched.groupby("order_id").agg(
        seller_id=("seller_id", "first"),
        weight=("product_weight_g", "sum"),
        freight=("freight_value", "sum"),
        cat=("product_category_name", "first"),
        item_count=("product_id", "count"),
        subtotal=("price", "sum"),
    ).to_dict("index")

    delivered_dates, estimated_dates = [], []
    order_delay_map: Dict[str, Optional[float]] = {}

    for i, oid in enumerate(order_ids):
        info = order_summary[oid]
        c_state = cust_state_lookup[assigned_customers[i]]
        s_state = seller_state_lookup[info["seller_id"]]
        dist = haversine_km(s_state, c_state)
        cat_pen = _CATEGORY_HANDLING_DAYS.get(info["cat"], 1.0)
        wt_kg = info["weight"] / 1000.0

        est_days = int(np.clip(round(6.5 + dist / 165.0 + cat_pen * 0.4 + np.random.normal(1.2, 2.2)), 5, 42))
        estimated_dates.append(purchase_dates[i] + datetime.timedelta(days=est_days))

        if statuses[i] == "delivered":
            remote_pen = 3.8 if c_state in {"AM", "PA", "RR", "AP", "AC", "MA", "PI", "AL", "RN"} else 0.0
            mean_actual = (
                4.5
                + (dist / 138.0)
                + (wt_kg * 0.20)
                + cat_pen
                + (0.7 * max(0, info["item_count"] - 1))
                + remote_pen
            )
            actual_days = int(np.clip(round(mean_actual + np.random.normal(0, 3.0)), 2, 75))
            delivered_dates.append(purchase_dates[i] + datetime.timedelta(days=actual_days))
            order_delay_map[oid] = actual_days - est_days
        else:
            delivered_dates.append(pd.NaT)
            order_delay_map[oid] = None

    orders["order_delivered_customer_date"] = delivered_dates
    orders["order_estimated_delivery_date"] = estimated_dates

    # ── Order Payments (multi-payment fan-out table) ───────────────────────────
    pay_rows = []
    for oid in order_ids:
        info = order_summary[oid]
        order_total = info["subtotal"] + info["freight"]
        ptype = random.choices(PAYMENT_TYPES, weights=[66, 21, 8, 5], k=1)[0]
        installments = int(np.clip(round(order_total / 75.0), 1, 12)) if ptype == "credit_card" else 1

        if random.random() < 0.14:
            split = round(order_total * random.uniform(0.2, 0.45), 2)
            pay_rows.append((oid, 1, "voucher", 1, split))
            pay_rows.append((oid, 2, ptype, installments, round(max(1.0, order_total - split), 2)))
        else:
            pay_rows.append((oid, 1, ptype, installments, round(order_total, 2)))

    order_payments = pd.DataFrame(
        pay_rows,
        columns=["order_id", "payment_sequential", "payment_type", "payment_installments", "payment_value"],
    )

    # ── Order Reviews (correlated with delivery timeliness) ────────────────────
    review_scores = []
    for oid, status in zip(order_ids, statuses):
        delay = order_delay_map.get(oid)
        if status == "canceled":
            probs = [0.55, 0.20, 0.15, 0.05, 0.05]
        elif delay is not None and delay > 3:
            probs = [0.40, 0.24, 0.18, 0.11, 0.07]
        elif delay is not None and delay > 0:
            probs = [0.18, 0.19, 0.23, 0.22, 0.18]
        else:
            probs = [0.03, 0.05, 0.10, 0.27, 0.55]
        review_scores.append(int(np.random.choice([1, 2, 3, 4, 5], p=probs)))

    order_reviews = pd.DataFrame({
        "order_id": order_ids,
        "review_score": review_scores,
    })

    return {
        "orders": orders,
        "order_items": order_items,
        "customers": customers,
        "products": products,
        "order_payments": order_payments,
        "order_reviews": order_reviews,
        "sellers": sellers,
    }


def load_olist_data(data_dir: Optional[str | Path] = None) -> Tuple[Dict[str, pd.DataFrame], str]:
    """
    Auto-detect and load official Olist CSV files from `./data/` (or *data_dir*).
    Falls back seamlessly to synthetic data if any file is absent.
    """
    target_dir = Path(data_dir) if data_dir else DEFAULT_DATA_DIR

    required_files = {
        "orders": "olist_orders_dataset.csv",
        "order_items": "olist_order_items_dataset.csv",
        "customers": "olist_customers_dataset.csv",
        "products": "olist_products_dataset.csv",
        "order_payments": "olist_order_payments_dataset.csv",
        "order_reviews": "olist_order_reviews_dataset.csv",
        "sellers": "olist_sellers_dataset.csv",
    }

    if target_dir.is_dir():
        paths = {k: target_dir / fname for k, fname in required_files.items()}
        if all(p.is_file() for p in paths.values()):
            raw = {k: pd.read_csv(p) for k, p in paths.items()}
            return raw, f"Official Olist CSVs ({target_dir})"

    return generate_synthetic_data(), "Synthetic Olist Schema (6,500 orders)"


def _mode_or_first(series: pd.Series) -> str:
    clean = series.dropna()
    if clean.empty:
        return "unknown"
    mode_vals = clean.mode()
    return str(mode_vals.iloc[0] if not mode_vals.empty else clean.iloc[0])


def build_master_dataset(raw_data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
    """
    Aggregate child tables (`order_items`, `order_payments`, `order_reviews`)
    strictly to 1-row-per-order grain BEFORE left-joining onto `orders`.
    Asserts row-count equality before and after joins to guarantee zero fan-out.
    """
    orders = raw_data["orders"].copy()
    order_items = raw_data["order_items"].copy()
    customers = raw_data["customers"].copy()
    products = raw_data["products"].copy()
    order_payments = raw_data["order_payments"].copy()
    order_reviews = raw_data["order_reviews"].copy()
    sellers = raw_data["sellers"].copy()

    # Deduplicate orders defensively on order_id
    orders = orders.drop_duplicates(subset=["order_id"]).reset_index(drop=True)
    n_orders_before = len(orders)

    # Enrich order_items with product attributes and seller_state before order-level agg
    prod_cols = [
        "product_id", "product_category_name", "product_weight_g",
        "product_length_cm", "product_height_cm", "product_width_cm",
    ]
    avail_prod = [c for c in prod_cols if c in products.columns]
    items_enriched = order_items.merge(
        products[avail_prod].drop_duplicates("product_id"),
        on="product_id",
        how="left",
        suffixes=("", "_prod"),
    )

    sellers_dim = sellers[["seller_id", "seller_state"]].drop_duplicates("seller_id")
    items_enriched = items_enriched.merge(sellers_dim, on="seller_id", how="left")

    for col, default in [
        ("product_category_name", "unknown"),
        ("product_weight_g", 500.0),
        ("product_length_cm", 20.0),
        ("product_height_cm", 15.0),
        ("product_width_cm", 15.0),
        ("seller_state", "SP"),
    ]:
        if col not in items_enriched.columns:
            items_enriched[col] = default
        else:
            items_enriched[col] = items_enriched[col].fillna(default)

    items_enriched["item_volume_cm3"] = (
        items_enriched["product_length_cm"].astype(float)
        * items_enriched["product_height_cm"].astype(float)
        * items_enriched["product_width_cm"].astype(float)
    )

    # ── 1. Strict 1-row-per-order aggregation of order_items ───────────────────
    items_agg = items_enriched.groupby("order_id", as_index=False).agg(
        total_items=("product_id", "count"),
        item_subtotal=("price", "sum"),
        total_freight=("freight_value", "sum"),
        total_weight_g=("product_weight_g", "sum"),
        total_volume_cm3=("item_volume_cm3", "sum"),
        primary_category=("product_category_name", _mode_or_first),
        seller_state=("seller_state", _mode_or_first),
        primary_seller_id=("seller_id", _mode_or_first),
    )

    # ── 2. Strict 1-row-per-order aggregation of order_payments ────────────────
    payments_agg = order_payments.groupby("order_id", as_index=False).agg(
        total_payment=("payment_value", "sum"),
        payment_count=("payment_value", "count"),
        max_installments=("payment_installments", "max"),
        primary_payment_method=("payment_type", _mode_or_first),
    )

    # ── 3. Strict 1-row-per-order aggregation of order_reviews ─────────────────
    reviews_agg = order_reviews.groupby("order_id", as_index=False).agg(
        review_score=("review_score", "mean"),
    )

    # ── 4. Deduplicate customers dimension ─────────────────────────────────────
    cust_cols = ["customer_id", "customer_state"]
    if "customer_unique_id" in customers.columns:
        cust_cols.append("customer_unique_id")
    customers_dim = customers[cust_cols].drop_duplicates("customer_id")
    if "customer_unique_id" not in customers_dim.columns:
        customers_dim["customer_unique_id"] = customers_dim["customer_id"]

    # ── 5. Parse timestamps ────────────────────────────────────────────────────
    for col in [
        "order_purchase_timestamp",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]:
        orders[col] = pd.to_datetime(orders[col], errors="coerce")

    # ── 6. Left-join strictly at order grain & assert zero fan-out ─────────────
    master = (
        orders
        .merge(items_agg, on="order_id", how="left")
        .merge(payments_agg, on="order_id", how="left")
        .merge(reviews_agg, on="order_id", how="left")
        .merge(customers_dim, on="customer_id", how="left")
    )

    assert len(master) == n_orders_before, (
        f"Join grain inflation detected: expected {n_orders_before} rows, got {len(master)}"
    )
    assert master["order_id"].is_unique, "Duplicate order_id detected after joins"

    # ── 7. Domain feature engineering ──────────────────────────────────────────
    master["delivery_days"] = (
        (master["order_delivered_customer_date"] - master["order_purchase_timestamp"])
        .dt.total_seconds() / 86400.0
    ).round(2)

    master["estimated_days"] = (
        (master["order_estimated_delivery_date"] - master["order_purchase_timestamp"])
        .dt.total_seconds() / 86400.0
    ).round(2)

    master["delay_days"] = (master["delivery_days"] - master["estimated_days"]).round(2)
    master["is_delivered"] = master["order_status"] == "delivered"
    master["is_late"] = (master["delay_days"] > 0).astype(int)

    master["total_items"] = master["total_items"].fillna(1).astype(int)
    master["item_subtotal"] = master["item_subtotal"].fillna(0.0)
    master["total_freight"] = master["total_freight"].fillna(0.0)
    master["total_payment"] = master["total_payment"].fillna(master["item_subtotal"] + master["total_freight"])
    master["payment_count"] = master["payment_count"].fillna(1).astype(int)
    master["max_installments"] = master["max_installments"].fillna(1).astype(int)
    master["primary_payment_method"] = master["primary_payment_method"].fillna("credit_card")
    master["installment_tier"] = master["max_installments"].apply(_assign_installment_tier)

    master["freight_to_price_ratio"] = np.where(
        master["item_subtotal"] > 0,
        (master["total_freight"] / master["item_subtotal"]).round(4),
        0.0,
    )

    master["customer_state"] = master["customer_state"].fillna("SP")
    master["seller_state"] = master["seller_state"].fillna("SP")
    master["primary_category"] = master["primary_category"].fillna("unknown")
    master["is_same_state"] = (master["seller_state"] == master["customer_state"]).astype(int)
    master["distance_km"] = [
        haversine_km(s, c) for s, c in zip(master["seller_state"], master["customer_state"])
    ]

    master["purchase_month"] = master["order_purchase_timestamp"].dt.month.fillna(1).astype(int)
    master["purchase_dayofweek"] = master["order_purchase_timestamp"].dt.dayofweek.fillna(0).astype(int)
    master["order_year"] = master["order_purchase_timestamp"].dt.year.fillna(2017).astype(int)
    master["order_year_month"] = master["order_purchase_timestamp"].dt.strftime("%Y-%m")
    master["review_score"] = master["review_score"].fillna(master["review_score"].median())

    return master


# ── Analytical Aggregation Helpers ─────────────────────────────────────────────
def get_kpis(df: pd.DataFrame) -> Dict[str, float]:
    total_orders = int(df["order_id"].nunique())
    cust_col = "customer_unique_id" if "customer_unique_id" in df.columns else "customer_id"
    total_customers = int(df[cust_col].nunique()) if len(df) else 0
    total_revenue = float(df["item_subtotal"].sum())
    aov = total_revenue / total_orders if total_orders else 0.0

    delivered = df[df["is_delivered"] & df["delivery_days"].notna() & (df["delivery_days"] > 0)]
    on_time_rate = float((delivered["is_late"] == 0).mean()) if len(delivered) else 0.0
    avg_review = float(df["review_score"].mean()) if len(df) else 0.0

    return {
        "total_orders": total_orders,
        "total_customers": total_customers,
        "total_revenue": round(total_revenue, 2),
        "avg_order_value": round(aov, 2),
        "on_time_delivery_rate": round(on_time_rate, 4),
        "avg_review_score": round(avg_review, 2),
    }


def get_monthly_orders_vs_delivery(df: pd.DataFrame) -> pd.DataFrame:
    """Monthly total orders alongside delivered on-time rate (%) for combo charting."""
    delivered = df[df["is_delivered"] & df["delivery_days"].notna() & (df["delivery_days"] > 0)].copy()
    delivered["on_time_flag"] = (delivered["is_late"] == 0).astype(float)

    orders_m = (
        df.groupby("order_year_month", as_index=False)
        .agg(total_orders=("order_id", "nunique"), total_revenue=("item_subtotal", "sum"))
    )
    deliv_m = (
        delivered.groupby("order_year_month", as_index=False)
        .agg(on_time_rate=("on_time_flag", "mean"))
    )
    merged = orders_m.merge(deliv_m, on="order_year_month", how="left").sort_values("order_year_month")
    merged["on_time_pct"] = (merged["on_time_rate"].fillna(0.0) * 100.0).round(1)
    return merged.reset_index(drop=True)


def get_monthly_sales(df: pd.DataFrame) -> pd.DataFrame:
    agg = (
        df.groupby("order_year_month", as_index=False)
        .agg(
            total_orders=("order_id", "nunique"),
            total_revenue=("item_subtotal", "sum"),
        )
        .sort_values("order_year_month")
        .reset_index(drop=True)
    )
    agg["avg_order_value"] = agg["total_revenue"] / agg["total_orders"].replace(0, np.nan)
    agg["rolling_3m_revenue"] = agg["total_revenue"].rolling(window=3, min_periods=1).mean()
    return agg


def get_category_performance(df: pd.DataFrame) -> pd.DataFrame:
    agg = (
        df.groupby("primary_category", as_index=False)
        .agg(
            total_revenue=("item_subtotal", "sum"),
            total_orders=("order_id", "nunique"),
            avg_review_score=("review_score", "mean"),
        )
        .sort_values("total_revenue", ascending=False)
        .reset_index(drop=True)
    )
    return agg


def get_delivery_by_state(df: pd.DataFrame) -> pd.DataFrame:
    delivered = df[df["is_delivered"] & df["delivery_days"].notna() & (df["delivery_days"] > 0)]
    agg = (
        delivered.groupby("customer_state", as_index=False)
        .agg(
            avg_delay_days=("delay_days", "mean"),
            avg_delivery_days=("delivery_days", "mean"),
            total_orders=("order_id", "nunique"),
            late_rate=("is_late", "mean"),
        )
        .sort_values("avg_delay_days", ascending=False)
        .reset_index(drop=True)
    )
    agg["late_rate_pct"] = (agg["late_rate"] * 100.0).round(1)
    agg["on_time_rate"] = 1.0 - agg["late_rate"]
    return agg
