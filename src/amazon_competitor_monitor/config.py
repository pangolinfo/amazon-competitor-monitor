"""Watch-list loader. Secrets stay in the environment."""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from amazon_competitor_monitor.constants import (
    REVIEW_FORMAT_TYPES,
    REVIEW_MEDIA_TYPES,
    REVIEW_SORTS,
    REVIEW_STAR_FILTERS,
    SCRAPER_SITES,
)

ASIN_RE = re.compile(r"^[A-Z0-9]{10}$")


class ConfigError(Exception):
    pass


@dataclass
class ReviewsConfig:
    enabled: bool = False
    page_count: int = 1
    filter_by_star: str = "all_stars"
    sort_by: str = "recent"
    format_type: str = "current_format"
    media_type: str = "all_contents"
    filter_by_keyword: str | None = None


@dataclass
class QueryConfig:
    enabled: bool = False
    content: str | None = None
    url: str | None = None


@dataclass
class Target:
    id: str
    asin: str
    site: str
    label: str
    example: bool = False
    zipcode: str | None = None
    url: str | None = None
    follow_seller_url: str | None = None
    our_seller: str | None = None
    product_detail: bool = True
    follow_seller: bool = True
    reviews: ReviewsConfig = field(default_factory=ReviewsConfig)
    keyword: QueryConfig = field(default_factory=QueryConfig)
    best_sellers: QueryConfig = field(default_factory=QueryConfig)


@dataclass
class Alerts:
    negative_review_percentage_points: float = 5
    new_critical_reviews: int = 2


@dataclass
class Watchlist:
    targets: list[Target]
    alerts: Alerts
    notes: str = ""


def load_watchlist(path: str | Path) -> Watchlist:
    file_path = Path(path)
    try:
        raw = json.loads(file_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ConfigError(f"Watch list not found: {file_path}") from exc
    except json.JSONDecodeError as exc:
        raise ConfigError(f"Watch list is not valid JSON: {exc}") from exc
    if not isinstance(raw, dict):
        raise ConfigError("Watch list must be a JSON object.")
    _reject_secrets(raw)
    alerts = _alerts(raw.get("alerts") or {})
    targets_raw = raw.get("targets")
    if not isinstance(targets_raw, list) or not targets_raw:
        raise ConfigError("Watch list needs a non-empty targets array.")
    targets = [_target(item, index) for index, item in enumerate(targets_raw, start=1)]
    ids = [item.id for item in targets]
    if len(ids) != len(set(ids)):
        raise ConfigError("Target ids must be unique.")
    return Watchlist(targets=targets, alerts=alerts, notes=str(raw.get("notes") or ""))


def load_dotenv(path: str | Path = ".env") -> None:
    file_path = Path(path)
    if not file_path.exists():
        return
    for line in file_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def _reject_secrets(raw: dict) -> None:
    blocked = {
        "api_key",
        "token",
        "password",
        "webhook_url",
        "authorization",
        "smtp_password",
        "feishu_webhook_url",
        "wecom_webhook_url",
        "apprise_urls",
    }
    found = sorted(blocked & {str(key).lower() for key in raw})
    if found:
        raise ConfigError(
            "Do not store secrets in the watch list ("
            + ", ".join(found)
            + "). Put the API key and notification secrets in the environment. See .env.example."
        )


def _alerts(raw: dict) -> Alerts:
    if not isinstance(raw, dict):
        raise ConfigError("alerts must be an object.")
    points = raw.get("negative_review_percentage_points", 5)
    count = raw.get("new_critical_reviews", 2)
    try:
        points_value = float(points)
        count_value = int(count)
    except (TypeError, ValueError) as exc:
        raise ConfigError("Alert thresholds must be numbers.") from exc
    if points_value < 0 or count_value < 1:
        raise ConfigError("Alert thresholds must be a non-negative point gap and a count of at least 1.")
    return Alerts(negative_review_percentage_points=points_value, new_critical_reviews=count_value)


def _target(raw: dict, index: int) -> Target:
    if not isinstance(raw, dict):
        raise ConfigError(f"Target {index} must be an object.")
    asin = str(raw.get("asin") or "").strip().upper()
    if not ASIN_RE.match(asin):
        raise ConfigError(f"Target {index} asin must be 10 letters or digits.")
    site = str(raw.get("site") or "").strip()
    if site not in SCRAPER_SITES:
        raise ConfigError(
            f"Target {index} site {site!r} is not one of the documented marketplaces: "
            + ", ".join(SCRAPER_SITES)
        )
    target_id = str(raw.get("id") or f"{site}-{asin}").strip()
    if not target_id:
        raise ConfigError(f"Target {index} needs an id.")
    url = _optional_url(raw.get("url"), f"Target {index} url")
    follow_url = _optional_url(raw.get("follow_seller_url"), f"Target {index} follow_seller_url")
    reviews = _reviews(raw.get("reviews") or {}, index)
    keyword = _query(raw.get("keyword") or {}, index, "keyword")
    best_sellers = _query(raw.get("best_sellers") or {}, index, "best_sellers")
    product_detail = bool(raw.get("product_detail", True))
    follow_seller = bool(raw.get("follow_seller", True))
    if not any((product_detail, follow_seller, reviews.enabled, keyword.enabled, best_sellers.enabled)):
        raise ConfigError(f"Target {index} does not enable any fetch.")
    zipcode = raw.get("zipcode")
    if zipcode is not None:
        zipcode = str(zipcode).strip() or None
    our_seller = raw.get("our_seller")
    if our_seller is not None:
        our_seller = str(our_seller).strip() or None
    return Target(
        id=target_id,
        asin=asin,
        site=site,
        label=str(raw.get("label") or asin),
        example=bool(raw.get("example", False)),
        zipcode=zipcode,
        url=url,
        follow_seller_url=follow_url,
        our_seller=our_seller,
        product_detail=product_detail,
        follow_seller=follow_seller,
        reviews=reviews,
        keyword=keyword,
        best_sellers=best_sellers,
    )


def _reviews(raw: dict, index: int) -> ReviewsConfig:
    if not isinstance(raw, dict):
        raise ConfigError(f"Target {index} reviews must be an object.")
    page_count = raw.get("page_count", 1)
    try:
        page_count = int(page_count)
    except (TypeError, ValueError) as exc:
        raise ConfigError(f"Target {index} reviews.page_count must be an integer.") from exc
    if page_count < 1 or page_count > 10:
        raise ConfigError(f"Target {index} reviews.page_count must be from 1 to 10.")
    filter_by_star = str(raw.get("filter_by_star") or "all_stars")
    sort_by = str(raw.get("sort_by") or "recent")
    format_type = str(raw.get("format_type") or "current_format")
    media_type = str(raw.get("media_type") or "all_contents")
    if filter_by_star not in REVIEW_STAR_FILTERS:
        raise ConfigError(f"Target {index} reviews.filter_by_star is not a documented value.")
    if sort_by not in REVIEW_SORTS:
        raise ConfigError(f"Target {index} reviews.sort_by is not a documented value.")
    if format_type not in REVIEW_FORMAT_TYPES:
        raise ConfigError(f"Target {index} reviews.format_type is not a documented value.")
    if media_type not in REVIEW_MEDIA_TYPES:
        raise ConfigError(f"Target {index} reviews.media_type is not a documented value.")
    keyword = raw.get("filter_by_keyword")
    return ReviewsConfig(
        enabled=bool(raw.get("enabled", False)),
        page_count=page_count,
        filter_by_star=filter_by_star,
        sort_by=sort_by,
        format_type=format_type,
        media_type=media_type,
        filter_by_keyword=str(keyword).strip() if keyword else None,
    )


def _query(raw: dict, index: int, name: str) -> QueryConfig:
    if not isinstance(raw, dict):
        raise ConfigError(f"Target {index} {name} must be an object.")
    enabled = bool(raw.get("enabled", False))
    content = raw.get("content")
    url = _optional_url(raw.get("url"), f"Target {index} {name}.url")
    content_text = str(content).strip() if content else None
    if enabled and not content_text and not url:
        raise ConfigError(f"Target {index} {name} needs content or url when enabled.")
    return QueryConfig(enabled=enabled, content=content_text, url=url)


def _optional_url(value, label: str) -> str | None:
    if value is None or value == "":
        return None
    text = str(value).strip()
    if not text.startswith("https://") and not text.startswith("http://"):
        raise ConfigError(f"{label} must be an http(s) URL.")
    return text
