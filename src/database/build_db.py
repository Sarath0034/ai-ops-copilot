import argparse
import sqlite3
from pathlib import Path
import pandas as pd


def build_database(staged_path: Path, db_path: Path) -> dict:
    if not staged_path.exists():
        raise FileNotFoundError(f"Staged file not found: {staged_path}")

    df = pd.read_parquet(staged_path) if staged_path.suffix.lower() == ".parquet" else pd.read_csv(staged_path)

    df = df.rename(columns={
        "Invoice": "invoice",
        "StockCode": "stock_code",
        "Description": "description",
        "Quantity": "quantity",
        "InvoiceDate": "invoice_date",
        "Price": "unit_price",
        "Customer ID": "customer_id",
        "Country": "country",
    })

    df["invoice"] = df["invoice"].astype(str).str.strip()
    df["stock_code"] = df["stock_code"].astype(str).str.strip()
    df["description"] = df["description"].fillna("UNKNOWN").astype(str).str.strip()
    df["country"] = df["country"].fillna("UNKNOWN").astype(str).str.strip()
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce")
    df["invoice_date"] = pd.to_datetime(df["invoice_date"], errors="coerce").dt.strftime("%Y-%m-%d %H:%M:%S")
    df["is_cancelled"] = df["invoice"].str.startswith("C", na=False).astype(int)
    df["is_valid_line"] = (
        df["invoice_date"].notna()
        & df["quantity"].notna()
        & df["unit_price"].notna()
        & (df["is_cancelled"] == 0)
        & (df["quantity"] > 0)
        & (df["unit_price"] > 0)
    ).astype(int)
    df["line_total"] = (df["quantity"] * df["unit_price"]).round(2)

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.executescript("""
    DROP TABLE IF EXISTS retail_transactions;
    CREATE TABLE retail_transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        invoice TEXT NOT NULL,
        stock_code TEXT NOT NULL,
        description TEXT NOT NULL,
        quantity REAL,
        invoice_date TEXT,
        unit_price REAL,
        customer_id TEXT,
        country TEXT NOT NULL,
        is_cancelled INTEGER NOT NULL,
        is_valid_line INTEGER NOT NULL,
        line_total REAL
    );

    CREATE INDEX idx_tx_invoice ON retail_transactions(invoice);
    CREATE INDEX idx_tx_date ON retail_transactions(invoice_date);
    CREATE INDEX idx_tx_country ON retail_transactions(country);
    CREATE INDEX idx_tx_valid ON retail_transactions(is_valid_line, is_cancelled);
    """)

    df.to_sql("retail_transactions", conn, if_exists="append", index=False)
    conn.commit()

    total_loaded = cursor.execute("SELECT COUNT(*) FROM retail_transactions").fetchone()[0]
    valid_loaded = cursor.execute("SELECT COUNT(*) FROM retail_transactions WHERE is_valid_line = 1").fetchone()[0]
    conn.close()

    return {
        "database": str(db_path),
        "rows_loaded": int(total_loaded),
        "valid_sales_rows": int(valid_loaded),
    }


def main():
    parser = argparse.ArgumentParser(description="Build SQLite database from staged retail data")
    parser.add_argument("--input", required=True, help="Path to staged parquet or csv")
    parser.add_argument("--db", default="ai_ops.db", help="Output SQLite database path")
    args = parser.parse_args()

    result = build_database(Path(args.input), Path(args.db))
    print(result)


if __name__ == "__main__":
    main()
