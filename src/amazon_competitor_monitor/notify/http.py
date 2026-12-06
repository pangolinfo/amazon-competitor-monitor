"""JSON POST used by the webhook, Feishu, and WeCom channels. No third-party HTTP library."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Callable

from amazon_competitor_monitor.notify.errors import NotifyError

Opener = Callable[[urllib.request.Request, float], tuple[int, bytes]]


def post_json(
    url: str,
    payload: dict,
    *,
    timeout: float = 20,
    opener: Opener | None = None,
    user_agent: str = "amazon-competitor-monitor/0.2",
) -> tuple[int, bytes]:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json", "User-Agent": user_agent},
        method="POST",
    )
    send = opener or _urlopen
    try:
        status, body = send(request, timeout)
    except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as exc:
        raise NotifyError(f"Request failed: {exc}") from exc
    if status < 200 or status >= 300:
        raise NotifyError(f"HTTP {status}.", status=status)
    return status, body


def read_json(body: bytes) -> dict:
    if not body:
        return {}
    try:
        parsed = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise NotifyError(f"Response was not JSON: {exc}") from exc
    if not isinstance(parsed, dict):
        raise NotifyError("Response JSON was not an object.")
    return parsed


def _urlopen(request: urllib.request.Request, timeout: float) -> tuple[int, bytes]:
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()
