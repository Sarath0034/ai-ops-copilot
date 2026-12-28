import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.analytics.kpis import get_sales_summary
from src.quality.validate import run_validation

load_dotenv()


def generate_daily_report(
    db_path: Path,
    staged_file: Path | None,
    output_dir: Path,
    quality_dir: Path,
    return_rate_threshold: float,
) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)
    quality_result = None
    if staged_file and staged_file.exists():
        quality_result = run_validation(staged_file, quality_dir)

    summary = get_sales_summary(db_path)
    kpis = summary["kpis"]
    rate = float(kpis["cancellation_order_rate"])
    alert_triggered = rate > return_rate_threshold

    now_utc = datetime.now(timezone.utc)
    stamp = now_utc.strftime("%Y%m%d_%H%M%S")

    payload = {
        "generated_at": now_utc.isoformat(),
        "database": str(db_path),
        "threshold_return_rate": return_rate_threshold,
        "alert_triggered": alert_triggered,
        "alert_message": (
            f"ALERT: Cancellation/return order rate ({rate:.2%}) exceeded threshold ({return_rate_threshold:.2%})."
            if alert_triggered
            else f"OK: Cancellation/return order rate ({rate:.2%}) is within threshold ({return_rate_threshold:.2%})."
        ),
        "kpis": kpis,
        "coverage": summary["coverage"],
        "latest_quality_report": quality_result["report_path"] if quality_result else None,
    }

    json_path = output_dir / f"daily_ops_report_{stamp}.json"
    md_path = output_dir / f"daily_ops_report_{stamp}.md"

    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    md_lines = [
        f"# AI Ops Daily Report ({now_utc.strftime('%Y-%m-%d %H:%M UTC')})",
        "",
        f"**Status:** {payload['alert_message']}",
        f"**Data Coverage:** {summary['coverage']['min_date']} to {summary['coverage']['max_date']}",
        "",
        "## Key Metrics",
        f"- **Gross Valid Sales:** {kpis['gross_valid_sales']:,.2f}",
        f"- **Net After Credits:** {kpis['net_after_credits']:,.2f}",
        f"- **Valid Orders:** {kpis['valid_orders']:,}",
        f"- **Average Order Value (AOV):** {kpis['avg_order_value']:,.2f}",
        f"- **Cancellation Order Rate:** {rate:.2%} (Threshold: {return_rate_threshold:.2%})",
    ]
    md_path.write_text("\n".join(md_lines), encoding="utf-8")

    return {
        "json_report": str(json_path),
        "markdown_report": str(md_path),
        "alert_triggered": alert_triggered,
        "summary": payload,
    }


def main():
    parser = argparse.ArgumentParser(description="Generate daily AI Ops summary and threshold alert")
    parser.add_argument("--db", default="ai_ops.db", help="Path to SQLite database")
    parser.add_argument("--staged", default=None, help="Optional staged parquet/csv to re-validate")
    parser.add_argument("--out", default="reports/generated", help="Output folder for generated reports")
    parser.add_argument("--quality-out", default="reports/data_quality", help="Quality report folder")
    args = parser.parse_args()

    threshold = float(os.getenv("ALERT_THRESHOLD_RETURN_RATE", "0.08"))
    staged_path = Path(args.staged) if args.staged else None
    result = generate_daily_report(
        db_path=Path(args.db),
        staged_file=staged_path,
        output_dir=Path(args.out),
        quality_dir=Path(args.quality_out),
        return_rate_threshold=threshold,
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
