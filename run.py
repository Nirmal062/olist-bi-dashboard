"""
run.py
Single-command launcher for the Olist BI & Predictive Analytics Full-Stack App
(FastAPI REST backend + DuckDB warehouse + React SPA).
"""

import uvicorn


if __name__ == "__main__":
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=True)
