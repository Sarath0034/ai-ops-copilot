import argparse
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd


def ingest_file(source_path: Path, output_dir: Path) -> dict:
    if not source_path.exists():
        raise FileNotFoundError(f"Source file not found: {source_path}")

    run_id = str(uuid.uuid4())[:8]
    started_at = datetime.now(timezone.utc).isoformat()

    suffix = source_path.suffix.lower()
    if suffix == ".csv":
        df = pd.read_csv(source_path)
    elif suffix in {".xlsx", ".xls"}:
        df = pd.read_excel(source_path)
    else:
        raise ValueError(f"Unsupported file format: {suffix}")

    output_dir.mkdir(parents=True, exist_ok=True)
    staged_file = output_dir / f"ingested_{run_id}.parquet"
    df.to_parquet(staged_file, index=False)

    finished_at = datetime.now(timezone.utc).isoformat()
    return {
        "run_id": run_id,
        "status": "success",
        "source": str(source_path),
        "staged_file": str(staged_file),
        "rows_read": int(len(df)),
        "columns": list(df.columns),
        "started_at": started_at,
        "finished_at": finished_at,
    }


def main():
    parser = argparse.ArgumentParser(description="Ingest raw retail dataset")
    parser.add_argument("--source", required=True, help="Path to input CSV or Excel file")
    parser.add_argument("--out", default="data/processed", help="Output directory")
    args = parser.parse_args()

    result = ingest_file(Path(args.source), Path(args.out))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
