"""
state.py
Holds the in-memory analytical warehouse (DuckDB), master DataFrame,
trained scikit-learn models, and BI Assistant with reload support.
"""

from __future__ import annotations

import threading
from typing import Any, Dict, Optional

import pandas as pd

from src.chatbot import BI_Assistant
from src.data_loader import build_master_dataset, load_olist_data
from src.models import (
    run_rfm_clustering,
    train_classification_model,
    train_regression_model,
)
from src.warehouse import OlistWarehouse


class AppState:
    """Thread-safe container for data, DuckDB warehouse, and ML models."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.data_source: str = "Uninitialized"
        self.master_df: Optional[pd.DataFrame] = None
        self.warehouse: Optional[OlistWarehouse] = None
        self.reg_model: Optional[dict] = None
        self.clf_model: Optional[dict] = None
        self.rfm_result: Optional[dict] = None
        self.assistant: Optional[BI_Assistant] = None

    def initialize(self, data_dir: Optional[str] = None) -> Dict[str, Any]:
        with self._lock:
            raw_data, source_label = load_olist_data(data_dir=data_dir)
            master_df = build_master_dataset(raw_data)

            if self.warehouse is None:
                self.warehouse = OlistWarehouse(master_df)
            else:
                self.warehouse.reload(master_df)

            self.master_df = master_df
            self.data_source = source_label
            self.reg_model = train_regression_model(master_df)
            self.clf_model = train_classification_model(master_df)
            self.rfm_result = run_rfm_clustering(master_df)
            self.assistant = BI_Assistant(master_df, rfm_result=self.rfm_result)

            return {
                "data_source": self.data_source,
                "total_orders": int(master_df["order_id"].nunique()),
                "reg_best_model": self.reg_model["best_model_name"],
                "clf_best_model": self.clf_model["best_model_name"],
                "rfm_optimal_k": self.rfm_result["optimal_k"],
            }


app_state = AppState()
