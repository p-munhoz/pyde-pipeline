"""A small orders API that misbehaves on purpose, so retries have something to do.

    uv run python fake_api/server.py [--port 8000] [--rate-limit-every 4] [--error-every 7]

The behaviour depends only on the request counter, so every run fails at the same moments.
"""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from itertools import count
from urllib.parse import parse_qs, urlparse

ORDERS = [
    {
        "order_id": n,
        "customer_id": 1 + n % 6,
        "amount": 20 + (n * 37) % 280,
        "status": ["paid", "paid", "paid", "refunded", "pending"][n % 5],
        "created_at": f"2026-03-{1 + n % 28:02d}",
    }
    for n in range(1, 96)
]

requests_seen = count(1)


def make_handler(rate_limit_every: int, error_every: int):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            n = next(requests_seen)
            url = urlparse(self.path)
            if url.path != "/orders":
                return self.reply(404, {"error": "not found"})
            if n % rate_limit_every == 0:
                return self.reply(429, {"error": "slow down"}, {"Retry-After": "1"})
            if n % error_every == 0:
                return self.reply(503, {"error": "temporarily unavailable"})

            query = parse_qs(url.query)
            start = int(query.get("cursor", ["0"])[0])
            limit = min(int(query.get("limit", ["20"])[0]), 50)
            page = ORDERS[start : start + limit]
            next_cursor = start + limit if start + limit < len(ORDERS) else None
            self.reply(200, {"data": page, "next_cursor": next_cursor})

        def reply(self, status, body, headers=None):
            payload = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            for key, value in (headers or {}).items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, format, *args):
            print(f"{self.path} -> {args[1]}")

    return Handler


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--rate-limit-every", type=int, default=4)
    parser.add_argument("--error-every", type=int, default=7)
    args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(args.rate_limit_every, args.error_every))
    print(f"fake orders API on http://127.0.0.1:{args.port}")
    server.serve_forever()
