import json
from datetime import date
from pathlib import Path
from tempfile import mkdtemp

import httpx

from pipeline.http import iter_pages


def land_orders(client: httpx.Client, raw_dir: Path, ingest_date: date) -> Path:
    """Publish a complete set of order arrays for one ingest date."""
    target = raw_dir / "orders" / f"ingest_date={ingest_date.isoformat()}"
    target.mkdir(parents=True, exist_ok=True)
    run = Path(mkdtemp(prefix="run-", dir=target))

    pages = []
    for number, rows in enumerate(iter_pages(client, "/orders"), start=1):
        page = run / f"page-{number:04d}.json"
        page.write_text(json.dumps(rows), encoding="utf-8")
        pages.append({"file": f"{run.name}/{page.name}", "rows": len(rows)})

    # Readers open this one file once. Older pages remain readable after the swap.
    manifest = {"pages": pages, "rows": sum(p["rows"] for p in pages)}
    pending = run / "manifest.tmp"
    pending.write_text(json.dumps(manifest), encoding="utf-8")
    pending.replace(target / "manifest.json")
    return target


if __name__ == "__main__":
    with httpx.Client(base_url="http://127.0.0.1:8000", timeout=httpx.Timeout(5.0)) as client:
        folder = land_orders(client, Path("data/raw"), date.today())
    print("landed in", folder)
