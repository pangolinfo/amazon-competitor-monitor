"""Build channels from config or from the environment, then send one alert to each.

Secrets are read from the environment. The notify file only names the variables.
"""

from __future__ import annotations

import importlib
import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from amazon_competitor_monitor.config import ConfigError
from amazon_competitor_monitor.notify.apprise_channel import AppriseChannel
from amazon_competitor_monitor.notify.email_channel import EmailChannel
from amazon_competitor_monitor.notify.errors import NotifyError
from amazon_competitor_monitor.notify.feishu import FeishuChannel
from amazon_competitor_monitor.notify.message import AlertMessage
from amazon_competitor_monitor.notify.webhook import WebhookChannel
from amazon_competitor_monitor.notify.wecom import WeComChannel

ENV_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
SECRET_KEYS = {
    "url",
    "webhook_url",
    "token",
    "password",
    "secret",
    "api_key",
    "authorization",
    "smtp_password",
    "urls",
}
PLAIN_KEYS = {"type", "enabled", "port", "starttls", "ssl", "keyword", "mentioned", "timeout"}

Factory = Callable[[dict, dict], object]
_FACTORIES: dict[str, Factory] = {}


@dataclass
class DispatchResult:
    sent: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def register_channel(type_name: str, factory: Factory) -> None:
    """Register a channel type. `factory(spec, environ)` returns an object with `send`."""
    key = type_name.strip().lower()
    if not key:
        raise ValueError("Channel type name is empty.")
    _FACTORIES[key] = factory


def unregister_channel(type_name: str) -> None:
    _FACTORIES.pop(type_name.strip().lower(), None)


def registered_types() -> list[str]:
    return sorted(_FACTORIES)


def dispatch(channels: list, message: AlertMessage) -> DispatchResult:
    """Send to every channel. One failure does not skip the rest."""
    result = DispatchResult()
    for channel in channels:
        name = getattr(channel, "name", channel.__class__.__name__)
        try:
            channel.send(message)
        except NotifyError as exc:
            result.errors.append(f"{name}: {exc}")
        except Exception as exc:
            result.errors.append(f"{name}: {exc}")
        else:
            result.sent.append(str(name))
    return result


def load_channels(path: str | Path | None = None, *, environ: dict | None = None) -> list:
    """Load the channels that should run.

    A notify file, when present, is the list. Otherwise a channel is included
    when its environment variables are set. `WEBHOOK_URL` alone still enables
    the generic webhook.
    """
    env = os.environ if environ is None else environ
    load_plugins(env)
    file_path = resolve_notify_path(path, env)
    if file_path is None:
        return channels_from_env(env)
    return channels_from_file(file_path, env)


def resolve_notify_path(path: str | Path | None, environ: dict) -> Path | None:
    if path:
        return Path(path)
    configured = str(environ.get("NOTIFY_CONFIG") or "").strip()
    if configured:
        return Path(configured)
    default = Path("config/notify.json")
    if default.exists():
        return default
    return None


def channels_from_file(path: Path, environ: dict) -> list:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ConfigError(f"Notify config not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ConfigError(f"Notify config is not valid JSON: {exc}") from exc
    if not isinstance(raw, dict):
        raise ConfigError("Notify config must be a JSON object.")
    specs = raw.get("channels")
    if not isinstance(specs, list):
        raise ConfigError("Notify config needs a channels array.")
    channels = []
    for index, spec in enumerate(specs, start=1):
        if not isinstance(spec, dict):
            raise ConfigError(f"Notify channel {index} must be an object.")
        _reject_inline_secrets(spec, index)
        if spec.get("enabled", True) is False:
            continue
        channels.append(_build(spec, environ, index))
    return channels


def load_plugins(environ: dict) -> None:
    """Import modules named in NOTIFY_PLUGINS so they can call register_channel."""
    raw = str(environ.get("NOTIFY_PLUGINS") or "").strip()
    if not raw:
        return
    for name in _split_csv(raw):
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.]*", name):
            raise ConfigError(f"NOTIFY_PLUGINS entry {name!r} is not a module name.")
        try:
            importlib.import_module(name)
        except ConfigError:
            raise
        except Exception as exc:
            raise ConfigError(f"Could not import notification plugin {name}: {exc}") from exc


def channels_from_env(environ: dict) -> list:
    channels = []
    webhook = str(environ.get("WEBHOOK_URL") or "").strip()
    if webhook:
        channels.append(WebhookChannel(webhook))
    host = str(environ.get("SMTP_HOST") or "").strip()
    recipients = _split_csv(str(environ.get("SMTP_TO") or ""))
    if host or recipients or str(environ.get("SMTP_FROM") or "").strip():
        channels.append(_email_from_env(environ))
    feishu = str(environ.get("FEISHU_WEBHOOK_URL") or "").strip()
    if feishu:
        channels.append(
            FeishuChannel(
                feishu,
                secret=str(environ.get("FEISHU_WEBHOOK_SECRET") or "").strip(),
                keyword=str(environ.get("FEISHU_KEYWORD") or "").strip(),
            )
        )
    wecom = str(environ.get("WECOM_WEBHOOK_URL") or "").strip()
    if wecom:
        channels.append(WeComChannel(wecom, mentioned=_split_csv(str(environ.get("WECOM_MENTIONED") or ""))))
    apprise = _split_csv(str(environ.get("APPRISE_URLS") or ""))
    if apprise:
        channels.append(AppriseChannel(apprise))
    return channels


def _email_from_env(environ: dict) -> EmailChannel:
    host = str(environ.get("SMTP_HOST") or "").strip()
    sender = str(environ.get("SMTP_FROM") or "").strip()
    recipients = _split_csv(str(environ.get("SMTP_TO") or ""))
    if not host or not sender or not recipients:
        raise ConfigError(
            "Email is partially configured. Set SMTP_HOST, SMTP_FROM, and SMTP_TO, or leave all three empty."
        )
    return EmailChannel(
        host=host,
        port=_port(environ.get("SMTP_PORT"), default=587),
        username=str(environ.get("SMTP_USERNAME") or "").strip(),
        password=str(environ.get("SMTP_PASSWORD") or ""),
        sender=sender,
        recipients=recipients,
        starttls=_flag(environ.get("SMTP_STARTTLS"), default=True),
        use_ssl=_flag(environ.get("SMTP_SSL"), default=False),
    )


def _build(spec: dict, environ: dict, index: int):
    type_name = str(spec.get("type") or "").strip().lower()
    factory = _FACTORIES.get(type_name)
    if factory is None:
        known = ", ".join(registered_types()) or "none"
        raise ConfigError(f"Notify channel {index} has unknown type {type_name!r}. Known types: {known}.")
    try:
        return factory(spec, environ)
    except (ConfigError, ValueError) as exc:
        raise ConfigError(f"Notify channel {index} ({type_name}): {exc}") from exc


def _reject_inline_secrets(spec: dict, index: int) -> None:
    for key in spec:
        lower = str(key).lower()
        if lower in SECRET_KEYS:
            raise ConfigError(
                f"Notify channel {index} must not store {key} in the file. "
                "Use an environment variable name such as url_env or password_env."
            )
        if lower in PLAIN_KEYS or lower.endswith("_env"):
            continue
        raise ConfigError(
            f"Notify channel {index} has unexpected setting {key!r}. "
            "Secrets belong in *_env fields."
        )


def _env_name(spec: dict, key: str, *, required: bool) -> str:
    raw = spec.get(key)
    if raw is None or raw == "":
        if required:
            raise ConfigError(f"{key} is required.")
        return ""
    name = str(raw).strip()
    if not ENV_NAME.match(name):
        raise ConfigError(f"{key} must be an environment variable name, not the secret itself.")
    return name


def _require(environ: dict, spec: dict, key: str) -> str:
    name = _env_name(spec, key, required=True)
    value = str(environ.get(name) or "").strip()
    if not value:
        raise ConfigError(f"{name} is empty.")
    return value


def _optional(environ: dict, spec: dict, key: str, default: str = "") -> str:
    name = _env_name(spec, key, required=False)
    if not name:
        return default
    return str(environ.get(name) or "").strip() or default


def _split_csv(value: str) -> list[str]:
    return [part.strip() for part in value.split(",") if part.strip()]


def _port(value, *, default: int) -> int:
    if value is None or value == "":
        return default
    try:
        port = int(value)
    except (TypeError, ValueError) as exc:
        raise ConfigError(f"SMTP port must be an integer, got {value!r}.") from exc
    if port < 1 or port > 65535:
        raise ConfigError("SMTP port is out of range.")
    return port


def _flag(value, *, default: bool) -> bool:
    if value is None or value == "":
        return default
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in {"1", "true", "yes", "on"}:
        return True
    if text in {"0", "false", "no", "off"}:
        return False
    raise ConfigError(f"Expected a boolean, got {value!r}.")


def _build_webhook(spec: dict, environ: dict) -> WebhookChannel:
    return WebhookChannel(_require(environ, spec, "url_env"), timeout=_timeout(spec))


def _build_email(spec: dict, environ: dict) -> EmailChannel:
    recipients = _split_csv(_require(environ, spec, "to_env"))
    return EmailChannel(
        host=_require(environ, spec, "host_env"),
        port=_port(spec.get("port", _optional(environ, spec, "port_env")), default=587),
        username=_optional(environ, spec, "username_env"),
        password=_password(environ, spec),
        sender=_require(environ, spec, "from_env"),
        recipients=recipients,
        starttls=_flag(spec.get("starttls", _optional(environ, spec, "starttls_env")), default=True),
        use_ssl=_flag(spec.get("ssl", _optional(environ, spec, "ssl_env")), default=False),
        timeout=_timeout(spec),
    )


def _password(environ: dict, spec: dict) -> str:
    name = _env_name(spec, "password_env", required=False)
    if not name:
        return ""
    return str(environ.get(name) or "")


def _build_feishu(spec: dict, environ: dict) -> FeishuChannel:
    keyword = str(spec.get("keyword") or "").strip() or _optional(environ, spec, "keyword_env")
    return FeishuChannel(
        _require(environ, spec, "url_env"),
        secret=_optional(environ, spec, "secret_env"),
        keyword=keyword,
        timeout=_timeout(spec),
    )


def _build_wecom(spec: dict, environ: dict) -> WeComChannel:
    mentioned = spec.get("mentioned")
    if isinstance(mentioned, str):
        names = _split_csv(mentioned)
    elif isinstance(mentioned, list):
        names = [str(item).strip() for item in mentioned if str(item).strip()]
    else:
        names = _split_csv(_optional(environ, spec, "mentioned_env"))
    return WeComChannel(_require(environ, spec, "url_env"), mentioned=names, timeout=_timeout(spec))


def _build_apprise(spec: dict, environ: dict) -> AppriseChannel:
    return AppriseChannel(_split_csv(_require(environ, spec, "urls_env")))


def _timeout(spec: dict) -> float:
    if "timeout" not in spec or spec.get("timeout") in (None, ""):
        return 20
    try:
        value = float(spec["timeout"])
    except (TypeError, ValueError) as exc:
        raise ConfigError("timeout must be a number of seconds.") from exc
    if value <= 0:
        raise ConfigError("timeout must be positive.")
    return value


def _register_builtins() -> None:
    register_channel("webhook", _build_webhook)
    register_channel("email", _build_email)
    register_channel("feishu", _build_feishu)
    register_channel("lark", _build_feishu)
    register_channel("wecom", _build_wecom)
    register_channel("wechat_work", _build_wecom)
    register_channel("apprise", _build_apprise)


_register_builtins()
