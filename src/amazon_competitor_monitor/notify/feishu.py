"""Feishu and Lark custom bot webhooks.

Both products accept the same text payload. Paste the hook URL the bot gives you.
Signature check follows the documented custom-bot sample: HMAC-SHA256 of an empty
message, with the key set to ``timestamp + newline + secret``.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import time
from typing import Callable

from amazon_competitor_monitor.notify.errors import NotifyError
from amazon_competitor_monitor.notify.http import Opener, post_json, read_json
from amazon_competitor_monitor.notify.message import AlertMessage, fit_text

# Safety cap so a long watch list does not blow a custom-bot text body.
# This is not a published Feishu or Lark maximum. The full alert stays on
# stdout and in the generic webhook JSON.
FEISHU_TEXT_BYTES = 15000


class FeishuChannel:
    name = "feishu"

    def __init__(
        self,
        url: str,
        *,
        secret: str = "",
        keyword: str = "",
        timeout: float = 20,
        opener: Opener | None = None,
        clock: Callable[[], float] | None = None,
    ):
        if not url:
            raise ValueError("Feishu webhook URL is empty.")
        self.url = url
        self.secret = secret
        self.keyword = keyword
        self.timeout = timeout
        self.opener = opener
        self.clock = clock or time.time

    def send(self, message: AlertMessage) -> None:
        text = message.text()
        if self.keyword and self.keyword not in text:
            text = f"{self.keyword}\n{text}"
        text = fit_text(text, FEISHU_TEXT_BYTES)
        payload: dict = {"msg_type": "text", "content": {"text": text}}
        if self.secret:
            timestamp = str(int(self.clock()))
            payload["timestamp"] = timestamp
            payload["sign"] = sign_custom_bot(timestamp, self.secret)
        _status, body = post_json(self.url, payload, timeout=self.timeout, opener=self.opener)
        parsed = read_json(body)
        code = parsed.get("code", parsed.get("StatusCode"))
        if code not in (0, "0"):
            detail = parsed.get("msg") or parsed.get("StatusMessage") or "error"
            raise NotifyError(f"Feishu bot returned code {code}: {detail}.")


def sign_custom_bot(timestamp: str, secret: str) -> str:
    """Match the Feishu / Lark custom-bot sample.

    The key is ``{timestamp}\\n{secret}`` and the signed message is empty.
    """
    key = f"{timestamp}\n{secret}".encode("utf-8")
    digest = hmac.new(key, digestmod=hashlib.sha256).digest()
    return base64.b64encode(digest).decode("utf-8")
