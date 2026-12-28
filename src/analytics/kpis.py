import sqlite3
from pathlib import Path
import pandas as pd


def get_sales_summary(db_path: Path, start_date: str | None = None, end_date: str | None = None, country: str | None = None) -> dict:
    conn = sqlite3.connect(db_path)
    filters = ["1=1"]
    params: list = []

    if start_date:
        filters.append("invoice_date >= ?")
        params.append(start_date)
    if end_date:
        filters.append("invoice_date <= ?")
        params.append(end_date)
    if country and country.upper() != "ALL":
        filters.append("UPPER(country) = UPPER(?)")
        params.append(country)

    where_sql = " AND ".join(filters)

    query = f"""
    SELECT
        SUM(CASE WHEN is_valid_line = 1 THEN line_total ELSE 0 END) AS gross_valid_sales,
        SUM(CASE WHEN is_cancelled = 1 THEN line_total ELSE 0 END) AS cancelled_credit_value,
        SUM(CASE WHEN is_valid_line = 1 OR is_cancelled = 1 THEN line_total ELSE 0 END) AS net_after_credits,
        COUNT(DISTINCT CASE WHEN is_valid_line = 1 THEN invoice END) AS valid_orders,
        COUNT(DISTINCT CASE WHEN is_cancelled = 1 THEN invoice END) AS cancelled_orders,
        COUNT(DISTINCT invoice) AS total_distinct_invoices,
        MIN(invoice_date) AS min_date,
        MAX(invoice_date) AS max_date
    FROM retail_transactions
    WHERE {where_sql};
    """

    row = pd.read_sql_query(query, conn, params=params).iloc[0].to_dict()
    conn.close()

    valid_orders = int(row["valid_orders"] or 0)
    total_invoices = int(row["total_distinct_invoices"] or 0)
    cancelled_orders = int(row["cancelled_orders"] or 0)
    gross_sales = round(float(row["gross_valid_sales"] or 0.0), 2)
    net_sales = round(float(row["net_after_credits"] or 0.0), 2)
    aov = round(gross_sales / valid_orders, 2) if valid_orders > 0 else 0.0
    cancellation_order_rate = round(cancelled_orders / total_invoices, 4) if total_invoices > 0 else 0.0

    return {
        "metric_definitions": {
            "gross_valid_sales": "SUM(quantity * unit_price) for non-cancelled rows with quantity > 0 and unit_price > 0",
            "net_after_credits": "SUM(quantity * unit_price) across valid sales rows and cancelled/credit rows",
            "valid_orders": "COUNT(DISTINCT invoice) for valid sales rows",
            "aov": "gross_valid_sales / valid_orders",
            "cancellation_order_rate": "cancelled_orders / total_distinct_invoices",
        },
        "filters": {"start_date": start_date, "end_date": end_date, "country": country or "ALL"},
        "coverage": {"min_date": row["min_date"], "max_date": row["max_date"]},
        "kpis": {
            "gross_valid_sales": gross_sales,
            "cancelled_credit_value": round(float(row["cancelled_credit_value"] or 0.0), 2),
            "net_after_credits": net_sales,
            "valid_orders": valid_orders,
            "cancelled_orders": cancelled_orders,
            "avg_order_value": aov,
            "cancellation_order_rate": cancellation_order_rate,
        },
    }


def get_top_products(db_path: Path, limit: int = 10, country: str | None = None) -> list[dict]:
    safe_limit = max(1, min(int(limit), 50))
    conn = sqlite3.connect(db_path)
    params: list = []
    country_clause = ""
    if country and country.upper() != "ALL":
        country_clause = " AND UPPER(country) = UPPER(?)"
        params.append(country)
    params.append(safe_limit)

    query = f"""
    SELECT
        stock_code,
        description,
        ROUND(SUM(line_total), 2) AS total_sales,
        ROUND(SUM(quantity), 0) AS units_sold,
        COUNT(DISTINCT invoice) AS orders_count
    FROM retail_transactions
    WHERE is_valid_line = 1 {country_clause}
    GROUP BY stock_code, description
    ORDER BY total_sales DESC
    LIMIT ?;
    """
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df.to_dict(orient="records")
