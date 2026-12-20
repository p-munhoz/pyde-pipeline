import argparse
from datetime import date
from pathlib import Path

import httpx

from pipeline.extract import land_orders
from pipeline.validate import publish_orders


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract and validate the demo shop's orders.")
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--ingest-date", type=date.fromisoformat, default=date.today())
    args = parser.parse_args()

    with httpx.Client(base_url="http://127.0.0.1:8000", timeout=5.0) as client:
        folder = land_orders(client, args.data_dir / "raw", args.ingest_date)

    output = args.data_dir / "validated" / "orders" / folder.name / "orders.parquet"
    print(f"Published {publish_orders(folder, output)} rows to {output}")
