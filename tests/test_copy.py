"""Locks the README hook and the no-network paths. Does not call the API."""

import unittest
import urllib.request
from pathlib import Path
from unittest import mock

from amazon_competitor_monitor.cli import main

ROOT = Path(__file__).resolve().parents[1]
READMES = (
    "README.md",
    "README.zh-CN.md",
    "README.ja.md",
    "README.de.md",
    "README.es.md",
    "README.pt-BR.md",
)
BANNED = (
    "utilize",
    "leverage",
    "empower",
    "seamless",
    "cutting-edge",
    "自己扛",
    "clawdbot",
    "赋能",
    "一站式",
    "api.pangolinfo.com/v1/scrape/amazon",
)


class CopyTests(unittest.TestCase):
    def test_each_readme_states_the_loop_and_drops_slogan_words(self):
        links = (
            "https://www.pangolinfo.com/",
            "https://scrapeapi.pangolinfo.com",
            "https://docs.pangolinfo.com",
            "amazon-scraper-api",
            "amazon-follow-seller-scraper-api",
            "amazon-reviews-mcp",
            "voc-insight",
        )
        for name in READMES:
            text = (ROOT / name).read_text(encoding="utf-8")
            for word in BANNED:
                haystack = text.lower() if word.isascii() else text
                needle = word.lower() if word.isascii() else word
                self.assertNotIn(needle, haystack, f"{word} in {name}")
            for link in links:
                self.assertIn(link, text, f"{link} missing from {name}")
            self.assertIn("<details>", text, name)
            self.assertIn("{#alerts}" if name != "README.md" else "# Alerts", text, name)
            self.assertNotIn("自己动手", text) if name != "README.zh-CN.md" else None

        english = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("suggested next step", english)
        self.assertIn("anti-bot work yourself", english)
        self.assertIn("sends an alert on the channels you turned on", english)
        chinese = (ROOT / "README.zh-CN.md").read_text(encoding="utf-8")
        self.assertIn("代理、选择器、反爬都得自己动手，还不一定搞得定", chinese)
        self.assertIn("初步的处理建议", chinese)
        llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
        self.assertIn("suggested next step", llms)
        self.assertNotIn("preliminary", llms)

    def test_monitor_workflow_exits_before_install_or_the_api(self):
        text = (ROOT / ".github/workflows/monitor.yml").read_text(encoding="utf-8")
        skip_key = text.index("PANGOLINFO_API_KEY is not configured")
        skip_list = text.index("config/watchlist.json is missing")
        install = text.index("pip install")
        run = text.index("amazon_competitor_monitor run")
        self.assertLess(skip_key, install)
        self.assertLess(skip_list, install)
        self.assertLess(install, run)
        self.assertEqual(text.count("exit 0"), 2)
        self.assertIn("apprise>=1.9", text)

    def test_demo_does_not_open_the_network(self):
        def boom(*_args, **_kwargs):
            raise AssertionError("demo tried to use the network")

        with mock.patch("urllib.request.urlopen", boom), mock.patch("smtplib.SMTP", boom), mock.patch(
            "smtplib.SMTP_SSL", boom
        ):
            code = main(["demo"])
        self.assertEqual(code, 0)
