import httpx
import pytest

from pipeline.http import get_json, iter_pages


def test_retry_keeps_cursor_and_respects_retry_after():
    seen, delays = [], []
    replies = iter([
        httpx.Response(200, json={"data": [1], "next_cursor": "page+B"}),
        httpx.Response(429, headers={"Retry-After": "2"}),
        httpx.Response(200, json={"data": [2], "next_cursor": None}),
    ])

    def respond(request):
        seen.append(request.url.params["cursor"])
        return next(replies)

    with httpx.Client(base_url="https://shop.test", transport=httpx.MockTransport(respond)) as client:
        pages = list(iter_pages(client, "/orders", sleep=delays.append))

    assert seen == ["0", "page+B", "page+B"]
    assert delays == [2.0]
    assert pages == [[1], [2]]


@pytest.mark.parametrize("status", [401, 404])
def test_permanent_error_fails_without_sleeping(status):
    transport = httpx.MockTransport(lambda request: httpx.Response(status))
    with httpx.Client(transport=transport) as client, pytest.raises(httpx.HTTPStatusError):
        get_json(client, "https://shop.test/orders", sleep=lambda _: pytest.fail("unexpected retry"))


def test_outage_stops_at_attempt_limit():
    delays = []
    transport = httpx.MockTransport(lambda request: httpx.Response(503))
    with httpx.Client(transport=transport) as client, pytest.raises(RuntimeError, match="3 attempts"):
        get_json(client, "https://shop.test/orders", max_attempts=3, sleep=delays.append)
    assert len(delays) == 2
    assert 0 <= delays[0] <= 0.5
    assert 0 <= delays[1] <= 1
