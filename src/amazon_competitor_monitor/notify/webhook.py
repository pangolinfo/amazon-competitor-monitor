"""Generic HTTP webhook.

The body keeps a top-level `text` field so a Slack incoming webhook can show it,
and an `alerts` array a CRM or custom endpoint can store.
"""

from __future__ import annotations

from amazon_competitor_monitor.notify.http import Opener, post_json
from amazon_competitor_monitor.notify.message import AlertMessage, build_message


def build_payload(changes: list[dict], *, example: bool, generated_at: str) -> dict:
    return build_message(changes, example=example, generated_at=generated_at).to_payload()


def post_webhook(
    url: str,
    payload: dict,
    *,
    timeout: float = 20,
    opener: Opener | None = None,
) -> int:
    status, _body = post_json(url, payload, timeout=timeout, opener=opener)
    return status


class WebhookChannel:
    name = "webhook"

    def __init__(self, url: str, *, timeout: float = 20, opener: Opener | None = None):
        if not url:
            raise ValueError("Webhook URL is empty.")
        self.url = url
        self.timeout = timeout
        self.opener = opener

    def send(self, message: AlertMessage) -> None:
        post_webhook(self.url, message.to_payload(), timeout=self.timeout, opener=self.opener)
