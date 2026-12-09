"""
warehouse.py
DuckDB-backed analytical query layer for the Olist BI platform.
Executes parameterized SQL aggregations over the grain-safe master table
without exposing raw SQL execution to end-users.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import duckdb
import pandas as pd


class OlistWarehouse:
    """In-memory DuckDB analytical engine over the Olist master dataset."""

    def __init__(self, master_df: pd.DataFrame) -> None:
        self.con = duckdb.connect(database=":memory:")
        self._load_table(master_df)

    def _load_table(self, master_df: pd.DataFrame) -> None:
        self.con.register("master_df_view", master_df)
        self.con.execute("CREATE OR REPLACE TABLE master_orders AS SELECT * FROM master_df_view")

    def reload(self, master_df: pd.DataFrame) -> None:
        self._load_table(master_df)

    @staticmethod
    def _build_where(
        year_min: Optional[int] = None,
        year_max: Optional[int] = None,
        statuses: Optional[List[str]] = None,
        states: Optional[List[str]] = None,
        categories: Optional[List[str]] = None,
    ) -> Tuple[str, List[Any]]:
        clauses: List[str] = []
        params: List[Any] = []

        if year_min is not None:
            clauses.append("order_year >= ?")
            params.append(int(year_min))
        if year_max is not None:
            clauses.append("order_year <= ?")
            params.append(int(year_max))

        if statuses:
            placeholders = ", ".join(["?"] * len(statuses))
            clauses.append(f"order_status IN ({placeholders})")
            params.extend(statuses)

        if states:
            placeholders = ", ".join(["?"] * len(states))
            clauses.append(f"customer_state IN ({placeholders})")
            params.extend(states)

        if categories:
            placeholders = ", ".join(["?"] * len(categories))
            clauses.append(f"product_category_name IN ({placeholders})")
            params.extend(categories)

        where_sql = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        return where_sql, params

    def get_filter_options(self) -> Dict[str, Any]:
        years = self.con.execute(
            "SELECT MIN(order_year), MAX(order_year), COUNT(*) FROM master_orders WHERE order_year > 0"
        ).fetchone()
        statuses = [
            r[0] for r in self.con.execute(
                "SELECT DISTINCT order_status FROM master_orders WHERE order_status IS NOT NULL ORDER BY 1"
            ).fetchall()
        ]
        states = [
            r[0] for r in self.con.execute(
                "SELECT customer_state, COUNT(*) AS cnt FROM master_orders "
                "GROUP BY customer_state ORDER BY cnt DESC"
            ).fetchall()
        ]
        categories = [
            r[0] for r in self.con.execute(
                "SELECT product_category_name, COUNT(*) AS cnt FROM master_orders "
                "GROUP BY product_category_name ORDER BY cnt DESC"
            ).fetchall()
        ]
        seller_states = [
            r[0] for r in self.con.execute(
                "SELECT DISTINCT seller_state FROM master_orders WHERE seller_state IS NOT NULL ORDER BY 1"
            ).fetchall()
        ]
        return {
            "min_year": int(years[0] or 2016),
            "max_year": int(years[1] or 2018),
            "total_records": int(years[2] or 0),
            "statuses": statuses,
            "states": states,
            "seller_states": seller_states,
            "categories": categories,
        }

    def query_overview(
        self,
        year_min: Optional[int] = None,
        year_max: Optional[int] = None,
        statuses: Optional[List[str]] = None,
        states: Optional[List[str]] = None,
        categories: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        where_sql, params = self._build_where(year_min, year_max, statuses, states, categories)

        kpi_sql = f"""
            SELECT
                COUNT(DISTINCT order_id) AS total_orders,
                COALESCE(SUM(item_revenue), 0.0) AS total_revenue,
                COALESCE(SUM(item_revenue) / NULLIF(COUNT(DISTINCT order_id), 0), 0.0) AS avg_order_value,
                COALESCE(AVG(review_score), 0.0) AS avg_review_score,
                COALESCE(AVG(freight_value), 0.0) AS avg_freight,
                COALESCE(
                    SUM(CASE WHEN is_delivered AND delivery_days > 0 AND is_late = 0 THEN 1 ELSE 0 END) * 1.0
                    / NULLIF(SUM(CASE WHEN is_delivered AND delivery_days > 0 THEN 1 ELSE 0 END), 0),
                    0.0
                ) AS on_time_delivery_rate,
                COALESCE(
                    SUM(CASE WHEN is_delivered AND delivery_days > 0 AND is_late = 1 THEN 1 ELSE 0 END),
                    0
                ) AS late_orders
            FROM master_orders
            {where_sql}
        """
        row = self.con.execute(kpi_sql, params).fetchone()
        kpis = {
            "total_orders": int(row[0] or 0),
            "total_revenue": round(float(row[1] or 0.0), 2),
            "avg_order_value": round(float(row[2] or 0.0), 2),
            "avg_review_score": round(float(row[3] or 0.0), 2),
            "avg_freight": round(float(row[4] or 0.0), 2),
            "on_time_delivery_rate": round(float(row[5] or 0.0), 4),
            "late_orders": int(row[6] or 0),
        }

        monthly_sql = f"""
            SELECT
                order_year_month,
                COUNT(DISTINCT order_id) AS total_orders,
                ROUND(SUM(item_revenue), 2) AS total_revenue,
                ROUND(SUM(item_revenue) / NULLIF(COUNT(DISTINCT order_id), 0), 2) AS avg_order_value
            FROM master_orders
            {where_sql}
            GROUP BY order_year_month
            ORDER BY order_year_month
        """
        monthly_df = self.con.execute(monthly_sql, params).df()
        monthly_df["mom_growth_pct"] = (
            monthly_df["total_revenue"].pct_change().fillna(0.0) * 100.0
        ).round(1)

        cat_sql = f"""
            SELECT
                product_category_name,
                ROUND(SUM(item_revenue), 2) AS total_revenue,
                COUNT(DISTINCT order_id) AS total_orders,
                ROUND(AVG(review_score), 2) AS avg_review_score,
                ROUND(
                    AVG(CASE WHEN is_delivered AND delivery_days > 0 THEN is_late * 100.0 END),
                    1
                ) AS late_rate_pct
            FROM master_orders
            {where_sql}
            GROUP BY product_category_name
            ORDER BY total_revenue DESC
        """
        cat_df = self.con.execute(cat_sql, params).df()

        payment_sql = f"""
            SELECT
                payment_type,
                COUNT(DISTINCT order_id) AS total_orders,
                ROUND(SUM(total_payment), 2) AS total_payment
            FROM master_orders
            {where_sql}
            GROUP BY payment_type
            ORDER BY total_orders DESC
        """
        payment_df = self.con.execute(payment_sql, params).df()

        return {
            "kpis": kpis,
            "monthly_sales": monthly_df.to_dict("records"),
            "category_performance": cat_df.to_dict("records"),
            "payment_breakdown": payment_df.to_dict("records"),
        }

    def query_delivery_analytics(
        self,
        year_min: Optional[int] = None,
        year_max: Optional[int] = None,
        statuses: Optional[List[str]] = None,
        states: Optional[List[str]] = None,
        categories: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        where_sql, params = self._build_where(year_min, year_max, statuses, states, categories)
        deliv_cond = "is_delivered AND delivery_days IS NOT NULL AND delivery_days > 0 AND delivery_days < 120"
        combined_where = f"{where_sql} AND {deliv_cond}" if where_sql else f"WHERE {deliv_cond}"

        summary_row = self.con.execute(
            f"""
            SELECT
                COALESCE(AVG(delivery_days), 0.0),
                COALESCE(AVG(delay_days), 0.0),
                COALESCE(AVG(CASE WHEN is_late = 0 THEN 1.0 ELSE 0.0 END), 0.0),
                COALESCE(AVG(distance_km), 0.0),
                COALESCE(AVG(freight_value), 0.0)
            FROM master_orders
            {combined_where}
            """,
            params,
        ).fetchone()

        summary = {
            "avg_delivery_days": round(float(summary_row[0] or 0.0), 2),
            "avg_delay_days": round(float(summary_row[1] or 0.0), 2),
            "on_time_rate": round(float(summary_row[2] or 0.0), 4),
            "avg_distance_km": round(float(summary_row[3] or 0.0), 1),
            "avg_freight": round(float(summary_row[4] or 0.0), 2),
        }

        reviews_df = self.con.execute(
            f"""
            SELECT
                CAST(ROUND(review_score) AS INTEGER) AS score,
                COUNT(*) AS count
            FROM master_orders
            {where_sql}
            GROUP BY 1
            ORDER BY 1
            """,
            params,
        ).df()

        state_df = self.con.execute(
            f"""
            SELECT
                customer_state,
                ROUND(AVG(delay_days), 2) AS avg_delay_days,
                ROUND(AVG(delivery_days), 2) AS avg_delivery_days,
                COUNT(DISTINCT order_id) AS total_orders,
                ROUND(AVG(CASE WHEN is_late = 0 THEN 1.0 ELSE 0.0 END), 4) AS on_time_rate,
                ROUND(AVG(freight_value), 2) AS avg_freight
            FROM master_orders
            {combined_where}
            GROUP BY customer_state
            ORDER BY avg_delay_days DESC
            """,
            params,
        ).df()

        scatter_df = self.con.execute(
            f"""
            SELECT
                ROUND(freight_value, 2) AS freight_value,
                ROUND(delivery_days, 2) AS delivery_days,
                ROUND(distance_km, 0) AS distance_km,
                is_late,
                customer_state,
                product_category_name
            FROM master_orders
            {combined_where}
            USING SAMPLE 600 ROWS
            """,
            params,
        ).df()

        delays_list = [
            float(r[0]) for r in self.con.execute(
                f"SELECT ROUND(delay_days, 1) FROM master_orders {combined_where}",
                params,
            ).fetchall()
        ]

        return {
            "summary": summary,
            "review_distribution": reviews_df.to_dict("records"),
            "state_delivery": state_df.to_dict("records"),
            "freight_scatter": scatter_df.to_dict("records"),
            "delay_values": delays_list,
        }
