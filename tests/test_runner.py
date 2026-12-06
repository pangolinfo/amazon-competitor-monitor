import json
import os
import tempfile
import unittest
import urllib.request
from pathlib import Path

from amazon_competitor_monitor.cli import main
from amazon_competitor_monitor.client import Client
from amazon_competitor_monitor.config import ConfigError, load_watchlist
from amazon_competitor_monitor.notify import build_payload, post_webhook
from amazon_competitor_monitor.runner import RunAbort, run_watchlist
from amazon_competitor_monitor.store import SnapshotStore

ROOT = Path(__file__).resolve().parents[1]


def envelope(price="$29.99", seller="Northline Home", code=0, items=None):
    if items is None:
        items = [
            {
                "options": "New",
                "price": price,
                "delivery": "Thursday",
                "shipsFrom": seller,
                "soldBy": seller,
                "hasSoldByLink": True,
                "isFeatured": True,
            }
        ]
    return {
        "product": {
            "code": code,
            "message": "ok" if code == 0 else "ASIN not found on this marketplace: B0EXAMPLE1",
            "pointCost": 1,
            "data": {
                "taskId": "example-task",
                "json": []
                if code
                else [
                    {
                        "code": 0,
                        "data": {
                            "results": [
                                {
                                    "asin": "B0EXAMPLE1",
                                    "title": "Example",
                                    "price": price,
                                    "seller": {"name": seller, "id": "A1", "link": "", "hasLink": True},
                                    "inStock": "In Stock",
                                    "star": "4.6",
                                    "rating": "(10)",
                                }
                            ]
                        },
                    }
                ],
            },
        },
        "follow": {
            "code": 0,
            "message": "ok",
            "pointCost": 1,
            "data": {"taskId": "example-follow", "json": [{"data": {"items": items}}]},
        },
    }


class WatchlistTests(unittest.TestCase):
    def test_example_watchlist_loads_and_rejects_secrets(self):
        watchlist = load_watchlist(ROOT / "config" / "watchlist.example.json")
        self.assertTrue(all(target.example for target in watchlist.targets))
        self.assertIn("amz_us", {target.site for target in watchlist.targets})
        raw = json.loads((ROOT / "config" / "watchlist.example.json").read_text(encoding="utf-8"))
        raw["api_key"] = "nope"
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "watch.json"
            path.write_text(json.dumps(raw), encoding="utf-8")
            with self.assertRaises(ConfigError):
                load_watchlist(path)

    def test_run_skips_example_targets_without_calling_the_api(self):
        watchlist = load_watchlist(ROOT / "config" / "watchlist.example.json")

        def transport(request, timeout):
            raise AssertionError("example targets must not call the API")

        with tempfile.TemporaryDirectory() as folder:
            result = run_watchlist(
                watchlist,
                client=Client("test-key", transport=transport, sleep=lambda _s: None),
                store=SnapshotStore(Path(folder) / "monitor.sqlite3"),
            )
        self.assertTrue(result.skipped)
        self.assertIn("API was not called", result.reason)

    def test_second_run_diffs_and_posts_a_webhook(self):
        state = {"prices": ["$29.99", "$24.99"], "index": 0, "current": "$29.99"}
        posted = {}

        def transport(request: urllib.request.Request, timeout: float):
            payload = json.loads(request.data.decode())
            if payload.get("parserName") == "amzProductDetail":
                state["current"] = state["prices"][min(state["index"], len(state["prices"]) - 1)]
                state["index"] += 1
            body = envelope(price=state["current"])
            selected = body["product"] if payload.get("parserName") == "amzProductDetail" else body["follow"]
            return 200, json.dumps(selected).encode()

        def opener(request, timeout):
            posted["webhook"] = json.loads(request.data.decode())
            return 200, b"ok"

        watchlist = load_watchlist(ROOT / "config" / "watchlist.example.json")
        for target in watchlist.targets:
            target.example = False
        watchlist.targets = [watchlist.targets[0]]
        client = Client("test-key", transport=transport, sleep=lambda _s: None)
        with tempfile.TemporaryDirectory() as folder:
            store = SnapshotStore(Path(folder) / "monitor.sqlite3")
            first = run_watchlist(watchlist, client=client, store=store, allow_examples=True)
            self.assertEqual(first.changes, [])
            second = run_watchlist(watchlist, client=client, store=store, allow_examples=True)
        self.assertTrue(any(item["kind"] == "price_drop" for item in second.changes))
        payload = build_payload(second.changes, example=False, generated_at="2026-12-06T00:00:00Z")
        status = post_webhook("https://example.test/hook", payload, opener=opener)
        self.assertEqual(status, 200)
        self.assertIn("text", posted["webhook"])
        self.assertIn("price", posted["webhook"]["text"].lower())
        self.assertFalse(posted["webhook"]["example"])

    def test_billing_error_aborts(self):
        def transport(request, timeout):
            body = {"code": 2001, "message": "Insufficient credits balance", "data": {}}
            return 200, json.dumps(body).encode()

        watchlist = load_watchlist(ROOT / "config" / "watchlist.example.json")
        watchlist.targets = [watchlist.targets[0]]
        watchlist.targets[0].example = False
        client = Client("test-key", transport=transport, sleep=lambda _s: None)
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(RunAbort):
                run_watchlist(
                    watchlist,
                    client=client,
                    store=SnapshotStore(Path(folder) / "monitor.sqlite3"),
                    allow_examples=True,
                )

    def test_cli_skips_when_the_api_key_is_missing(self):
        previous = os.environ.pop("PANGOLINFO_API_KEY", None)
        try:
            with tempfile.TemporaryDirectory() as folder:
                folder_path = Path(folder)
                config = json.loads((ROOT / "config" / "watchlist.example.json").read_text(encoding="utf-8"))
                config["targets"][0]["example"] = False
                config["targets"] = [config["targets"][0]]
                path = folder_path / "watch.json"
                path.write_text(json.dumps(config), encoding="utf-8")
                code = main(["run", "--config", str(path), "--database", str(folder_path / "db.sqlite3")])
        finally:
            if previous is not None:
                os.environ["PANGOLINFO_API_KEY"] = previous
        self.assertEqual(code, 0)

    def test_source_does_not_use_the_wrong_endpoint(self):
        text = "\n".join(path.read_text(encoding="utf-8") for path in (ROOT / "src").rglob("*.py"))
        self.assertNotIn("api.pangolinfo.com/v1/scrape/amazon", text)
        self.assertIn("https://scrapeapi.pangolinfo.com", text)


if __name__ == "__main__":
    unittest.main()
