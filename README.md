# AI Ops Copilot

Retail operations analytics platform and read-only AI assistant built on the UCI **Online Retail II** dataset, SQLite, FastAPI, and Streamlit.

## Architecture
- **Ingestion & Quality (`src/ingestion/load_data.py`, `src/quality/validate.py`):** Stages raw retail transactions and logs quality checks (nulls, duplicates, cancelled invoices starting with `C`, non-positive quantities/prices, and invalid dates).
- **Analytics Store & KPIs (`src/database/build_db.py`, `src/analytics/kpis.py`):** Builds SQLite tables with indexes and computes **Gross Valid Sales**, **Net After Credits**, **Valid Orders**, **Average Order Value (AOV)**, **Cancellation Order Rate**, and **Top Products**.
- **Read-Only API & Copilot (`api/main.py`):** Exposes metrics, quality status, and a read-only `/assistant/query` endpoint that blocks write/mutation terms (`DELETE`, `DROP`, `UPDATE`, `INSERT`, etc.) and personal data queries while grounding answers in deterministic tool outputs.
- **Dashboard (`dashboard/app.py`):** Dark-themed Streamlit executive dashboard supporting FastAPI mode with automatic fallback to local/demo SQLite for standalone deployment.
- **Automated Daily Report (`automation/daily_report.py`):** Generates timestamped JSON and Markdown summaries and flags when the cancellation/return rate exceeds a configured threshold.

## Local Setup

    python -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    python -m src.ingestion.load_data --source data/raw/archive/online_retail_II.csv
    python -m src.database.build_db --input data/processed/ingested_<run_id>.parquet
    uvicorn api.main:app --reload
    streamlit run dashboard/app.py
