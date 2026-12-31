import sqlite3
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

API_BASE = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="AI Ops Copilot",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
        [data-testid="stToolbar"] {
            visibility: hidden;
            height: 0%;
            position: fixed;
        }
        [data-testid="stHeader"] {
            background: rgba(0, 0, 0, 0);
        }
        footer {
            visibility: hidden;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# Custom dark SaaS UI styling + small circular center loader
st.markdown("""
<style>
    .stApp {
        background: radial-gradient(circle at top right, #1b1f3a 0%, #0d1117 45%, #090c10 100%);
        color: #e6edf3;
    }
    section[data-testid="stSidebar"] {
        background-color: #0d1117;
        border-right: 1px solid rgba(139, 148, 158, 0.18);
    }
    header[data-testid="stHeader"] {
        background: transparent;
    }
    #MainMenu, footer {visibility: hidden;}

    /* Small circular centered loader */
    div[data-testid="stStatusWidget"],
    div[data-testid="stSpinner"] {
        position: fixed !important;
        top: 50% !important;
        left: 50% !important;
        transform: translate(-50%, -50%) !important;
        z-index: 99999 !important;
        background: rgba(15, 23, 42, 0.92) !important;
        border: 1px solid rgba(99, 102, 241, 0.45) !important;
        border-radius: 50% !important;
        width: 58px !important;
        height: 58px !important;
        padding: 0 !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        box-shadow: 0 12px 32px rgba(0, 0, 0, 0.55) !important;
        backdrop-filter: blur(8px);
    }

    /* Hide default spinner svg & text inside the circle */
    div[data-testid="stSpinner"] > div > svg,
    div[data-testid="stSpinner"] > div > span,
    div[data-testid="stStatusWidget"] * {
        display: none !important;
    }

    /* Render small smooth rotating ring */
    div[data-testid="stSpinner"] > div::before,
    div[data-testid="stStatusWidget"]::before {
        content: "";
        display: block;
        width: 24px;
        height: 24px;
        border-radius: 50%;
        border: 3px solid rgba(99, 102, 241, 0.25);
        border-top-color: #38bdf8;
        border-right-color: #a855f7;
        animation: opsSpin 0.75s linear infinite;
    }
    @keyframes opsSpin {
        to { transform: rotate(360deg); }
    }

    .hero-banner {
        background: linear-gradient(135deg, rgba(31, 41, 68, 0.85), rgba(17, 24, 39, 0.92));
        border: 1px solid rgba(99, 102, 241, 0.35);
        border-radius: 16px;
        padding: 1.5rem 2rem;
        margin-bottom: 1.4rem;
        box-shadow: 0 12px 32px rgba(0, 0, 0, 0.35);
    }
    .hero-badge {
        display: inline-block;
        font-size: 0.72rem;
        font-weight: 600;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: #a5b4fc;
        background: rgba(99, 102, 241, 0.18);
        border: 1px solid rgba(99, 102, 241, 0.4);
        border-radius: 999px;
        padding: 0.25rem 0.75rem;
        margin-bottom: 0.6rem;
    }
    .hero-title {
        font-size: 2rem;
        font-weight: 700;
        margin: 0;
        color: #f8fafc;
        letter-spacing: -0.02em;
    }
    .hero-sub {
        font-size: 0.95rem;
        color: #94a3b8;
        margin: 0.35rem 0 0 0;
    }

    .kpi-card {
        background: rgba(22, 27, 34, 0.82);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 14px;
        padding: 1.2rem 1.35rem;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.28);
        transition: border-color 0.2s ease, transform 0.2s ease;
    }
    .kpi-card:hover {
        border-color: rgba(99, 102, 241, 0.55);
        transform: translateY(-2px);
    }
    .kpi-label {
        font-size: 0.78rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #94a3b8;
        margin-bottom: 0.45rem;
    }
    .kpi-value {
        font-size: 1.75rem;
        font-weight: 700;
        color: #f8fafc;
        line-height: 1.15;
    }
    .kpi-pill {
        display: inline-block;
        margin-top: 0.55rem;
        font-size: 0.72rem;
        font-weight: 600;
        padding: 0.2rem 0.55rem;
        border-radius: 999px;
    }
    .pill-blue {
        background: rgba(56, 189, 248, 0.15);
        color: #7dd3fc;
        border: 1px solid rgba(56, 189, 248, 0.3);
    }
    .pill-green {
        background: rgba(34, 197, 94, 0.15);
        color: #86efac;
        border: 1px solid rgba(34, 197, 94, 0.35);
    }
    .pill-red {
        background: rgba(244, 63, 94, 0.15);
        color: #fda4af;
        border: 1px solid rgba(244, 63, 94, 0.35);
    }

    .section-title {
        font-size: 1.15rem;
        font-weight: 600;
        color: #f1f5f9;
        margin: 1.2rem 0 0.6rem 0;
    }
</style>
""", unsafe_allow_html=True)


def get_db_path() -> Path | None:
    for candidate in [
        ROOT_DIR / "ai_ops.db",
        ROOT_DIR / "data" / "demo_ai_ops.db",
        Path("ai_ops.db"),
        Path("data/demo_ai_ops.db"),
    ]:
        if candidate.exists():
            return candidate
    return None


def _connect_sqlite() -> sqlite3.Connection:
    db_path = get_db_path()
    if db_path is None:
        raise FileNotFoundError("No SQLite database found (ai_ops.db or data/demo_ai_ops.db).")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def _table_exists(conn: sqlite3.Connection, table_name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
        (table_name,),
    ).fetchone()
    return row is not None


def _detect_sales_table(conn: sqlite3.Connection) -> str | None:
    for name in ["retail_transactions", "transactions", "sales", "orders", "clean_transactions"]:
        if _table_exists(conn, name):
            return name
    row = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' LIMIT 1"
    ).fetchone()
    return row["name"] if row else None


def load_fallback_sales(country: str | None = None) -> dict:
    try:
        from src.analytics.kpis import get_sales_summary
        conn = _connect_sqlite()
        try:
            summary = get_sales_summary(conn)
            if isinstance(summary, dict) and "kpis" in summary:
                return summary
        finally:
            conn.close()
    except Exception:
        pass

    conn = _connect_sqlite()
    try:
        table = _detect_sales_table(conn)
        if not table:
            return {
                "kpis": {
                    "gross_valid_sales": 0.0,
                    "net_after_credits": 0.0,
                    "valid_orders": 0,
                    "cancelled_orders": 0,
                    "avg_order_value": 0.0,
                    "cancellation_order_rate": 0.0,
                },
                "coverage": {"min_date": "N/A", "max_date": "N/A"},
                "filters": {"country": country or "ALL"},
            }

        cols = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
        where_clauses = []
        params: list = []
        if country and "country" in cols:
            where_clauses.append("LOWER(country) = LOWER(?)")
            params.append(country)
        where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

        amount_col = "total_amount" if "total_amount" in cols else ("amount" if "amount" in cols else ("line_total" if "line_total" in cols else None))
        date_col = "invoice_date" if "invoice_date" in cols else ("order_date" if "order_date" in cols else ("date" if "date" in cols else None))
        invoice_col = "invoice_no" if "invoice_no" in cols else ("order_id" if "order_id" in cols else None)

        min_max = {"min_date": "N/A", "max_date": "N/A"}
        if date_col:
            mm_row = conn.execute(
                f"SELECT MIN({date_col}) AS min_d, MAX({date_col}) AS max_d FROM {table} {where_sql}",
                params,
            ).fetchone()
            if mm_row:
                min_max = {
                    "min_date": str(mm_row["min_d"] or "N/A")[:10],
                    "max_date": str(mm_row["max_d"] or "N/A")[:10],
                }

        if amount_col:
            gross = float(
                conn.execute(
                    f"SELECT COALESCE(SUM(CASE WHEN {amount_col} > 0 THEN {amount_col} ELSE 0 END), 0) AS v FROM {table} {where_sql}",
                    params,
                ).fetchone()["v"]
            )
            net = float(
                conn.execute(
                    f"SELECT COALESCE(SUM({amount_col}), 0) AS v FROM {table} {where_sql}",
                    params,
                ).fetchone()["v"]
            )
        else:
            gross = 0.0
            net = 0.0

        total_rows = int(conn.execute(f"SELECT COUNT(*) AS c FROM {table} {where_sql}", params).fetchone()["c"])
        valid_orders = (
            int(conn.execute(f"SELECT COUNT(DISTINCT {invoice_col}) AS c FROM {table} {where_sql}", params).fetchone()["c"])
            if invoice_col
            else total_rows
        )
        cancelled_orders = 0
        if "is_cancelled" in cols:
            c_where = ["COALESCE(is_cancelled, 0) = 1"]
            c_params: list = []
            if country and "country" in cols:
                c_where.append("LOWER(country) = LOWER(?)")
                c_params.append(country)
            c_sql = f"WHERE {' AND '.join(c_where)}"
            if invoice_col:
                cancelled_orders = int(
                    conn.execute(f"SELECT COUNT(DISTINCT {invoice_col}) AS c FROM {table} {c_sql}", c_params).fetchone()["c"]
                )
            else:
                cancelled_orders = int(
                    conn.execute(f"SELECT COUNT(*) AS c FROM {table} {c_sql}", c_params).fetchone()["c"]
                )
        elif invoice_col:
            inv_str = f"CAST({invoice_col} AS TEXT)"
            cancel_where = f"WHERE {inv_str} LIKE 'C%'" + (f" AND ({' AND '.join(where_clauses)})" if where_clauses else "")
            cancelled_orders = int(conn.execute(f"SELECT COUNT(DISTINCT {invoice_col}) AS c FROM {table} {cancel_where}", params).fetchone()["c"])

        aov = (gross / valid_orders) if valid_orders else 0.0
        total_orders_denom = valid_orders + cancelled_orders
        cancel_rate = (cancelled_orders / total_orders_denom) if total_orders_denom else 0.0

        return {
            "kpis": {
                "gross_valid_sales": gross,
                "net_after_credits": net,
                "valid_orders": valid_orders,
                "cancelled_orders": cancelled_orders,
                "avg_order_value": aov,
                "cancellation_order_rate": cancel_rate,
            },
            "coverage": min_max,
            "filters": {"country": country or "ALL"},
        }
    finally:
        conn.close()


def load_fallback_top_products(limit: int = 10, country: str | None = None) -> list[dict]:
    conn = _connect_sqlite()
    try:
        table = _detect_sales_table(conn)
        if not table:
            return []
        cols = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
        desc_col = "description" if "description" in cols else ("product_name" if "product_name" in cols else None)
        code_col = "stock_code" if "stock_code" in cols else ("product_id" if "product_id" in cols else None)
        amount_col = (
            "line_total"
            if "line_total" in cols
            else ("total_amount" if "total_amount" in cols else ("amount" if "amount" in cols else None))
        )
        qty_col = "quantity" if "quantity" in cols else ("units_sold" if "units_sold" in cols else None)
        inv_col = (
            "invoice"
            if "invoice" in cols
            else ("invoice_no" if "invoice_no" in cols else ("order_id" if "order_id" in cols else None))
        )

        if not desc_col or not amount_col:
            return []

        where_clauses = []
        params: list = []
        if "is_valid_line" in cols:
            where_clauses.append("COALESCE(is_valid_line, 1) = 1")
        if country and "country" in cols:
            where_clauses.append("LOWER(country) = LOWER(?)")
            params.append(country)
        where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

        code_expr = f"COALESCE(CAST({code_col} AS TEXT), 'N/A')" if code_col else "'N/A'"
        qty_expr = f"COALESCE(SUM({qty_col}), 0)" if qty_col else "COUNT(*)"
        ord_expr = f"COUNT(DISTINCT {inv_col})" if inv_col else "COUNT(*)"

        rows = conn.execute(
            f"""
            SELECT
                {code_expr} AS stock_code,
                COALESCE(CAST({desc_col} AS TEXT), 'Unknown Product') AS description,
                COALESCE(SUM({amount_col}), 0) AS total_sales,
                {qty_expr} AS units_sold,
                {ord_expr} AS orders_count
            FROM {table}
            {where_sql}
            GROUP BY {code_expr}, description
            ORDER BY total_sales DESC
            LIMIT ?
            """,
            [*params, limit],
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

def load_fallback_quality() -> dict | None:
    conn = _connect_sqlite()
    try:
        for q_table in ["quality_reports", "data_quality_log", "quality_metrics"]:
            if _table_exists(conn, q_table):
                row = conn.execute(f"SELECT * FROM {q_table} ORDER BY rowid DESC LIMIT 1").fetchone()
                if row:
                    return dict(row)
        table = _detect_sales_table(conn)
        if not table:
            return None
        cols = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
        total_rows = int(conn.execute(f"SELECT COUNT(*) AS c FROM {table}").fetchone()["c"])
        cancelled_lines = (
            int(
                conn.execute(
                    f"SELECT COUNT(*) AS c FROM {table} WHERE COALESCE(is_cancelled, 0) = 1"
                ).fetchone()["c"]
            )
            if "is_cancelled" in cols
            else 0
        )
        return {
            "total_rows": total_rows,
            "duplicate_rows": 0,
            "cancelled_invoice_rows": cancelled_lines,
            "invalid_date_rows": 0,
        }
    finally:
        conn.close()

def run_fallback_assistant(question: str, country: str | None = None) -> dict:
    q_low = question.lower()
    sales = load_fallback_sales(country=country)
    kpis = sales["kpis"]
    top = load_fallback_top_products(limit=5, country=country)
    top_names = ", ".join(f"{p.get('description', 'Item')} ({p.get('total_sales', 0):,.2f})" for p in top[:5]) or "N/A"
    answer = (
        f"Scope: {country or 'ALL'} | Gross Valid Sales: {kpis['gross_valid_sales']:,.2f} | "
        f"Net Sales: {kpis['net_after_credits']:,.2f} | Valid Orders: {kpis['valid_orders']:,} | "
        f"AOV: {kpis['avg_order_value']:,.2f} | Cancellation Rate: {kpis['cancellation_order_rate']*100:.2f}%."
    )
    if "product" in q_low or "top" in q_low:
        answer += f" Top products: {top_names}."
    return {"status": "ok", "answer": answer}


# Backend health check with standalone SQLite fallback
try:
    health = requests.get(f"{API_BASE}/health", timeout=3).json()
    api_ok = True
    db_ok = bool(health.get("database_exists"))
except Exception:
    api_ok = False
    db_ok = get_db_path() is not None

if not api_ok and not db_ok:
    st.error("Backend API is offline and no local SQLite database was found.")
    st.stop()

# Sidebar Controls
with st.sidebar:
    st.markdown("### Controls")
    country_filter = st.text_input("Country Filter", value="", placeholder="e.g. United Kingdom (blank = ALL)")
    top_n = st.slider("Top Products to Display", min_value=5, max_value=20, value=10, step=1)
    st.markdown("---")
    st.markdown("### Quick Copilot Prompts")
    quick_q = None
    if st.button("Summarize overall sales", use_container_width=True):
        quick_q = "Summarize gross sales, valid orders, AOV, and cancellation rate"
    if st.button("Top 5 products", use_container_width=True):
        quick_q = "What are the top 5 products by sales?"
    if st.button("Data quality status", use_container_width=True):
        quick_q = "Show the latest data quality report summary"
    st.markdown("---")
    st.markdown("### System Status")
    st.success("API Online" if api_ok else "Standalone SQLite Mode")
    st.success("Database Connected" if db_ok else "Database Missing")

country_param = country_filter.strip() if country_filter.strip() else None

# Fetch KPI data
params = {"country": country_param} if country_param else {}
if api_ok:
    sales_resp = requests.get(f"{API_BASE}/metrics/sales", params=params, timeout=15).json()
else:
    sales_resp = load_fallback_sales(country=country_param)

kpis = sales_resp["kpis"]
cov = sales_resp["coverage"]

# Hero Header
st.markdown(f"""
<div class="hero-banner">
    <div class="hero-badge">Executive Operations Dashboard</div>
    <h1 class="hero-title">AI Ops Copilot</h1>
    <p class="hero-sub">
        <strong>Coverage:</strong> {cov['min_date']} to {cov['max_date']} &nbsp;|&nbsp;
        <strong>Scope:</strong> {sales_resp.get('filters', {}).get('country', country_param or 'ALL')}
    </p>
</div>
""", unsafe_allow_html=True)

# KPI Row
cancel_pct = kpis["cancellation_order_rate"] * 100
cancel_pill_class = "pill-red" if cancel_pct > 8.0 else "pill-green"
cancel_pill_text = "Above 8% threshold" if cancel_pct > 8.0 else "Within 8% threshold"

c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-label">Gross Valid Sales</div>
        <div class="kpi-value">{kpis['gross_valid_sales']:,.2f}</div>
        <div class="kpi-pill pill-blue">Net: {kpis['net_after_credits']:,.2f}</div>
    </div>
    """, unsafe_allow_html=True)
with c2:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-label">Valid Orders</div>
        <div class="kpi-value">{kpis['valid_orders']:,}</div>
        <div class="kpi-pill pill-blue">Cancelled: {kpis['cancelled_orders']:,}</div>
    </div>
    """, unsafe_allow_html=True)
with c3:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-label">Avg Order Value (AOV)</div>
        <div class="kpi-value">{kpis['avg_order_value']:,.2f}</div>
        <div class="kpi-pill pill-green">Per distinct invoice</div>
    </div>
    """, unsafe_allow_html=True)
with c4:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-label">Cancellation Order Rate</div>
        <div class="kpi-value">{cancel_pct:.2f}%</div>
        <div class="kpi-pill {cancel_pill_class}">{cancel_pill_text}</div>
    </div>
    """, unsafe_allow_html=True)

# Fetch Top Products
top_params = {"limit": top_n}
if country_param:
    top_params["country"] = country_param

if api_ok:
    top_resp = requests.get(f"{API_BASE}/metrics/products/top", params=top_params, timeout=15).json()
    top_df = pd.DataFrame(top_resp["top_products"])
else:
    top_df = pd.DataFrame(load_fallback_top_products(limit=top_n, country=country_param))

# Main Analytics Split
left_col, right_col = st.columns([1.35, 1])

with left_col:
    st.markdown(f'<div class="section-title">Top {top_n} Products by Revenue</div>', unsafe_allow_html=True)
    if not top_df.empty:
        fig = px.bar(
            top_df,
            x="total_sales",
            y="description",
            orientation="h",
            color="total_sales",
            color_continuous_scale=["#3b82f6", "#6366f1", "#a855f7"],
        )
        fig.update_layout(
            paper_bgcolor="rgba(22, 27, 34, 0.72)",
            plot_bgcolor="rgba(0, 0, 0, 0)",
            font=dict(color="#e2e8f0"),
            yaxis=dict(categoryorder="total ascending", title=""),
            xaxis=dict(title="Total Sales", gridcolor="rgba(148, 163, 184, 0.14)"),
            coloraxis_showscale=False,
            margin=dict(l=10, r=20, t=20, b=20),
            height=390,
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No product data matches the selected filter.")

with right_col:
    st.markdown('<div class="section-title">Product Performance Table</div>', unsafe_allow_html=True)
    if not top_df.empty:
        st.dataframe(
            top_df,
            use_container_width=True,
            hide_index=True,
            height=390,
            column_config={
                "stock_code": "Code",
                "description": "Product",
                "total_sales": st.column_config.NumberColumn("Sales", format="%.2f"),
                "units_sold": st.column_config.NumberColumn("Units", format="%.0f"),
                "orders_count": st.column_config.NumberColumn("Orders", format="%d"),
            },
        )

# Clean Data Quality Summary
st.markdown('<div class="section-title">Data Quality Gate</div>', unsafe_allow_html=True)
q_data = None
if api_ok:
    q_resp = requests.get(f"{API_BASE}/quality/latest", timeout=15)
    if q_resp.status_code == 200:
        q_data = q_resp.json()
else:
    q_data = load_fallback_quality()

if q_data:
    qc1, qc2, qc3, qc4 = st.columns(4)
    qc1.metric("Total Ingested Rows", f"{q_data.get('total_rows', 0):,}")
    qc2.metric("Duplicate Rows", f"{q_data.get('duplicate_rows', 0):,}")
    qc3.metric("Cancelled Lines", f"{q_data.get('cancelled_invoice_rows', 0):,}")
    qc4.metric("Invalid Dates", f"{q_data.get('invalid_date_rows', 0):,}")
else:
    st.info("No quality report found yet.")

# AI Ops Copilot Section
st.markdown("---")
st.markdown('<div class="section-title">Ask AI Ops Copilot</div>', unsafe_allow_html=True)

if "messages" not in st.session_state:
    st.session_state.messages = []

user_prompt = st.text_input(
    "Ask about sales KPIs, top products, or data quality:",
    value=quick_q or "",
    placeholder="e.g. What are the top 5 products by sales?",
)

col_btn1, col_btn2 = st.columns([1, 5])
with col_btn1:
    ask_clicked = st.button("Ask Copilot", type="primary", use_container_width=True)
with col_btn2:
    if st.button("Clear History"):
        st.session_state.messages = []
        st.rerun()

active_question = quick_q if quick_q else (user_prompt.strip() if ask_clicked and user_prompt.strip() else None)

from src.agent.sql_agent import run_autonomous_sql_agent

if active_question:
    with st.spinner("Running SQL Agent..."):
        db_file = get_db_path()
        agent_res = None
        if db_file is not None:
            candidate = run_autonomous_sql_agent(
                question=active_question,
                db_path=db_file,
                country=country_param,
                max_retries=2,
            )
            if candidate.get("status") in {"ok", "error"}:
                agent_res = candidate

        if agent_res is not None:
            st.session_state.messages.insert(0, {"question": active_question, "agent": agent_res})
        elif api_ok:
            payload = {"question": active_question, "country": country_param}
            a_resp = requests.post(f"{API_BASE}/assistant/query", json=payload, timeout=30).json()
            st.session_state.messages.insert(0, {"question": active_question, "response": a_resp})
        else:
            a_resp = run_fallback_assistant(active_question, country=country_param)
            st.session_state.messages.insert(0, {"question": active_question, "response": a_resp})

for item in st.session_state.messages:
    with st.container(border=True):
        st.markdown(f"**You:** {item['question']}")
        if "agent" in item:
            ag = item["agent"]
            if ag.get("status") == "error":
                st.warning(ag.get("summary") or ag.get("error"))
                if ag.get("sql"):
                    st.code(ag["sql"], language="sql")
            else:
                tab1, tab2, tab3 = st.tabs(["Executive Summary", "Generated SQL", "Data & Chart"])
                with tab1:
                    st.markdown(ag.get("summary", ""))
                    st.caption(f"Self-healing attempts: {ag.get('attempts', 1)}")
                with tab2:
                    st.code(ag.get("sql", ""), language="sql")
                with tab3:
                    res_df = ag.get("df")
                    if isinstance(res_df, pd.DataFrame) and not res_df.empty:
                        st.dataframe(res_df, use_container_width=True, hide_index=True)
                        num_cols = res_df.select_dtypes(include="number").columns.tolist()
                        cat_cols = [c for c in res_df.columns if c not in num_cols]
                        if cat_cols and num_cols and len(res_df) <= 25:
                            chart_fig = px.bar(
                                res_df,
                                x=num_cols[0],
                                y=cat_cols[0],
                                orientation="h",
                                color=num_cols[0],
                                color_continuous_scale=["#3b82f6", "#6366f1", "#a855f7"],
                            )
                            chart_fig.update_layout(
                                paper_bgcolor="rgba(22, 27, 34, 0.72)",
                                plot_bgcolor="rgba(0, 0, 0, 0)",
                                font=dict(color="#e2e8f0"),
                                height=320,
                                margin=dict(l=10, r=20, t=20, b=20),
                            )
                            st.plotly_chart(chart_fig, use_container_width=True)
                    else:
                        st.info("Query returned no rows.")
        else:
            resp = item["response"]
            if resp.get("status") == "refused":
                st.warning(f"Blocked: {resp.get('reason')}")
            else:
                st.write(resp.get("answer"))