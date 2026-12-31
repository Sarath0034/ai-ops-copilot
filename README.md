# AI Ops Copilot

Retail operations analytics platform and **autonomous Text-to-SQL AI assistant** built on the UCI Online Retail II dataset, SQLite, Google Gemini API (`google-genai`), FastAPI, and Streamlit.

**Live Demo:** https://4rsoywwfg2cn5sj82rwwpd.streamlit.app/

## Architecture

- **Ingestion & Quality (`src/ingestion/load_data.py`, `src/quality/validate.py`):** Stages raw retail transactions and logs quality checks (nulls, duplicates, cancelled invoices starting with `C`, non-positive quantities/prices, and invalid dates).
- **Analytics Store & KPIs (`src/database/build_db.py`, `src/analytics/kpis.py`):** Builds SQLite tables with indexes and computes Gross Valid Sales, Net After Credits, Valid Orders, Average Order Value (AOV), Cancellation Order Rate, and Top Products.
- **Autonomous SQL Agent (`src/agent/sql_agent.py`):** Gemini-powered Text-to-SQL agent (`gemini-3.5-flash-lite`) with read-only SQL safety guardrails, a self-healing retry loop (up to 2 retries), automated Plotly chart generation, and executive summary extraction.
- **Read-Only API & Copilot (`api/main.py`):** Exposes metrics, quality status, and a read-only `/assistant/query` endpoint that blocks write/mutation terms (`DELETE`, `DROP`, `UPDATE`, `INSERT`, etc.) and personal data queries while grounding answers in deterministic tool outputs.
- **Dashboard (`dashboard/app.py`):** Dark-themed Streamlit executive dashboard supporting FastAPI mode with automatic fallback to local/demo SQLite for standalone deployment.
- **Automated Daily Report (`automation/daily_report.py`):** Generates timestamped JSON and Markdown summaries and flags when the cancellation/return rate exceeds a configured threshold.

## Autonomous Text-to-SQL Agent

**AI Ops Copilot** lets users ask plain-English business questions directly against the SQLite database:

- **Read-Only SQL Safety Guard:** Blocks destructive statements (`DROP`, `DELETE`, `UPDATE`, `ALTER`, `TRUNCATE`, `CREATE`, `REPLACE`, `ATTACH`, `DETACH`, `PRAGMA`) and restricts execution to `SELECT`/`WITH` queries.
- **Self-Healing Retry Loop:** Automatically captures SQLite syntax or column errors and feeds them back to the LLM to fix and re-run the query (up to 2 retries).
- **Auto-Visualization & Executive Summary:** Renders results across three tabs (**Executive Summary**, **Generated SQL**, and **Data & Chart**) with interactive Plotly bar charts and concise business takeaways.
- **Dual-Mode Architecture:** Supports local FastAPI execution and automatic Standalone SQLite fallback on Streamlit Community Cloud.

## Local Setup

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Set your Gemini API key for the autonomous SQL agent
$env:GEMINI_API_KEY="your_gemini_api_key_here"

# Build the dataset and SQLite database
python -m src.ingestion.load_data --source data/raw/archive/online_retail_II.csv
python -m src.database.build_db --input data/processed/ingested_<run_id>.parquet

# Run the FastAPI backend and Streamlit dashboard
uvicorn api.main:app --reload
streamlit run dashboard/app.py
