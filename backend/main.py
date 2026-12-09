"""
main.py
FastAPI REST backend for the Olist BI & Predictive Analytics platform.
Serves all DuckDB analytics, ML benchmarks/inference, BI Assistant chat,
and the decoupled React SPA from `/frontend`.
"""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.schemas import (
    ChatRequest,
    ChatResponse,
    DataLoadRequest,
    PredictionRequest,
    PredictionResponse,
)
from backend.state import app_state
from src.models import predict_delivery

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    app_state.initialize()
    yield


app = FastAPI(
    title="Olist BI & Predictive Analytics API",
    description="Decoupled DuckDB + scikit-learn + BI Assistant REST service for Brazilian E-Commerce.",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _split_csv_param(value: Optional[str]) -> Optional[List[str]]:
    if not value:
        return None
    items = [v.strip() for v in value.split(",") if v.strip()]
    return items or None


def _ensure_ready() -> None:
    if app_state.warehouse is None or app_state.master_df is None:
        app_state.initialize()


# ── System & Data Endpoints ────────────────────────────────────────────────────
@app.get("/api/health")
def health():
    _ensure_ready()
    return {
        "status": "ok",
        "data_source": app_state.data_source,
        "total_records": len(app_state.master_df),
        "models_loaded": bool(app_state.reg_model and app_state.clf_model and app_state.rfm_result),
    }


@app.get("/api/filters")
def get_filters():
    _ensure_ready()
    opts = app_state.warehouse.get_filter_options()
    opts["data_source"] = app_state.data_source
    return opts


@app.post("/api/data/load")
def reload_data(req: DataLoadRequest):
    if req.data_dir and not os.path.isdir(req.data_dir):
        raise HTTPException(status_code=400, detail=f"Directory not found: {req.data_dir}")
    summary = app_state.initialize(data_dir=req.data_dir)
    if req.data_dir and "Synthetic" in summary["data_source"]:
        raise HTTPException(
            status_code=400,
            detail="Directory exists, but one or more required Olist CSV files were missing. Reverted/kept synthetic fallback.",
        )
    return summary


# ── Analytical Endpoints (DuckDB) ──────────────────────────────────────────────
@app.get("/api/overview")
def get_overview(
    year_min: Optional[int] = Query(default=None),
    year_max: Optional[int] = Query(default=None),
    statuses: Optional[str] = Query(default=None),
    states: Optional[str] = Query(default=None),
    categories: Optional[str] = Query(default=None),
):
    _ensure_ready()
    return app_state.warehouse.query_overview(
        year_min=year_min,
        year_max=year_max,
        statuses=_split_csv_param(statuses),
        states=_split_csv_param(states),
        categories=_split_csv_param(categories),
    )


@app.get("/api/delivery")
def get_delivery(
    year_min: Optional[int] = Query(default=None),
    year_max: Optional[int] = Query(default=None),
    statuses: Optional[str] = Query(default=None),
    states: Optional[str] = Query(default=None),
    categories: Optional[str] = Query(default=None),
):
    _ensure_ready()
    return app_state.warehouse.query_delivery_analytics(
        year_min=year_min,
        year_max=year_max,
        statuses=_split_csv_param(statuses),
        states=_split_csv_param(states),
        categories=_split_csv_param(categories),
    )


# ── Customer Segments (RFM K-Means) ────────────────────────────────────────────
_SEGMENT_RECS = {
    "Champions": "Reward with VIP loyalty tiers, early-access launches, and referral incentives.",
    "Loyal Customers": "Cross-sell complementary categories and request verified product reviews.",
    "Potential Loyalists": "Encourage second/third repeat orders with bundled free-shipping thresholds.",
    "At Risk": "Launch personalized win-back email sequences and time-limited vouchers.",
    "Lost Customers": "Target only with low-cost automated re-engagement or high-margin promos.",
}


@app.get("/api/segments")
def get_segments():
    _ensure_ready()
    rfm_res = app_state.rfm_result
    rfm_df = rfm_res["rfm_df"]

    summary_df = (
        rfm_df.groupby(["cluster", "segment"], observed=False)
        .agg(
            customers=("customer_id", "count"),
            avg_recency=("recency", "mean"),
            avg_frequency=("frequency", "mean"),
            avg_monetary=("monetary", "mean"),
            total_revenue=("monetary", "sum"),
        )
        .reset_index()
        .sort_values("avg_monetary", ascending=False)
    )
    summary_records = [
        {
            "cluster": int(r["cluster"]),
            "segment": str(r["segment"]),
            "customers": int(r["customers"]),
            "avg_recency": round(float(r["avg_recency"]), 1),
            "avg_frequency": round(float(r["avg_frequency"]), 2),
            "avg_monetary": round(float(r["avg_monetary"]), 2),
            "total_revenue": round(float(r["total_revenue"]), 2),
            "recommendation": _SEGMENT_RECS.get(str(r["segment"]), "Engage with targeted lifecycle campaigns."),
        }
        for _, r in summary_df.iterrows()
    ]

    sample_n = min(len(rfm_df), 900)
    sample_df = rfm_df.sample(n=sample_n, random_state=42)
    points = [
        {
            "customer_id": str(r["customer_id"]),
            "recency": int(r["recency"]),
            "frequency": int(r["frequency"]),
            "monetary": round(float(r["monetary"]), 2),
            "cluster": int(r["cluster"]),
            "segment": str(r["segment"]),
        }
        for _, r in sample_df.iterrows()
    ]

    return {
        "optimal_k": rfm_res["optimal_k"],
        "inertias": [{"k": int(k), "inertia": v} for k, v in rfm_res["inertia_values"].items()],
        "silhouettes": [{"k": int(k), "score": v} for k, v in rfm_res["silhouette_scores"].items()],
        "summary": summary_records,
        "points": points,
    }


# ── ML Metrics & What-If Inference ─────────────────────────────────────────────
@app.get("/api/models/metrics")
def get_model_metrics():
    _ensure_ready()
    reg = app_state.reg_model
    clf = app_state.clf_model
    return {
        "regression": {
            "best_model": reg["best_model_name"],
            "model_rmse": reg["model_rmse"],
            "baseline_rmse": reg["baseline_rmse"],
            "r2": reg["r2"],
            "comparison": reg["comparison"],
            "feature_importance": reg["feature_importance_df"].to_dict("records"),
        },
        "classification": {
            "best_model": clf["best_model_name"],
            "accuracy": clf["accuracy"],
            "precision": clf["precision"],
            "recall": clf["recall"],
            "f1": clf["f1"],
            "roc_auc": clf["roc_auc"],
            "confusion_matrix": clf["confusion_matrix"].tolist(),
            "comparison": clf["comparison"],
            "feature_importance": clf["feature_importance_df"].to_dict("records"),
        },
    }


@app.post("/api/predict", response_model=PredictionResponse)
def predict(req: PredictionRequest):
    _ensure_ready()
    result = predict_delivery(
        app_state.reg_model,
        app_state.clf_model,
        app_state.reg_model["feature_names"],
        app_state.clf_model["feature_names"],
        req.model_dump(),
    )
    return result


# ── Conversational BI Assistant ────────────────────────────────────────────────
@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    _ensure_ready()
    res = app_state.assistant.respond_structured(req.query)
    return {
        "intent": res["intent"],
        "entities": res["entities"],
        "answer": res["answer"],
        "chart": res["chart"],
    }


# ── Static Frontend SPA ────────────────────────────────────────────────────────
if os.path.isdir(FRONTEND_DIR):
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

    @app.get("/")
    def serve_index():
        return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))
