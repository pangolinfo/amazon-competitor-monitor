"""Optional Apprise sink.

Apprise is imported only when this channel sends. The default install and the
GitHub Action do not depend on it. Use it for Discord, Telegram, Microsoft Teams,
PagerDuty, and any other URL Apprise already supports. The URL stays in the
environment.
"""

from __future__ import annotations

from typing import Callable

from amazon_competitor_monitor.notify.errors import NotifyError
from amazon_competitor_monitor.notify.message import AlertMessage


class AppriseChannel:
    name = "apprise"

    def __init__(self, urls: list[str], *, importer: Callable[[], object] | None = None):
        cleaned = [url.strip() for url in urls if url and url.strip()]
        if not cleaned:
            raise ValueError("Apprise URLs are empty.")
        self.urls = cleaned
        self.importer = importer or _import_apprise

    def send(self, message: AlertMessage) -> None:
        try:
            module = self.importer()
        except ImportError as exc:
            raise NotifyError(
                "Apprise is configured but the package is not installed. "
                "Install it with: pip install 'amazon-competitor-monitor[apprise]'"
            ) from exc
        apprise_cls = getattr(module, "Apprise", None)
        if apprise_cls is None:
            raise NotifyError("The apprise package did not provide Apprise.")
        notifier = apprise_cls()
        for url in self.urls:
            added = notifier.add(url)
            if added is False:
                raise NotifyError("Apprise rejected one of the configured URLs.")
        delivered = notifier.notify(title=message.subject(), body=message.text())
        if delivered is False:
            raise NotifyError("Apprise reported that the notification was not delivered.")


def _import_apprise():
    import apprise

    return apprise
