import json
import os
import re
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from google import genai

from src.analytics.kpis import get_sales_summary, get_top_products

load_dotenv()

DB_PATH = Path(os.getenv("DATABASE_URL", "sqlite:///./ai_ops.db").replace("sqlite:///./", ""))
QUALITY_DIR = Path("reports/data_quality")
LLM_API_KEY = os.getenv("LLM_API_KEY", "").strip()
LLM_MODEL = os.getenv("LLM_MODEL", "gemini-3.5-flash-lite").strip()

app = FastAPI(title="AI Ops Copilot API", version="0.1.0")


class AssistantRequest(BaseModel):
    question: str
    country: str | None = None


def get_latest_quality_report() -> dict:
    if not QUALITY_DIR.exists():
        raise FileNotFoundError("Data quality report directory not found.")
    reports = sorted(QUALITY_DIR.glob("quality_report_*.json"))
    if not reports:
        raise FileNotFoundError("No data quality reports generated yet.")
    return json.loads(reports[-1].read_text(encoding="utf-8"))


def format_fallback_answer(tool_name: str, evidence: dict | list[dict], limit: int = 5) -> str:
    if tool_name == "get_top_products":
        rows = evidence[:limit]
        lines = [f"Top {len(rows)} products by sales:"]
        for idx, item in enumerate(rows, start=1):
            lines.append(
                f"{idx}. {item['description']} ({item['stock_code']}) - "
                f"Sales: {item['total_sales']:,.2f}, Units: {int(item['units_sold']):,}, Orders: {int(item['orders_count']):,}"
            )
        return "\n".join(lines)

    if tool_name == "get_latest_quality_report":
        return (
            f"Latest quality check: {evidence.get('total_rows', 0):,} total rows, "
            f"{evidence.get('duplicate_rows', 0):,} duplicates, "
            f"{evidence.get('cancelled_invoice_rows', 0):,} cancelled lines, "
            f"{evidence.get('invalid_date_rows', 0):,} invalid dates."
        )

    kpis = evidence.get("kpis", {})
    return (
        f"Gross Valid Sales: {kpis.get('gross_valid_sales', 0):,.2f} | "
        f"Valid Orders: {kpis.get('valid_orders', 0):,} | "
        f"AOV: {kpis.get('avg_order_value', 0):,.2f} | "
        f"Cancellation Order Rate: {kpis.get('cancellation_order_rate', 0) * 100:.2f}%."
    )


@app.get("/health")
def health():
    return {"status": "ok", "database_exists": DB_PATH.exists()}


@app.get("/metrics/sales")
def sales_metrics(
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    country: str | None = Query(default=None),
):
    return get_sales_summary(DB_PATH, start_date=start_date, end_date=end_date, country=country)


@app.get("/metrics/products/top")
def top_products(limit: int = Query(default=10, ge=1, le=50), country: str | None = Query(default=None)):
    return {"country": country or "ALL", "top_products": get_top_products(DB_PATH, limit=limit, country=country)}


@app.get("/quality/latest")
def latest_quality():
    try:
        return get_latest_quality_report()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.post("/assistant/query")
def assistant_query(req: AssistantRequest):
    q_lower = req.question.lower()
    blocked_terms = ["delete", "drop", "update", "insert", "refund", "alter", "truncate", "customer email", "phone", "address"]
    if any(term in q_lower for term in blocked_terms):
        return {
            "status": "refused",
            "reason": "Request is outside read-only analytics scope or involves write actions / personal data.",
            "tool_used": None,
        }

    num_match = re.search(r"\btop\s+(\d+)\b", q_lower)
    requested_limit = max(1, min(int(num_match.group(1)), 20)) if num_match else 5

    if "top" in q_lower and ("product" in q_lower or "item" in q_lower):
        tool_name = "get_top_products"
        evidence = get_top_products(DB_PATH, limit=requested_limit, country=req.country)
    elif "quality" in q_lower or "null" in q_lower or "duplicate" in q_lower or "invalid" in q_lower:
        tool_name = "get_latest_quality_report"
        evidence = get_latest_quality_report()
    else:
        tool_name = "get_sales_summary"
        evidence = get_sales_summary(DB_PATH, country=req.country)

    if LLM_API_KEY:
        client = genai.Client(api_key=LLM_API_KEY)
        prompt = (
            "Answer the user's retail operations question concisely using ONLY the provided JSON evidence. "
            "State exact numbers and filters, and do not invent figures.\n"
            f"Question: {req.question}\n"
            f"Tool Used: {tool_name}\n"
            f"Evidence: {json.dumps(evidence)}"
        )
        answer = client.models.generate_content(model=LLM_MODEL, contents=prompt).text.strip()
    else:
        answer = format_fallback_answer(tool_name, evidence, limit=requested_limit)

    return {
        "status": "ok",
        "question": req.question,
        "tool_used": tool_name,
        "answer": answer,
        "evidence": evidence,
    }
