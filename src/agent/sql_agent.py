from __future__ import annotations

import json
import os
import re
import sqlite3
from pathlib import Path
from typing import Any

import pandas as pd
from google import genai


FORBIDDEN_SQL = re.compile(
    r"\b(DROP|DELETE|INSERT|UPDATE|ALTER|TRUNCATE|CREATE|REPLACE|ATTACH|DETACH|PRAGMA)\b",
    re.IGNORECASE,
)


def _extract_sql(text: str) -> str:
    cleaned = text.strip()
    fenced = re.search(r"```(?:sql)?\s*([\s\S]*?)```", cleaned, re.IGNORECASE)
    if fenced:
        cleaned = fenced.group(1).strip()
    return cleaned.rstrip(";").strip()


def _is_safe_read_only_sql(sql: str) -> tuple[bool, str]:
    if not sql:
        return False, "Empty SQL query generated."
    if FORBIDDEN_SQL.search(sql):
        return False, "Blocked non-read-only SQL statement."
    if not re.match(r"^(SELECT|WITH)\b", sql.strip(), re.IGNORECASE):
        return False, "Only SELECT or WITH read-only queries are permitted."
    return True, ""


def get_schema_summary(conn: sqlite3.Connection) -> str:
    tables = [
        r[0]
        for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
    ]
    parts: list[str] = []
    for t in tables:
        cols = conn.execute(f"PRAGMA table_info({t})").fetchall()
        col_defs = ", ".join(f"{c[1]} ({c[2] or 'TEXT'})" for c in cols)
        sample = conn.execute(f"SELECT * FROM {t} LIMIT 2").fetchall()
        sample_str = json.dumps([dict(zip([c[1] for c in cols], row)) for row in sample], default=str)
        parts.append(f"Table: {t}\nColumns: {col_defs}\nSample rows: {sample_str}")
    return "\n\n".join(parts)


def run_autonomous_sql_agent(
    question: str,
    db_path: Path,
    country: str | None = None,
    max_retries: int = 2,
) -> dict[str, Any]:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return {
            "status": "fallback",
            "error": "GEMINI_API_KEY not configured; using local SQLite summary.",
            "sql": "",
            "df": pd.DataFrame(),
            "attempts": 0,
            "summary": "",
        }

    client = genai.Client(api_key=api_key)
    model_name = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

    conn = sqlite3.connect(db_path)
    try:
        schema_text = get_schema_summary(conn)
        scope_note = (
            f"Filter results to country = '{country}' (case-insensitive) when relevant."
            if country
            else "No country filter is active; analyze all countries."
        )

        system_instruction = (
            "You are a senior data analyst SQL agent. Given a SQLite schema and a user question, "
            "write a single valid SQLite SELECT/WITH query to answer the question. "
            "Prefer filtering out cancelled or invalid rows (e.g. COALESCE(is_valid_line, 1) = 1) for sales/revenue "
            "unless the user specifically asks about cancellations or returns. "
            "Always include a reasonable LIMIT (e.g. LIMIT 25) for row/product lists. "
            "Return ONLY the SQL query without extra commentary."
        )

        prompt = f"{schema_text}\n\n{scope_note}\n\nQuestion: {question}"
        sql_query = ""
        last_error = ""
        df = pd.DataFrame()
        attempts = 0

        for attempt in range(1, max_retries + 2):
            attempts = attempt
            resp = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config={"system_instruction": system_instruction, "temperature": 0.1},
            )
            sql_query = _extract_sql(resp.text or "")
            safe, reason = _is_safe_read_only_sql(sql_query)
            if not safe:
                last_error = reason
                prompt = (
                    f"{schema_text}\n\nPrevious SQL failed safety check: {reason}\n"
                    f"Previous SQL:\n{sql_query}\n\nFix the query so it is a safe read-only SELECT/WITH query for: {question}"
                )
                continue

            try:
                wrapped = f"SELECT * FROM ({sql_query}) AS subq LIMIT 200"
                df = pd.read_sql_query(wrapped, conn)
                last_error = ""
                break
            except Exception as exc:
                last_error = str(exc)
                prompt = (
                    f"{schema_text}\n\nYour SQLite query failed with error:\n{last_error}\n"
                    f"Failed SQL:\n{sql_query}\n\nFix the SQLite syntax/column names and return ONLY the corrected SQL query for: {question}"
                )

        if last_error:
            return {
                "status": "error",
                "error": last_error,
                "sql": sql_query,
                "df": pd.DataFrame(),
                "attempts": attempts,
                "summary": f"Could not execute a valid query after {attempts} attempt(s): {last_error}",
            }

        preview_csv = df.head(20).to_csv(index=False)
        summary_resp = client.models.generate_content(
            model=model_name,
            contents=(
                f"Question: {question}\n"
                f"SQL Executed: {sql_query}\n"
                f"Result Rows ({len(df)} total, showing up to 20):\n{preview_csv}\n\n"
                "Provide a concise, executive business summary (3-5 bullet points) with exact numbers and one actionable insight."
            ),
            config={"temperature": 0.2},
        )
        summary_text = (summary_resp.text or "").strip()

        return {
            "status": "ok",
            "sql": sql_query,
            "df": df,
            "attempts": attempts,
            "summary": summary_text,
            "error": "",
        }
    finally:
        conn.close()
