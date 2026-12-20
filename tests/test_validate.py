import json

import pandas as pd
import pytest
from pandera.errors import SchemaError
from pydantic import ValidationError

from pipeline.validate import Order, publish_orders, validate_orders


@pytest.fixture
def order():
    return dict(order_id=1, customer_id=2, amount=57, status="paid", created_at="2026-03-02")


@pytest.mark.parametrize("change", [{"amount": "57"}, {"amount": -1}, {"status": "lost"}])
def test_bad_row(order, change):
    with pytest.raises(ValidationError) as error:
        Order.model_validate(order | change)
    assert error.value.errors()[0]["loc"] == tuple(change)


@pytest.fixture
def snapshot(tmp_path, order):
    pages = []
    for i in [1, 2]:
        path = tmp_path / f"page-{i}.json"
        path.write_text(json.dumps([order | {"order_id": i}]))
        pages.append({"file": path.name, "rows": 1})
    (tmp_path / "manifest.json").write_text(json.dumps({"pages": pages, "rows": 2}))
    return tmp_path


def test_duplicate_across_pages_keeps_previous_parquet(snapshot):
    output = snapshot / "orders.parquet"
    assert publish_orders(snapshot, output) == 2
    assert pd.read_parquet(output)["order_id"].tolist() == [1, 2]
    before = output.read_bytes()

    (snapshot / "page-2.json").write_bytes((snapshot / "page-1.json").read_bytes())
    with pytest.raises(SchemaError, match="order_id"):
        publish_orders(snapshot, output)
    assert output.read_bytes() == before


def test_missing_rows(snapshot):
    (snapshot / "page-2.json").write_text("[]")
    with pytest.raises(ValueError, match="page-2.json"):
        validate_orders(snapshot)
