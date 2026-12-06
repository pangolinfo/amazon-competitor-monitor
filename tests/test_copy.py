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


ANCHORS = (
    "quick-start",
    "why-structured-asin-apis-beat-html-watchers",
    "what-it-detects",
    "alerts--channels",
    "api-endpoints--architecture",
    "self-hosted-repo-vs-amz-data-tracker",
    "faq",
)
VOICE = {
    "README.md": (
        "suggested next step",
        "stops before any API fetch",
        "Alert body text is English",
    ),
    "README.zh-CN.md": (
        "代理、选择器、反爬都得自己动手，还不一定搞得定",
        "告警正文是英文",
        "在发起任何接口请求之前停下来",
    ),
    "README.ja.md": (
        "通知本文は英語です",
        "API を呼ぶ前に止まります",
    ),
    "README.de.md": (
        "Hinweistext ist Englisch",
        "vor jedem API-Abruf",
    ),
    "README.es.md": (
        "texto de la alerta va en inglés",
        "antes de cualquier llamada a la API",
    ),
    "README.pt-BR.md": (
        "texto do alerta fica em inglês",
        "antes de qualquer chamada à API",
    ),
}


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
        auth = "POST https://scrapeapi.pangolinfo.com/api/v1/auth"
        for name in READMES:
            text = (ROOT / name).read_text(encoding="utf-8")
            for word in BANNED:
                haystack = text.lower() if word.isascii() else text
                needle = word.lower() if word.isascii() else word
                self.assertNotIn(needle, haystack, f"{word} in {name}")
            for link in links:
                self.assertIn(link, text, f"{link} missing from {name}")
            self.assertNotIn("<!--", text, name)
            self.assertEqual(text.count("<details>"), 6, name)
            self.assertEqual(text.count("</details>"), 6, name)
            self.assertIn(auth, text, name)
            self.assertNotIn("POST /api/v1/auth", text, name)
            self.assertIn("enabled: false", text, name)
            self.assertIn(".gitignore", text, name)
            self.assertIn("pointCost", text, name)
            self.assertIn("changedetection.io", text, name)
            self.assertIn("hijacker", text.lower(), name)
            self.assertIn("follow seller", text.lower(), name)
            compact = text.replace(",", "").replace(".", "")
            self.assertIn("15000", compact, name)
            for anchor in ANCHORS:
                self.assertIn(f'href="#{anchor}"', text, name)
                self.assertIn(f"{{#{anchor}}}", text, name)
            for phrase in VOICE[name]:
                self.assertIn(phrase, text, name)
            if name != "README.zh-CN.md":
                self.assertNotIn("自己动手", text, name)

        llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
        self.assertIn("suggested next step", llms)
        self.assertIn(auth, llms)
        self.assertNotIn("preliminary", llms.lower())
        self.assertIn("hijacker", llms.lower())
        citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
        self.assertNotIn("preliminary", citation.lower())
        self.assertIn("hijacker", citation.lower())
        self.assertIn("suggested next step", citation)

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
