import pandas as pd
import plotly.express as px
import requests
import streamlit as st

API_BASE = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="AI Ops Copilot",
    layout="wide",
    initial_sidebar_state="expanded",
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

# Backend health check
try:
    health = requests.get(f"{API_BASE}/health", timeout=5).json()
    api_ok = True
    db_ok = bool(health.get("database_exists"))
except Exception:
    api_ok = False
    db_ok = False

if not api_ok:
    st.error("Backend API is offline. Start uvicorn in your first terminal.")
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
    st.success("API Online" if api_ok else "API Offline")
    st.success("Database Connected" if db_ok else "Database Missing")

country_param = country_filter.strip() if country_filter.strip() else None

# Fetch KPI data
params = {"country": country_param} if country_param else {}
sales_resp = requests.get(f"{API_BASE}/metrics/sales", params=params, timeout=15).json()
kpis = sales_resp["kpis"]
cov = sales_resp["coverage"]

# Hero Header
st.markdown(f"""
<div class="hero-banner">
    <div class="hero-badge">Executive Operations Dashboard</div>
    <h1 class="hero-title">AI Ops Copilot</h1>
    <p class="hero-sub">
        <strong>Coverage:</strong> {cov['min_date']} to {cov['max_date']} &nbsp;|&nbsp;
        <strong>Scope:</strong> {sales_resp['filters']['country']}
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
top_resp = requests.get(f"{API_BASE}/metrics/products/top", params=top_params, timeout=15).json()
top_df = pd.DataFrame(top_resp["top_products"])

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
q_resp = requests.get(f"{API_BASE}/quality/latest", timeout=15)
if q_resp.status_code == 200:
    q_data = q_resp.json()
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

if active_question:
    with st.spinner("Loading..."):
        payload = {"question": active_question, "country": country_param}
        a_resp = requests.post(f"{API_BASE}/assistant/query", json=payload, timeout=30).json()
        st.session_state.messages.insert(0, {"question": active_question, "response": a_resp})

for item in st.session_state.messages:
    resp = item["response"]
    with st.container(border=True):
        st.markdown(f"**You:** {item['question']}")
        if resp.get("status") == "refused":
            st.warning(f"Blocked: {resp.get('reason')}")
        else:
            st.write(resp.get("answer"))

import sqlite3
from pathlib import Path
from src.analytics.kpis import get_sales_summary, get_top_products

def get_db_path() -> Path:
    for candidate in [Path("ai_ops.db"), Path("data/demo_ai_ops.db")]:
        if candidate.exists():
            return candidate
    raise FileNotFoundError("No SQLite database found (ai_ops.db or data/demo_ai_ops.db)")

def load_fallback_data(limit: int = 10):
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)
    try:
        summary = get_sales_summary(conn)
        top_products = get_top_products(conn, limit=limit)
        return summary, top_products
    finally:
        conn.close()
