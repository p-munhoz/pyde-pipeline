import random
import time
from collections.abc import Callable, Iterator

import httpx

RETRYABLE_STATUS = {429, 500, 502, 503, 504}


def get_json(
    client: httpx.Client,
    path: str,
    params: dict | None = None,
    *,
    max_attempts: int = 5,
    base_delay: float = 0.5,
    max_delay: float = 30.0,
    sleep: Callable[[float], None] = time.sleep,
) -> dict:
    """GET a JSON document, retrying what is worth retrying and nothing else."""
    for attempt in range(1, max_attempts + 1):
        try:
            response = client.get(path, params=params)
        except (httpx.TimeoutException, httpx.TransportError) as err:
            reason, retry_after = type(err).__name__, None
        else:
            if response.status_code not in RETRYABLE_STATUS:
                response.raise_for_status()  # a 404 or 401 will not get better by waiting
                return response.json()
            reason, retry_after = f"HTTP {response.status_code}", response.headers.get("Retry-After")

        if attempt == max_attempts:
            raise RuntimeError(f"GET {path} failed after {max_attempts} attempts (last: {reason})")

        if retry_after is not None:
            delay = float(retry_after)  # the server said how long, believe it
        else:
            delay = random.uniform(0, min(max_delay, base_delay * 2**(attempt - 1)))  # full jitter
        print(f"attempt {attempt} failed ({reason}), waiting {delay:.1f}s")
        sleep(delay)


def iter_pages(client: httpx.Client, path: str, *, limit: int = 20, **retry_options) -> Iterator[list[dict]]:
    """Follow next_cursor until the API says there is no more."""
    cursor = 0
    while cursor is not None:
        body = get_json(client, path, {"cursor": cursor, "limit": limit}, **retry_options)
        yield body["data"]
        cursor = body["next_cursor"]
