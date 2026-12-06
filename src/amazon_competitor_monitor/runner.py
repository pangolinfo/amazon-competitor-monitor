"""Collect one watch list, diff it against the previous snapshot, notify."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from amazon_competitor_monitor.client import (
    Client,
    PangolinfoError,
    best_sellers_body,
    keyword_body,
    review_body,
)
from amazon_competitor_monitor.config import Target, Watchlist
from amazon_competitor_monitor.constants import ABORT_CODES
from amazon_competitor_monitor.diff import diff_snapshots
from amazon_competitor_monitor.notify import build_message, dispatch
from amazon_competitor_monitor.parse import (
    follow_section,
    listing_section,
    product_section,
    review_section,
    skipped_section,
)
from amazon_competitor_monitor.report import render_report
from amazon_competitor_monitor.store import SnapshotStore

KEYWORD_FIELDS = ("asin", "title", "price", "star", "rating", "sales", "rank", "sponsored", "spRank")
BEST_SELLER_FIELDS = ("asin", "rank", "title", "price", "star", "rating")


class RunAbort(Exception):
    def __init__(self, message: str, *, code: int | None = None):
        super().__init__(message)
        self.code = code


@dataclass
class RunResult:
    skipped: bool
    reason: str
    changes: list[dict] = field(default_factory=list)
    notices: list[dict] = field(default_factory=list)
    report: str = ""
    webhook_sent: bool = False
    notifications_sent: list[str] = field(default_factory=list)
    notification_errors: list[str] = field(default_factory=list)
    targets_fetched: int = 0


def run_watchlist(
    watchlist: Watchlist,
    *,
    client: Client | None,
    store: SnapshotStore,
    webhook_url: str | None = None,
    channels: list | None = None,
    allow_examples: bool = False,
    now: datetime | None = None,
) -> RunResult:
    stamp = (now or datetime.now(timezone.utc)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    live_targets = []
    skipped_examples = []
    for target in watchlist.targets:
        if target.example and not allow_examples:
            skipped_examples.append(target.id)
            continue
        live_targets.append(target)
    if not live_targets:
        reason = (
            "No live targets. Example targets were skipped and the API was not called: "
            + ", ".join(skipped_examples)
            + ". Copy the example watch list, replace the ASINs, and set example to false."
            if skipped_examples
            else "No targets to fetch."
        )
        return RunResult(skipped=True, reason=reason, report=reason + "\n")
    if client is None:
        raise RunAbort("A client is required for live targets.")

    changes: list[dict] = []
    notices: list[dict] = []
    example_output = False
    for target in live_targets:
        snapshot, target_notices = collect_target(client, target, captured_at=stamp)
        notices.extend(target_notices)
        example_output = example_output or bool(snapshot.get("example"))
        previous = store.latest(target.id)
        store.save(snapshot)
        alerts = {
            "negative_review_percentage_points": watchlist.alerts.negative_review_percentage_points,
            "new_critical_reviews": watchlist.alerts.new_critical_reviews,
        }
        changes.extend(diff_snapshots(previous, snapshot, alerts))

    report = render_report(changes, example=example_output, notices=notices)
    active = _notification_channels(webhook_url, channels)
    sent: list[str] = []
    errors: list[str] = []
    if changes and active:
        message = build_message(changes, example=example_output, generated_at=stamp)
        outcome = dispatch(active, message)
        sent = outcome.sent
        errors = outcome.errors
    return RunResult(
        skipped=False,
        reason="",
        changes=changes,
        notices=notices,
        report=report,
        webhook_sent="webhook" in sent,
        notifications_sent=sent,
        notification_errors=errors,
        targets_fetched=len(live_targets),
    )


def _notification_channels(webhook_url: str | None, channels: list | None) -> list:
    chosen = list(channels or [])
    if not webhook_url:
        return chosen
    for channel in chosen:
        if getattr(channel, "name", "") == "webhook" and getattr(channel, "url", None) == webhook_url:
            return chosen
    from amazon_competitor_monitor.notify.webhook import WebhookChannel

    chosen.append(WebhookChannel(webhook_url))
    return chosen


def collect_target(client: Client, target: Target, *, captured_at: str) -> tuple[dict, list[dict]]:
    notices: list[dict] = []
    snapshot = {
        "example": target.example,
        "captured_at": captured_at,
        "target_id": target.id,
        "asin": target.asin,
        "site": target.site,
        "label": target.label,
        "our_seller": target.our_seller,
        "product_detail": skipped_section() if not target.product_detail else None,
        "follow_seller": skipped_section() if not target.follow_seller else None,
        "reviews": skipped_section() if not target.reviews.enabled else None,
        "keyword": skipped_section() if not target.keyword.enabled else None,
        "best_sellers": skipped_section() if not target.best_sellers.enabled else None,
    }
    if target.product_detail:
        body = _call(
            client,
            "product_detail",
            target,
            notices,
            lambda: client.product_detail(
                asin=target.asin,
                site=target.site,
                url=target.url,
                zipcode=target.zipcode,
            ),
        )
        snapshot["product_detail"] = (
            product_section(body, asin=target.asin) if body is not None else _failed_section(notices[-1])
        )
    if target.follow_seller:
        body = _call(
            client,
            "follow_seller",
            target,
            notices,
            lambda: client.follow_seller(
                asin=target.asin,
                site=target.site,
                url=target.follow_seller_url,
                zipcode=target.zipcode,
            ),
        )
        snapshot["follow_seller"] = follow_section(body) if body is not None else _failed_section(notices[-1])
    if target.reviews.enabled:
        body = _call(
            client,
            "reviews",
            target,
            notices,
            lambda: client.reviews(
                review_body(
                    asin=target.asin,
                    site=target.site,
                    page_count=target.reviews.page_count,
                    filter_by_star=target.reviews.filter_by_star,
                    sort_by=target.reviews.sort_by,
                    format_type=target.reviews.format_type,
                    media_type=target.reviews.media_type,
                    filter_by_keyword=target.reviews.filter_by_keyword,
                )
            ),
        )
        snapshot["reviews"] = review_section(body) if body is not None else _failed_section(notices[-1])
    if target.keyword.enabled:
        body = _call(
            client,
            "keyword",
            target,
            notices,
            lambda: client.keyword(
                keyword_body(
                    site=target.site,
                    content=target.keyword.content,
                    url=target.keyword.url,
                    zipcode=target.zipcode,
                )
            ),
        )
        snapshot["keyword"] = (
            listing_section(body, asin=target.asin, fields=KEYWORD_FIELDS)
            if body is not None
            else _failed_section(notices[-1])
        )
    if target.best_sellers.enabled:
        body = _call(
            client,
            "best_sellers",
            target,
            notices,
            lambda: client.best_sellers(
                best_sellers_body(
                    site=target.site,
                    content=target.best_sellers.content,
                    url=target.best_sellers.url,
                    zipcode=target.zipcode,
                )
            ),
        )
        snapshot["best_sellers"] = (
            listing_section(body, asin=target.asin, fields=BEST_SELLER_FIELDS)
            if body is not None
            else _failed_section(notices[-1])
        )
    return snapshot, notices


def _call(client: Client, source: str, target: Target, notices: list[dict], func):
    try:
        body = func()
    except PangolinfoError as exc:
        notices.append(
            {
                "target_id": target.id,
                "source": source,
                "code": exc.code,
                "message": str(exc),
            }
        )
        return None
    code = body.get("code")
    if code in ABORT_CODES:
        raise RunAbort(
            f"{source} for {target.asin} returned {code}: {body.get('message')}",
            code=code,
        )
    if code != 0:
        notices.append(
            {
                "target_id": target.id,
                "source": source,
                "code": code,
                "message": body.get("message"),
            }
        )
    return body


def _failed_section(notice: dict) -> dict:
    return {
        "ok": False,
        "skipped": False,
        "code": notice.get("code"),
        "message": notice.get("message"),
        "product": None,
        "items": None,
        "results": None,
        "match": None,
    }
