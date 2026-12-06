"""Pluggable alerts. The runner calls `dispatch` with whatever channels config enabled.

Add a channel with `register_channel` without changing the diff or the runner.
"""

from amazon_competitor_monitor.notify.dispatch import (
    dispatch,
    load_channels,
    register_channel,
    registered_types,
    unregister_channel,
)
from amazon_competitor_monitor.notify.errors import NotifyError
from amazon_competitor_monitor.notify.message import AlertMessage, build_message
from amazon_competitor_monitor.notify.webhook import build_payload, post_webhook

__all__ = [
    "AlertMessage",
    "NotifyError",
    "build_message",
    "build_payload",
    "dispatch",
    "load_channels",
    "post_webhook",
    "register_channel",
    "registered_types",
    "unregister_channel",
]
