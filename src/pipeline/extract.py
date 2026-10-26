import json
import os
from datetime import date
from pathlib import Path

import httpx

from pipeline.http import iter_pages


def write_json_atomic(path: Path, document: object) -> None:
    """Write to a temporary file, then rename: readers never see half a file."""
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(document))
    os.replace(tmp, path)


def land_orders(client: httpx.Client, raw_dir: Path, ingest_date: date) -> Path:
    """Land the raw pages of the orders API, untouched, in one folder per ingest date."""
    target = raw_dir / "orders" / f"ingest_date={ingest_date.isoformat()}"
    target.mkdir(parents=True, exist_ok=True)

    pages = []
    for number, rows in enumerate(iter_pages(client, "/orders"), start=1):
        name = f"page-{number:04d}.json"
        write_json_atomic(target / name, rows)
        pages.append({"file": name, "rows": len(rows)})

    # The manifest is written last: a folder without one is an unfinished run.
    write_json_atomic(target / "manifest.json", {"pages": pages, "rows": sum(p["rows"] for p in pages)})
    return target


if __name__ == "__main__":
    with httpx.Client(base_url="http://127.0.0.1:8000", timeout=httpx.Timeout(5.0)) as client:
        folder = land_orders(client, Path("data/raw"), date.today())
    print("landed in", folder)
