import json
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Literal

import pandas as pd
import pandera.pandas as pa
from pydantic import BaseModel, ConfigDict, Field


class Order(BaseModel):
    model_config = ConfigDict(extra="forbid")

    order_id: int = Field(strict=True, gt=0)
    customer_id: int = Field(strict=True, gt=0)
    amount: int = Field(strict=True, ge=0)
    status: Literal["paid", "refunded", "pending"]
    created_at: date


ORDERS = pa.DataFrameSchema(
    {
        "order_id": pa.Column(int, unique=True),
        "customer_id": pa.Column(int),
        "amount": pa.Column(int),
        "status": pa.Column(str),
        "created_at": pa.Column(pa.DateTime),
    },
    strict=True,
)


def validate_orders(folder: Path) -> pd.DataFrame:
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    records = []
    for page in manifest["pages"]:
        rows = json.loads((folder / page["file"]).read_text(encoding="utf-8"))
        if len(rows) != page["rows"]:
            raise ValueError(f"Unexpected row count in {page['file']}")
        records.extend(Order.model_validate(row).model_dump() for row in rows)

    if not records or len(records) != manifest["rows"]:
        raise ValueError("Expected a non-empty snapshot matching the manifest")
    frame = pd.DataFrame(records)
    frame["created_at"] = frame["created_at"].astype("datetime64[ns]")
    return ORDERS.validate(frame)


def publish_orders(folder: Path, output: Path) -> int:
    frame = validate_orders(folder)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        pending = Path(tmp) / output.name
        frame.to_parquet(pending, index=False)
        pending.replace(output)
    return len(frame)


if __name__ == "__main__":
    partition = f"ingest_date={date.today().isoformat()}"
    source = Path("data/raw/orders") / partition
    output = Path("data/validated/orders") / partition / "orders.parquet"
    print(f"Published {publish_orders(source, output)} rows to {output}")
