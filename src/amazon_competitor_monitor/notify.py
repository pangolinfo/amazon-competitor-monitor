"""Webhook notifications. The body includes a `text` field so a Slack
incoming webhook can show it, and a `changes` array for anything else.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Callable


class NotifyError(Exception):
    def __init__(self, message: str, *, status: int | None = None):
        super().__init__(message)
        self.status = status


def build_payload(changes: list[dict], *, example: bool, generated_at: str) -> dict:
    lines = [f"Amazon competitor monitor: {len(changes)} change(s)."]
    if example:
        lines.append("EXAMPLE DATA. This payload was built from fixtures, not a live fetch.")
    for change in changes:
        lines.append(f"- {change.get('asin')} ({change.get('site')}): {change.get('summary')}")
    return {
        "text": "\n".join(lines),
        "source": "amazon-competitor-monitor",
        "example": example,
        "generated_at": generated_at,
        "change_count": len(changes),
        "changes": changes,
    }


def post_webhook(
    url: str,
    payload: dict,
    *,
    timeout: float = 20,
    opener: Callable[[urllib.request.Request, float], tuple[int, bytes]] | None = None,
) -> int:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json", "User-Agent": "amazon-competitor-monitor/0.1"},
        method="POST",
    )
    send = opener or _urlopen
    try:
        status, _body = send(request, timeout)
    except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
        raise NotifyError(f"Webhook request failed: {exc}") from exc
    if status < 200 or status >= 300:
        raise NotifyError(f"Webhook returned HTTP {status}.", status=status)
    return status


def _urlopen(request: urllib.request.Request, timeout: float) -> tuple[int, bytes]:
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()
