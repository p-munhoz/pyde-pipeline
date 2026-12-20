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

## Article 7 · Install the command

Keep the fake API running in the first terminal. From the repository root, try the command, then build a wheel and install it into a fresh environment outside the repository.

```sh
uv run --locked load-orders --ingest-date 2026-10-26
uv build --wheel
demo=$(mktemp -d)
uv venv --python 3.12 "$demo/.venv"
uv pip install --python "$demo/.venv/bin/python" dist/pipeline-0.1.0-py3-none-any.whl
cd "$demo"
.venv/bin/load-orders --data-dir output --ingest-date 2026-10-26
```

The ingest date labels the local snapshot. It does not filter orders by creation date. This is a local teaching package. The fake server stays in the source repository and the wheel contains the client. The wheel declares dependency ranges. Use `uv sync --locked` in the repository to reproduce the project's exact resolution.

## Branches

- [article-04](https://github.com/p-munhoz/pyde-pipeline/tree/article-04) · extract
- [article-05](https://github.com/p-munhoz/pyde-pipeline/tree/article-05) · validate
- [article-06](https://github.com/p-munhoz/pyde-pipeline/tree/article-06) · test
- [article-07](https://github.com/p-munhoz/pyde-pipeline/tree/article-07) · package
