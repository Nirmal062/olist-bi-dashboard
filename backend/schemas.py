"""Pydantic schemas for the Olist BI FastAPI backend."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class DataLoadRequest(BaseModel):
    data_dir: Optional[str] = Field(
        default=None,
        description="Local directory containing the 7 Olist CSV files. Leave empty to use synthetic data.",
    )


class PredictionRequest(BaseModel):
    product_category_name: str = "cama_mesa_banho"
    seller_state: str = "SP"
    customer_state: str = "RJ"
    freight_value: float = Field(default=24.0, ge=0.0, le=500.0)
    item_revenue: float = Field(default=150.0, ge=1.0, le=20000.0)
    total_payment: float = Field(default=174.0, ge=1.0, le=25000.0)
    total_items: int = Field(default=1, ge=1, le=50)
    estimated_days: int = Field(default=15, ge=1, le=90)
    avg_product_weight_g: float = Field(default=800.0, ge=10.0, le=50000.0)
    avg_volume_cm3: float = Field(default=3500.0, ge=50.0, le=200000.0)


class DriverItem(BaseModel):
    feature: str
    impact_days: float
    direction: str


class PredictionResponse(BaseModel):
    predicted_days: float
    baseline_days: float
    late_probability: float
    risk_level: str
    distance_km: float
    is_same_state: bool
    drivers: List[DriverItem]


class ChatRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)


class ChatResponse(BaseModel):
    intent: str
    entities: Dict[str, Any]
    answer: str
    chart: Optional[Dict[str, Any]] = None
