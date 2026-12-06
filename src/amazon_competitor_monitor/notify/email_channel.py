"""SMTP email. Uses the standard library. No message is sent when the channel is not built."""

from __future__ import annotations

import smtplib
from email.message import EmailMessage
from typing import Callable

from amazon_competitor_monitor.notify.errors import NotifyError
from amazon_competitor_monitor.notify.message import AlertMessage

SmtpFactory = Callable[..., object]


class EmailChannel:
    name = "email"

    def __init__(
        self,
        *,
        host: str,
        port: int,
        username: str,
        password: str,
        sender: str,
        recipients: list[str],
        starttls: bool = True,
        use_ssl: bool = False,
        timeout: float = 20,
        smtp_factory: SmtpFactory | None = None,
    ):
        if not host:
            raise ValueError("SMTP host is empty.")
        if not recipients:
            raise ValueError("SMTP recipients are empty.")
        if not sender:
            raise ValueError("SMTP sender is empty.")
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.sender = sender
        self.recipients = recipients
        self.starttls = starttls
        self.use_ssl = use_ssl
        self.timeout = timeout
        self.smtp_factory = smtp_factory or _default_smtp

    def send(self, message: AlertMessage) -> None:
        email = EmailMessage()
        email["Subject"] = message.subject()
        email["From"] = self.sender
        email["To"] = ", ".join(self.recipients)
        email.set_content(message.text())
        try:
            client = self.smtp_factory(self.host, self.port, self.timeout, self.use_ssl)
        except (OSError, smtplib.SMTPException) as exc:
            raise NotifyError(f"SMTP connection failed: {exc}") from exc
        try:
            if self.starttls and not self.use_ssl:
                client.starttls()
            if self.username:
                client.login(self.username, self.password)
            client.send_message(email)
        except (OSError, smtplib.SMTPException) as exc:
            raise NotifyError(f"SMTP send failed: {exc}") from exc
        finally:
            try:
                client.quit()
            except (OSError, smtplib.SMTPException):
                pass


def _default_smtp(host: str, port: int, timeout: float, use_ssl: bool):
    if use_ssl:
        return smtplib.SMTP_SSL(host, port, timeout=timeout)
    return smtplib.SMTP(host, port, timeout=timeout)
