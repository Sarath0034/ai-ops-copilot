import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd


def run_validation(input_path: Path, report_dir: Path) -> dict:
    if not input_path.exists():
        raise FileNotFoundError(f"Staged file not found: {input_path}")

    if input_path.suffix.lower() == ".parquet":
        df = pd.read_parquet(input_path)
    else:
        df = pd.read_csv(input_path)

    total_rows = int(len(df))
    null_counts = {col: int(df[col].isna().sum()) for col in df.columns}
    duplicate_rows = int(df.duplicated().sum())

    invoice_str = df["Invoice"].astype(str).str.strip()
    cancelled_rows = int(invoice_str.str.startswith("C", na=False).sum())

    qty = pd.to_numeric(df["Quantity"], errors="coerce")
    price = pd.to_numeric(df["Price"], errors="coerce")
    invalid_qty = int((qty.isna() | (qty <= 0)).sum())
    invalid_price = int((price.isna() | (price < 0)).sum())

    parsed_dates = pd.to_datetime(df["InvoiceDate"], errors="coerce")
    invalid_dates = int(parsed_dates.isna().sum())

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_file": str(input_path),
        "total_rows": total_rows,
        "duplicate_rows": duplicate_rows,
        "cancelled_invoice_rows": cancelled_rows,
        "non_positive_or_invalid_quantity_rows": invalid_qty,
        "negative_or_invalid_price_rows": invalid_price,
        "invalid_date_rows": invalid_dates,
        "null_counts": null_counts,
    }

    report_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    report_path = report_dir / f"quality_report_{stamp}.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    return {"report_path": str(report_path), "summary": report}


def main():
    parser = argparse.ArgumentParser(description="Validate ingested retail dataset")
    parser.add_argument("--input", required=True, help="Path to staged parquet or csv file")
    parser.add_argument("--out", default="reports/data_quality", help="Quality report folder")
    args = parser.parse_args()

    result = run_validation(Path(args.input), Path(args.out))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
