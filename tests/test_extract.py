import json
import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx

from pipeline.extract import land_orders


def read_ids(folder):
    manifest = json.loads((folder / "manifest.json").read_text())
    return [
        row["order_id"]
        for page in manifest["pages"]
        for row in json.loads((folder / page["file"]).read_text())
    ]


class LandingTest(unittest.TestCase):
    def test_interrupted_rerun_keeps_the_last_complete_snapshot(self):
        day = date(2026, 10, 26)
        replies = iter([
            (200, {"data": [{"order_id": 1}], "next_cursor": "next"}),
            (200, {"data": [{"order_id": 2}], "next_cursor": None}),
            (200, {"data": [{"order_id": 3}], "next_cursor": "next"}),
            (401, {"error": "expired"}),
            (200, {"data": [{"order_id": 4}], "next_cursor": None}),
        ])

        def respond(request):
            status, body = next(replies)
            return httpx.Response(status, json=body)

        with TemporaryDirectory() as tmp, httpx.Client(
            base_url="https://shop.test", transport=httpx.MockTransport(respond)
        ) as client:
            folder = land_orders(client, Path(tmp), day)
            previous = (folder / "manifest.json").read_bytes()
            self.assertEqual(read_ids(folder), [1, 2])

            with self.assertRaises(httpx.HTTPStatusError):
                land_orders(client, Path(tmp), day)

            self.assertEqual((folder / "manifest.json").read_bytes(), previous)
            self.assertEqual(read_ids(folder), [1, 2])
            land_orders(client, Path(tmp), day)
            self.assertEqual(read_ids(folder), [4])
