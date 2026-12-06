"""Alert text and the structured payload a CRM or webhook can store.

The same message feeds every channel. `text` is the plain-language body.
`alerts` groups one watched ASIN. `changes` stays the flat field list.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


KIND_LABEL = {
    "featured_offer_lost": "featured offer lost",
    "featured_offer_gained": "featured offer gained",
    "featured_offer_changed": "featured offer changed",
    "price_drop": "price drop",
    "price_rise": "price rise",
    "price_changed": "price text changed",
    "strikethrough_price_changed": "strikethrough price",
    "follow_seller_appeared": "new follow seller",
    "follow_seller_left": "follow seller left",
    "follow_seller_price_changed": "follow-seller price",
    "bsr_declined": "BSR decline",
    "bsr_improved": "BSR improvement",
    "bsr_changed": "BSR text changed",
    "negative_review_spike": "negative-review spike",
    "new_critical_reviews": "new critical reviews",
    "star_changed": "star rating",
    "rating_changed": "rating count",
    "seller_changed": "seller",
    "stock_changed": "stock",
    "keyword_rank_changed": "keyword rank",
    "keyword_presence_changed": "keyword presence",
    "best_seller_rank_changed": "Best Sellers page rank",
    "best_seller_presence_changed": "Best Sellers page presence",
    "delivery_changed": "delivery",
    "shipper_changed": "shipper",
    "sales_changed": "sales text",
    "follow_seller_summary_changed": "follow-seller summary",
    "category_changed": "category",
    "parent_asin_changed": "parent ASIN",
}


@dataclass
class Suggestion:
    kind: str
    label: str
    field: str
    text: str

    def as_dict(self) -> dict:
        return {"kind": self.kind, "label": self.label, "field": self.field, "text": self.text}


@dataclass
class TargetAlert:
    target_id: str
    asin: str
    site: str
    label: str
    watched: str
    fields: list[str]
    summary: str
    suggestions: list[Suggestion] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {
            "target_id": self.target_id,
            "asin": self.asin,
            "site": self.site,
            "label": self.label,
            "watched": self.watched,
            "fields": list(self.fields),
            "summary": self.summary,
            "suggestions": [item.as_dict() for item in self.suggestions],
        }


@dataclass
class AlertMessage:
    example: bool
    generated_at: str
    changes: list[dict]
    alerts: list[TargetAlert]

    def text(self) -> str:
        noun = "ASIN" if len(self.alerts) == 1 else "ASINs"
        lines = [
            f"Amazon competitor monitor: {len(self.changes)} change(s) across {len(self.alerts)} {noun}."
        ]
        if self.example:
            lines.append("EXAMPLE DATA. This alert was built from fixtures, not a live fetch.")
        lines.append("")
        for alert in self.alerts:
            lines.append(f"Watched: {alert.watched}")
            lines.append("Fields: " + ", ".join(alert.fields))
            lines.append(f"Summary: {alert.summary}")
            for suggestion in alert.suggestions:
                lines.append(f"Suggestion ({suggestion.label}): {suggestion.text}")
            lines.append("")
        lines.append(
            "Suggestions are a first pass for whoever is watching the ASIN. "
            "They are not an Amazon policy call, and they do not promise the outcome."
        )
        return "\n".join(lines).rstrip() + "\n"

    def subject(self) -> str:
        prefix = "[example] " if self.example else ""
        noun = "ASIN" if len(self.alerts) == 1 else "ASINs"
        return (
            f"{prefix}Amazon competitor monitor: {len(self.changes)} change(s) "
            f"across {len(self.alerts)} {noun}"
        )

    def to_payload(self) -> dict:
        return {
            "text": self.text(),
            "source": "amazon-competitor-monitor",
            "example": self.example,
            "generated_at": self.generated_at,
            "change_count": len(self.changes),
            "changes": self.changes,
            "alerts": [alert.as_dict() for alert in self.alerts],
        }


def build_message(changes: list[dict], *, example: bool, generated_at: str) -> AlertMessage:
    grouped: dict[tuple, list[dict]] = {}
    order: list[tuple] = []
    for change in changes:
        key = (
            str(change.get("target_id") or ""),
            str(change.get("asin") or ""),
            str(change.get("site") or ""),
            str(change.get("label") or change.get("asin") or ""),
        )
        if key not in grouped:
            grouped[key] = []
            order.append(key)
        grouped[key].append(change)
    alerts = [_target_alert(key, grouped[key]) for key in order]
    return AlertMessage(example=example, generated_at=generated_at, changes=list(changes), alerts=alerts)


def fit_text(text: str, limit_bytes: int) -> str:
    """Cut a chat body on a character boundary so a bot limit does not drop the POST."""
    raw = text.encode("utf-8")
    if len(raw) <= limit_bytes:
        return text
    note = "\n… Truncated for this channel. The run report and the webhook JSON keep the full alert."
    budget = limit_bytes - len(note.encode("utf-8"))
    if budget < 80:
        budget = limit_bytes
        note = ""
    clipped = raw[:budget].decode("utf-8", errors="ignore").rstrip()
    return clipped + note


def _target_alert(key: tuple, items: list[dict]) -> TargetAlert:
    target_id, asin, site, label = key
    fields: list[str] = []
    summaries: list[str] = []
    suggestions: list[Suggestion] = []
    seen_suggestions: set[tuple[str, str]] = set()
    for item in items:
        field_name = str(item.get("field") or "")
        if field_name and field_name not in fields:
            fields.append(field_name)
        summary = str(item.get("summary") or "").strip()
        if summary:
            summaries.append(summary)
        text = str(item.get("next") or "").strip()
        kind = str(item.get("kind") or "")
        marker = (kind, text)
        if text and marker not in seen_suggestions:
            seen_suggestions.add(marker)
            suggestions.append(
                Suggestion(
                    kind=kind,
                    label=KIND_LABEL.get(kind, kind.replace("_", " ") or "change"),
                    field=field_name,
                    text=text,
                )
            )
    watched = " · ".join(part for part in (label, asin, site) if part)
    return TargetAlert(
        target_id=target_id,
        asin=asin,
        site=site,
        label=label,
        watched=watched,
        fields=fields,
        summary=" ".join(summaries),
        suggestions=suggestions,
    )


def suggestion_text(change: dict[str, Any]) -> str:
    return str(change.get("next") or "")
