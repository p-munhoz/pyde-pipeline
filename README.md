# pyde-pipeline

Companion project of the "Python for data engineers" series on blog.pmunhoz.com. One branch per article.

## article-04: calling an API without breaking it

```sh
uv sync
uv run python fake_api/server.py          # terminal 1: an orders API that returns 429 and 503 on purpose
uv run python -m pipeline.extract         # terminal 2: lands the raw pages in data/raw/
```

- `fake_api/server.py`: 95 orders, cursor pagination, a 429 every 4th request and a 503 every 7th (`--rate-limit-every`, `--error-every`).
- `src/pipeline/http.py`: `get_json` (retries with backoff and jitter, honours `Retry-After`) and `iter_pages`.
- `src/pipeline/extract.py`: lands the raw pages under `data/raw/orders/ingest_date=YYYY-MM-DD/`, with a manifest written last.
