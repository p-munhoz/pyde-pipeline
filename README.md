# pyde-pipeline

A small orders pipeline for the [Python for data engineers series](https://blog.pmunhoz.com/series/python-for-data-engineers/). Each article has a branch. Start here with Python 3.11+ and uv.

## Article 4 · Calling an API without breaking it

From the repository root, start the local orders service in one terminal.

```sh
uv sync --locked
uv run python fake_api/server.py
```

In another terminal, run the extraction twice. The service returns 95 orders in five pages. It simulates rate limiting on every fourth request and an outage on every seventh, with rate limiting taking precedence.

```sh
uv run python -m pipeline.extract
uv run python -m pipeline.extract
uv run python -m unittest discover -s tests
```

Read `data/raw/orders/ingest_date=YYYY-MM-DD/manifest.json` once and follow its relative page paths. Each page contains the decoded order array. The extractor publishes a new manifest by renaming a file on the same local filesystem after the final page. If a rerun fails, the last complete snapshot stays readable. With concurrent writers the last successful rename wins.

Old and interrupted runs consume disk space. Only remove them once no reader needs their pages. A recursive file scan would mix snapshots. The offline test simulates a failed rerun and a subsequent shorter load.

## Article 5 · Validate the snapshot

After extraction, run `uv run python -m pipeline.validate` on the same day. Pydantic checks each order. Pandera checks the assembled table for duplicate IDs. A failure leaves the last published Parquet file intact. A successful run publishes 95 rows to `data/validated/orders/ingest_date=YYYY-MM-DD/orders.parquet`.

## Article 6 · Test the pipeline

Run `uv run --locked pytest -q`. No API server is needed. The tests inject an HTTP transport and record delays without waiting. They use real temporary files for reruns, cross-page validation and Parquet round trips. GitHub Actions runs the suite on pushes and pull requests.
