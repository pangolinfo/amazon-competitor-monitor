"""Notification channels. Transports are fakes. Nothing here contacts a live service."""

import json
import smtplib
import unittest
import urllib.request
from pathlib import Path
from types import SimpleNamespace

from amazon_competitor_monitor.config import ConfigError
from amazon_competitor_monitor.demo import demo_changes
from amazon_competitor_monitor.diff import NEXT_STEP, diff_snapshots
from amazon_competitor_monitor.notify import (
    NotifyError,
    build_payload,
    dispatch,
    load_channels,
    register_channel,
    unregister_channel,
)
from amazon_competitor_monitor.notify.apprise_channel import AppriseChannel
from amazon_competitor_monitor.notify.dispatch import channels_from_env, channels_from_file
from amazon_competitor_monitor.notify.email_channel import EmailChannel
from amazon_competitor_monitor.notify.feishu import FeishuChannel, sign_custom_bot
from amazon_competitor_monitor.notify.message import build_message
from amazon_competitor_monitor.notify.webhook import WebhookChannel
from amazon_competitor_monitor.notify.wecom import WeComChannel
from amazon_competitor_monitor.runner import run_watchlist
from amazon_competitor_monitor.store import SnapshotStore

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "examples" / "fixtures" / "cases"


def _load(name):
    folder = FIXTURES / name
    before = json.loads((folder / "before.json").read_text(encoding="utf-8"))
    after = json.loads((folder / "after.json").read_text(encoding="utf-8"))
    return before, after


def _capture(bucket, body=b'{"code":0,"msg":"success"}', status=200):
    def opener(request: urllib.request.Request, timeout: float):
        bucket.append(
            {
                "url": request.full_url,
                "body": json.loads(request.data.decode()),
                "timeout": timeout,
            }
        )
        return status, body

    return opener


class PayloadTests(unittest.TestCase):
    def test_payload_keeps_slack_text_and_adds_grouped_alerts(self):
        changes, _report = demo_changes(FIXTURES)
        payload = build_payload(changes, example=True, generated_at="2026-12-06T00:00:00Z")
        self.assertIn("text", payload)
        self.assertIn("EXAMPLE DATA", payload["text"])
        self.assertEqual(payload["source"], "amazon-competitor-monitor")
        self.assertTrue(payload["example"])
        self.assertEqual(payload["change_count"], len(changes))
        self.assertEqual(payload["changes"], changes)
        self.assertGreaterEqual(len(payload["alerts"]), 5)
        alert = next(item for item in payload["alerts"] if item["asin"] == "B0EXAMPLE1")
        self.assertIn("B0EXAMPLE1", alert["watched"])
        self.assertIn("amz_us", alert["watched"])
        self.assertTrue(alert["fields"])
        self.assertIn("Featured offer", alert["summary"])
        self.assertTrue(alert["suggestions"])
        self.assertIn("Watched:", payload["text"])
        self.assertIn("Fields:", payload["text"])
        self.assertIn("Summary:", payload["text"])
        self.assertIn("Suggestion (", payload["text"])
        self.assertIn("not an official rule", payload["text"])

    def test_case_suggestions_are_decision_shaped(self):
        lost = next(item for item in diff_snapshots(*_load("01-featured-offer")) if item["kind"] == "featured_offer_lost")
        drop = next(item for item in diff_snapshots(*_load("02-price-drop")) if item["kind"] == "price_drop")
        appeared = diff_snapshots(*_load("03-new-seller"))[0]
        rank = diff_snapshots(*_load("04-bsr-decline"))[0]
        spike = next(item for item in diff_snapshots(*_load("05-negative-reviews")) if item["kind"] == "negative_review_spike")
        before, after = _load("03-new-seller")
        after = json.loads(json.dumps(after))
        after["follow_seller"] = before["follow_seller"]
        after["product_detail"]["product"]["inStock"] = "Out of stock"
        stock = next(item for item in diff_snapshots(before, after) if item["kind"] == "stock_changed")

        self.assertIn("decide", lost["next"].lower())
        self.assertIn("does not guarantee", lost["next"])
        self.assertIn("hold, match, or wait", drop["next"])
        self.assertIn("isFeatured", appeared["next"])
        self.assertIn("before you change ads", rank["next"])
        self.assertIn("not a policy judgment", spike["next"])
        self.assertIn("pause ads", stock["next"])
        for kind, text in NEXT_STEP.items():
            self.assertGreater(len(text.split()), 8, kind)
            self.assertNotIn("utilize", text.lower())

    def test_post_webhook_still_accepts_an_injected_opener(self):
        posted = []
        payload = build_payload(
            [
                {
                    "kind": "price_drop",
                    "field": "price",
                    "asin": "B0EXAMPLE1",
                    "site": "amz_us",
                    "label": "Kettle",
                    "summary": "Price fell from $29.99 to $24.99.",
                    "next": NEXT_STEP["price_drop"],
                    "example": False,
                }
            ],
            example=False,
            generated_at="2026-12-06T00:00:00Z",
        )
        status = WebhookChannel("https://example.test/hook", opener=_capture(posted, body=b"ok")).send(
            build_message(payload["changes"], example=False, generated_at="2026-12-06T00:00:00Z")
        )
        self.assertIsNone(status)
        self.assertEqual(posted[0]["body"]["text"].count("Price fell"), 1)
        self.assertFalse(posted[0]["body"]["example"])
        self.assertIn("alerts", posted[0]["body"])


class ChannelTests(unittest.TestCase):
    def _message(self):
        changes, _report = demo_changes(FIXTURES)
        return build_message(changes[:2], example=True, generated_at="2026-12-06T00:00:00Z")

    def test_dispatch_sends_every_channel_and_keeps_going_after_a_failure(self):
        posted = []
        emails = []

        class Boom:
            name = "boom"

            def send(self, message):
                raise NotifyError("down")

        class Mail:
            name = "email"

            def send(self, message):
                emails.append(message.subject())

        result = dispatch(
            [
                Boom(),
                WebhookChannel("https://example.test/hook", opener=_capture(posted, body=b"ok")),
                Mail(),
            ],
            self._message(),
        )
        self.assertEqual(result.sent, ["webhook", "email"])
        self.assertEqual(result.errors, ["boom: down"])
        self.assertEqual(len(posted), 1)
        self.assertTrue(emails[0].startswith("[example]"))

    def test_feishu_text_and_signature(self):
        posted = []
        channel = FeishuChannel(
            "https://example.test/feishu",
            secret="test-secret",
            keyword="竞品",
            opener=_capture(posted),
            clock=lambda: 1700000000,
        )
        channel.send(self._message())
        body = posted[0]["body"]
        self.assertEqual(body["msg_type"], "text")
        self.assertTrue(body["content"]["text"].startswith("竞品\n"))
        self.assertIn("Watched:", body["content"]["text"])
        self.assertEqual(body["timestamp"], "1700000000")
        self.assertEqual(body["sign"], sign_custom_bot("1700000000", "test-secret"))
        self.assertNotIn("test-secret", body["content"]["text"])

    def test_feishu_error_code_does_not_count_as_sent(self):
        channel = FeishuChannel(
            "https://example.test/feishu",
            opener=_capture([], body=b'{"code":19021,"msg":"sign match fail"}'),
        )
        with self.assertRaises(NotifyError):
            channel.send(self._message())

    def test_feishu_without_secret_omits_the_signature(self):
        posted = []
        channel = FeishuChannel("https://example.test/feishu", opener=_capture(posted))
        channel.send(self._message())
        body = posted[0]["body"]
        self.assertEqual(set(body), {"msg_type", "content"})
        self.assertNotIn("sign", body)
        self.assertNotIn("timestamp", body)

    def test_wecom_text_mentions_and_truncates(self):
        posted = []
        channel = WeComChannel(
            "https://example.test/wecom",
            mentioned=["@all"],
            opener=_capture(posted, body=b'{"errcode":0,"errmsg":"ok"}'),
        )
        message = build_message(
            [
                {
                    "kind": "stock_changed",
                    "field": "inStock",
                    "target_id": "example",
                    "asin": "B0EXAMPLE3",
                    "site": "amz_de",
                    "label": "Bottle",
                    "summary": "Stock text changed.",
                    "next": "N" * 4000,
                    "example": True,
                }
            ],
            example=True,
            generated_at="2026-12-06T00:00:00Z",
        )
        channel.send(message)
        body = posted[0]["body"]
        self.assertEqual(body["msgtype"], "text")
        self.assertEqual(body["text"]["mentioned_list"], ["@all"])
        self.assertLessEqual(len(body["text"]["content"].encode("utf-8")), 2048)
        self.assertIn("Truncated", body["text"]["content"])
        self.assertIn("Watched:", body["text"]["content"])

    def test_wecom_nonzero_errcode_is_an_error(self):
        channel = WeComChannel(
            "https://example.test/wecom",
            opener=_capture([], body=b'{"errcode":93000,"errmsg":"invalid webhook"}'),
        )
        with self.assertRaises(NotifyError) as caught:
            channel.send(self._message())
        self.assertNotIn("example.test", str(caught.exception))

    def test_email_uses_the_injected_smtp_client(self):
        sent = {}

        class FakeSMTP:
            def __init__(self, host, port, timeout=20):
                sent["init"] = (host, port, timeout)

            def starttls(self):
                sent["tls"] = True

            def login(self, user, password):
                sent["login"] = (user, password)

            def send_message(self, email):
                sent["subject"] = email["Subject"]
                sent["to"] = email["To"]
                sent["body"] = email.get_content()

            def quit(self):
                sent["quit"] = True

        def factory(host, port, timeout, use_ssl):
            self.assertFalse(use_ssl)
            return FakeSMTP(host, port, timeout)

        EmailChannel(
            host="smtp.example",
            port=587,
            username="bot",
            password="secret",
            sender="bot@example.com",
            recipients=["ops@example.com", "owner@example.com"],
            smtp_factory=factory,
        ).send(self._message())
        self.assertEqual(sent["init"][0], "smtp.example")
        self.assertTrue(sent["tls"])
        self.assertEqual(sent["login"], ("bot", "secret"))
        self.assertEqual(sent["to"], "ops@example.com, owner@example.com")
        self.assertIn("Suggestion (", sent["body"])
        self.assertTrue(sent["quit"])
        self.assertNotIn("secret", sent["body"])

    def test_email_failure_is_a_notify_error(self):
        class Broken:
            def starttls(self):
                raise smtplib.SMTPException("tls refused")

            def quit(self):
                pass

        channel = EmailChannel(
            host="smtp.example",
            port=587,
            username="",
            password="",
            sender="bot@example.com",
            recipients=["ops@example.com"],
            smtp_factory=lambda *args: Broken(),
        )
        with self.assertRaises(NotifyError):
            channel.send(self._message())

    def test_apprise_missing_package_names_the_install(self):
        def missing():
            raise ImportError("no module")

        channel = AppriseChannel(["discord://example"], importer=missing)
        with self.assertRaises(NotifyError) as caught:
            channel.send(self._message())
        self.assertIn("amazon-competitor-monitor[apprise]", str(caught.exception))

    def test_apprise_stub_receives_the_alert_text(self):
        calls = {}

        class Api:
            def add(self, url):
                calls.setdefault("urls", []).append(url)
                return True

            def notify(self, **kwargs):
                calls["kwargs"] = kwargs
                return True

        channel = AppriseChannel(
            ["discord://example", "tgram://example/chat"],
            importer=lambda: SimpleNamespace(Apprise=Api),
        )
        channel.send(self._message())
        self.assertEqual(calls["urls"], ["discord://example", "tgram://example/chat"])
        self.assertIn("Watched:", calls["kwargs"]["body"])
        self.assertIn("title", calls["kwargs"])


class ConfigTests(unittest.TestCase):
    def test_env_discovery_turns_on_each_set_channel(self):
        channels = channels_from_env(
            {
                "WEBHOOK_URL": "https://example.test/hook",
                "FEISHU_WEBHOOK_URL": "https://example.test/feishu",
                "FEISHU_WEBHOOK_SECRET": "s",
                "WECOM_WEBHOOK_URL": "https://example.test/wecom",
                "WECOM_MENTIONED": "@all, alice",
                "APPRISE_URLS": "discord://one, tgram://two",
            }
        )
        self.assertEqual([channel.name for channel in channels], ["webhook", "feishu", "wecom", "apprise"])
        self.assertEqual(channels[2].mentioned, ["@all", "alice"])

    def test_partial_smtp_is_an_error(self):
        with self.assertRaises(ConfigError):
            channels_from_env({"SMTP_HOST": "smtp.example"})

    def test_smtp_env_builds_an_email_channel(self):
        channels = channels_from_env(
            {
                "SMTP_HOST": "smtp.example",
                "SMTP_PORT": "2525",
                "SMTP_FROM": "bot@example.com",
                "SMTP_TO": "ops@example.com, owner@example.com",
                "SMTP_STARTTLS": "false",
            }
        )
        self.assertEqual(len(channels), 1)
        self.assertEqual(channels[0].port, 2525)
        self.assertFalse(channels[0].starttls)
        self.assertEqual(channels[0].recipients, ["ops@example.com", "owner@example.com"])

    def test_file_rejects_inline_secrets_and_respects_enabled(self):
        with self._file({"channels": [{"type": "webhook", "url": "https://hooks.example/secret"}]}) as path:
            with self.assertRaises(ConfigError):
                channels_from_file(path, {})
        with self._file(
            {"channels": [{"type": "webhook", "enabled": False, "url_env": "WEBHOOK_URL"}]}
        ) as path:
            channels = channels_from_file(path, {"WEBHOOK_URL": "https://example.test/hook"})
        self.assertEqual(channels, [])

    def test_file_reads_env_names_for_several_channels(self):
        spec = {
            "channels": [
                {"type": "webhook", "enabled": True, "url_env": "WEBHOOK_URL"},
                {"type": "lark", "enabled": True, "url_env": "FEISHU_WEBHOOK_URL", "keyword": "monitor"},
                {"type": "email", "enabled": True, "host_env": "SMTP_HOST", "from_env": "SMTP_FROM", "to_env": "SMTP_TO", "password_env": "SMTP_PASSWORD"},
            ]
        }
        environ = {
            "WEBHOOK_URL": "https://example.test/hook",
            "FEISHU_WEBHOOK_URL": "https://example.test/lark",
            "SMTP_HOST": "smtp.example",
            "SMTP_FROM": "bot@example.com",
            "SMTP_TO": "ops@example.com",
            "SMTP_PASSWORD": "s3cret",
        }
        with self._file(spec) as path:
            channels = channels_from_file(path, environ)
        self.assertEqual([channel.name for channel in channels], ["webhook", "feishu", "email"])
        self.assertEqual(channels[1].keyword, "monitor")
        self.assertEqual(channels[2].password, "s3cret")

    def test_example_file_loads_as_all_disabled(self):
        raw = json.loads((ROOT / "config" / "notify.example.json").read_text(encoding="utf-8"))
        by_type = {item["type"]: item for item in raw["channels"]}
        self.assertTrue(all(item["enabled"] is False for item in raw["channels"]))
        self.assertEqual(by_type["feishu"]["keyword_env"], "FEISHU_KEYWORD")
        self.assertEqual(by_type["wecom"]["mentioned_env"], "WECOM_MENTIONED")
        channels = channels_from_file(ROOT / "config" / "notify.example.json", {"WEBHOOK_URL": "https://example.test/hook"})
        self.assertEqual(channels, [])

    def test_wechat_work_alias_is_the_wecom_channel(self):
        spec = {
            "channels": [
                {
                    "type": "wechat_work",
                    "enabled": True,
                    "url_env": "WECOM_WEBHOOK_URL",
                    "mentioned_env": "WECOM_MENTIONED",
                }
            ]
        }
        with self._file(spec) as path:
            channels = channels_from_file(
                path,
                {
                    "WECOM_WEBHOOK_URL": "https://example.test/wecom",
                    "WECOM_MENTIONED": "alice",
                },
            )
        self.assertEqual(channels[0].name, "wecom")
        self.assertEqual(channels[0].mentioned, ["alice"])

    def test_plugin_module_is_imported_before_the_channel_list(self):
        import sys
        import tempfile
        import textwrap

        source = textwrap.dedent(
            """
            from amazon_competitor_monitor.notify import register_channel

            class Memory:
                name = "memory"
                def __init__(self):
                    self.sent = False
                def send(self, message):
                    self.sent = True

            def build(spec, environ):
                return Memory()

            register_channel("memory", build)
            """
        )
        with tempfile.TemporaryDirectory() as folder:
            plugin = Path(folder) / "alertplugin_sample.py"
            plugin.write_text(source, encoding="utf-8")
            sys.path.insert(0, folder)
            try:
                with self._file({"channels": [{"type": "memory", "enabled": True}]}) as path:
                    channels = load_channels(path, environ={"NOTIFY_PLUGINS": "alertplugin_sample"})
                self.assertEqual([channel.name for channel in channels], ["memory"])
                dispatch(channels, self._message())
                self.assertTrue(channels[0].sent)
            finally:
                sys.path.remove(folder)
                unregister_channel("memory")
                sys.modules.pop("alertplugin_sample", None)

    def test_custom_channel_registers_without_touching_the_runner(self):
        seen = {}

        class Box:
            name = "box"

            def send(self, message):
                seen["text"] = message.text()

        def factory(spec, environ):
            self.assertEqual(environ["BOX_TOKEN"], "from-env")
            return Box()

        register_channel("box", factory)
        try:
            with self._file({"channels": [{"type": "box", "enabled": True, "token_env": "BOX_TOKEN"}]}) as path:
                channels = load_channels(path, environ={"BOX_TOKEN": "from-env"})
            dispatch(channels, self._message())
        finally:
            unregister_channel("box")
        self.assertIn("Watched:", seen["text"])

    def test_unknown_type_names_the_known_ones(self):
        with self._file({"channels": [{"type": "carrier-pigeon", "enabled": True}]}) as path:
            with self.assertRaises(ConfigError) as caught:
                channels_from_file(path, {})
        self.assertIn("webhook", str(caught.exception))

    def _message(self):
        return build_message(
            [
                {
                    "kind": "price_drop",
                    "field": "price",
                    "asin": "B0EXAMPLE1",
                    "site": "amz_us",
                    "label": "Kettle",
                    "summary": "Price fell.",
                    "next": NEXT_STEP["price_drop"],
                }
            ],
            example=False,
            generated_at="2026-12-06T00:00:00Z",
        )

    def _file(self, payload):
        import tempfile

        class _Holder:
            def __enter__(self_inner):
                self_inner.folder = tempfile.TemporaryDirectory()
                path = Path(self_inner.folder.name) / "notify.json"
                path.write_text(json.dumps(payload), encoding="utf-8")
                self_inner.path = path
                return path

            def __exit__(self_inner, *args):
                self_inner.folder.cleanup()

        return _Holder()


class RunnerNotifyTests(unittest.TestCase):
    def test_runner_notifies_each_channel_and_reports_a_partial_failure(self):
        from amazon_competitor_monitor.client import Client
        from amazon_competitor_monitor.config import load_watchlist

        state = {"prices": ["$29.99", "$24.99"], "index": 0, "current": "$29.99"}
        posted = []

        def transport(request, timeout):
            payload = json.loads(request.data.decode())
            if payload.get("parserName") == "amzProductDetail":
                state["current"] = state["prices"][min(state["index"], 1)]
                state["index"] += 1
            seller = "Northline Home"
            product = {
                "code": 0,
                "message": "ok",
                "pointCost": 1,
                "data": {
                    "json": [
                        {
                            "code": 0,
                            "data": {
                                "results": [
                                    {
                                        "asin": "B0EXAMPLE1",
                                        "title": "Example",
                                        "price": state["current"],
                                        "seller": {"name": seller, "id": "A1"},
                                        "inStock": "In Stock",
                                        "star": "4.6",
                                        "rating": "(10)",
                                    }
                                ]
                            },
                        }
                    ]
                },
            }
            follow = {
                "code": 0,
                "message": "ok",
                "pointCost": 1,
                "data": {
                    "json": [
                        {
                            "data": {
                                "items": [
                                    {
                                        "soldBy": seller,
                                        "price": state["current"],
                                        "shipsFrom": seller,
                                        "options": "New",
                                        "isFeatured": True,
                                    }
                                ]
                            }
                        }
                    ]
                },
            }
            selected = product if payload.get("parserName") == "amzProductDetail" else follow
            return 200, json.dumps(selected).encode()

        class Boom:
            name = "email"

            def send(self, message):
                raise NotifyError("mailbox refused")

        watchlist = load_watchlist(ROOT / "config" / "watchlist.example.json")
        watchlist.targets = [watchlist.targets[0]]
        watchlist.targets[0].example = False
        client = Client("test-key", transport=transport, sleep=lambda _s: None)
        import tempfile

        with tempfile.TemporaryDirectory() as folder:
            store = SnapshotStore(Path(folder) / "monitor.sqlite3")
            first = run_watchlist(
                watchlist,
                client=client,
                store=store,
                channels=[WebhookChannel("https://example.test/hook", opener=_capture(posted, body=b"ok"))],
            )
            self.assertEqual(first.changes, [])
            self.assertEqual(posted, [])
            second = run_watchlist(
                watchlist,
                client=client,
                store=store,
                channels=[
                    WebhookChannel("https://example.test/hook", opener=_capture(posted, body=b"ok")),
                    Boom(),
                ],
            )
        self.assertTrue(any(item["kind"] == "price_drop" for item in second.changes))
        self.assertIn("webhook", second.notifications_sent)
        self.assertTrue(second.webhook_sent)
        self.assertTrue(any(item.startswith("email:") for item in second.notification_errors))
        self.assertIn("Price fell", second.report)
        self.assertIn("hold, match, or wait", posted[0]["body"]["text"])
        self.assertEqual(posted[0]["url"], "https://example.test/hook")


if __name__ == "__main__":
    unittest.main()
