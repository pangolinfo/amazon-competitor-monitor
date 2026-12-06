"""WeCom (企业微信) group bot webhook.

This is the group robot documented by WeCom. It is not a personal-WeChat API
and not an official-account API. Personal WeChat is documented as a separate
choice: a WeCom group, a webhook the operator already runs, or an optional
Apprise URL.
"""

from __future__ import annotations

from amazon_competitor_monitor.notify.errors import NotifyError
from amazon_competitor_monitor.notify.http import Opener, post_json, read_json
from amazon_competitor_monitor.notify.message import AlertMessage, fit_text

# WeCom text content is limited to 2048 bytes. Leave room for the truncation note.
WECOM_TEXT_BYTES = 1900


class WeComChannel:
    name = "wecom"

    def __init__(
        self,
        url: str,
        *,
        mentioned: list[str] | None = None,
        timeout: float = 20,
        opener: Opener | None = None,
    ):
        if not url:
            raise ValueError("WeCom webhook URL is empty.")
        self.url = url
        self.mentioned = [item for item in (mentioned or []) if item]
        self.timeout = timeout
        self.opener = opener

    def send(self, message: AlertMessage) -> None:
        content = fit_text(message.text(), WECOM_TEXT_BYTES)
        body: dict = {"content": content}
        if self.mentioned:
            body["mentioned_list"] = self.mentioned
        payload = {"msgtype": "text", "text": body}
        _status, raw = post_json(self.url, payload, timeout=self.timeout, opener=self.opener)
        parsed = read_json(raw)
        code = parsed.get("errcode", parsed.get("code"))
        if code not in (0, "0"):
            raise NotifyError(f"WeCom bot returned errcode {code}: {parsed.get('errmsg') or parsed.get('msg') or 'error'}.")
