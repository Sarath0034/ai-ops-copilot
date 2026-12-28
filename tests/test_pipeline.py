import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.analytics.kpis import get_sales_summary, get_top_products
from automation.daily_report import generate_daily_report


def _resolve_db() -> Path:
    if Path("ai_ops.db").exists():
        return Path("ai_ops.db")
    return Path("data/demo_ai_ops.db")


def test_sales_summary_and_top_products():
    db_path = _resolve_db()
    assert db_path.exists()
    summary = get_sales_summary(db_path)
    assert summary["kpis"]["valid_orders"] > 0
    assert summary["kpis"]["gross_valid_sales"] > 0
    top = get_top_products(db_path, limit=5)
    assert len(top) == 5


def test_daily_report_alert_flag(tmp_path: Path):
    result = generate_daily_report(
        db_path=_resolve_db(),
        staged_file=None,
        output_dir=tmp_path,
        quality_dir=tmp_path / "dq",
        return_rate_threshold=0.05,
    )
    assert Path(result["json_report"]).exists()
    assert Path(result["markdown_report"]).exists()
    assert isinstance(result["alert_triggered"], bool)
