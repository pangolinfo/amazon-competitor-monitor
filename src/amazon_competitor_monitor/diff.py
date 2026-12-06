"""Field-level diffs between two normalized snapshots.

Snapshots are example fixtures or live parses. A section is compared only when
both sides were fetched successfully. A failed call does not look like a wipe.
"""

from __future__ import annotations

import re
from typing import Any

KIND_ORDER = (
    "featured_offer_lost",
    "featured_offer_gained",
    "featured_offer_changed",
    "price_drop",
    "price_rise",
    "price_changed",
    "strikethrough_price_changed",
    "follow_seller_appeared",
    "follow_seller_left",
    "follow_seller_price_changed",
    "bsr_declined",
    "bsr_improved",
    "bsr_changed",
    "negative_review_spike",
    "new_critical_reviews",
    "star_changed",
    "rating_changed",
    "seller_changed",
    "stock_changed",
    "keyword_rank_changed",
    "keyword_presence_changed",
    "best_seller_rank_changed",
    "best_seller_presence_changed",
    "delivery_changed",
    "shipper_changed",
    "sales_changed",
    "follow_seller_summary_changed",
    "category_changed",
    "parent_asin_changed",
)

NEXT_STEP = {
    "featured_offer_lost": "Your seller is no longer the featured offer. Compare your price, delivery, and seller record with the row that has isFeatured, then decide whether to match the price, change shipping, or leave it. Matching does not guarantee the featured offer comes back.",
    "featured_offer_gained": "Your seller holds the featured offer now. Check that the price and delivery are what you meant to run before you put more spend behind this ASIN.",
    "featured_offer_changed": "The featured seller changed. Read the new row's price and delivery and decide if you need to respond. The API flag is isFeatured. There is no separate Buy Box field.",
    "price_drop": "A price fell. See whether it is the featured offer, a strikethrough change, or one follow-seller row. Decide to hold, match, or wait for the next run. Do not describe it as a discount until you have read strikethroughPrice beside it.",
    "price_rise": "A price went up. Check whether the featured offer moved with it and whether a cheaper follow seller is still listed before you change your own price.",
    "price_changed": "The price string changed but it did not parse as a number. Read the raw value before you treat it as a cut or an increase.",
    "strikethrough_price_changed": "The strikethrough price changed. Read it beside the current price before you call the gap a discount or match it.",
    "follow_seller_appeared": "A new follow seller is on the ASIN. Read that row's price, condition, and shipping. A cheaper offer can sit there without taking isFeatured, so decide from the row, not just from the fact that it appeared.",
    "follow_seller_left": "A follow seller is missing from this successful response. Confirm the offer is gone before you treat it as an exit. A failed request does not produce this alert.",
    "follow_seller_price_changed": "That follow seller changed price. Compare the new price with the featured offer and decide whether the featured row is still the one that matters.",
    "bsr_declined": "Best Sellers Rank got worse, which means a larger number. Confirm the category in bestSellersRankItems, then look at price and recent reviews before you change ads. This snapshot does not say why the rank moved.",
    "bsr_improved": "Best Sellers Rank got better, which means a smaller number. Confirm the category before you treat it as a demand shift or raise spend.",
    "bsr_changed": "Best Sellers Rank text changed and the rank number did not parse. Read the text before you call the move better or worse.",
    "negative_review_spike": "The 1-star or 2-star share in ratingDistribution jumped. Read the recent low-star reviews before you edit the listing or reply in public. This is not a policy judgment, and it does not mean a review will be removed.",
    "new_critical_reviews": "New 1-star or 2-star review ids showed up. Read them before you reply. The snapshot stores review id, star, title, and date, not a recommended public answer.",
    "star_changed": "Star rating moved. Read it with ratingDistribution and the rating count so a small swing in a thin sample is not treated as a product failure.",
    "rating_changed": "The rating count moved. Use it as context for the star and any review spike before you change the listing.",
    "seller_changed": "The seller on the product-detail response changed. Check it against the follow-seller row with isFeatured before you assume the featured offer moved.",
    "stock_changed": "Stock text changed. Read inStock and delivery, then decide whether to pause ads or change replenishment. The string is not a warehouse quantity.",
    "keyword_rank_changed": "Rank moved on the one keyword page this run requested. Decide from that page. It is not the whole search result.",
    "keyword_presence_changed": "The ASIN appeared or disappeared on the one keyword page this run requested. Check that page before you change bids.",
    "best_seller_rank_changed": "Rank moved on the one Best Sellers page this run requested. That is not the product-detail Best Sellers Rank unless you also compared bestSellersRankItems.",
    "best_seller_presence_changed": "The ASIN appeared or disappeared on the one Best Sellers page this run requested. Confirm that page before you treat it as a catalog-wide change.",
    "delivery_changed": "Delivery text changed. It depends on the postal code, so compare only runs that used the same zipcode before you decide the customer promise is wrong.",
    "shipper_changed": "The shipper changed. See whether it matches the featured offer before you assume fulfillment changed.",
    "sales_changed": "The sales string on product detail changed. Read the raw text. It is not a verified unit count.",
    "follow_seller_summary_changed": "The followSeller string on product detail changed. Prices and isFeatured come from the Follow Seller API. Decide from those rows, not from this string alone.",
    "category_changed": "category_name changed. It is the last breadcrumb on product detail. Confirm the category before you compare Best Sellers Rank across runs.",
    "parent_asin_changed": "The parent ASIN changed. Confirm you are still comparing the same variation family before you act on price or reviews.",
}


def diff_snapshots(before: dict | None, after: dict, alerts: dict | None = None) -> list[dict]:
    if not before:
        return []
    settings = {
        "negative_review_percentage_points": 5,
        "new_critical_reviews": 2,
    }
    if alerts:
        settings.update(alerts)
    changes: list[dict] = []
    changes.extend(_product_changes(before, after))
    changes.extend(_offer_changes(before, after))
    changes.extend(_review_changes(before, after, settings))
    changes.extend(_listing_changes(before, after, "keyword", "rank", "keyword_rank_changed", "keyword_presence_changed"))
    changes.extend(
        _listing_changes(
            before,
            after,
            "best_sellers",
            "rank",
            "best_seller_rank_changed",
            "best_seller_presence_changed",
        )
    )
    order = {kind: index for index, kind in enumerate(KIND_ORDER)}
    changes.sort(key=lambda item: (order.get(item["kind"], 100), item["field"]))
    return changes


def _product_changes(before: dict, after: dict) -> list[dict]:
    left = _ready_product(before)
    right = _ready_product(after)
    if left is None or right is None:
        return []
    changes = []
    changes.extend(_price_change(before, after, left.get("price"), right.get("price")))
    if _strike_changed(left.get("strikethroughPrice"), right.get("strikethroughPrice")):
        changes.append(
            _change(
                after,
                kind="strikethrough_price_changed",
                field="strikethroughPrice",
                before=_show_strike(left.get("strikethroughPrice")),
                after=_show_strike(right.get("strikethroughPrice")),
                summary=(
                    "Strikethrough price changed from "
                    f"{_show_strike(left.get('strikethroughPrice'))} to {_show_strike(right.get('strikethroughPrice'))}."
                ),
            )
        )
    if _text(left.get("inStock")) != _text(right.get("inStock")):
        changes.append(
            _change(
                after,
                kind="stock_changed",
                field="inStock",
                before=_text(left.get("inStock")),
                after=_text(right.get("inStock")),
                summary=f"Stock text changed from {_text(left.get('inStock')) or 'empty'} to {_text(right.get('inStock')) or 'empty'}.",
            )
        )
    left_star = _number(left.get("star"))
    right_star = _number(right.get("star"))
    if left_star is not None and right_star is not None and left_star != right_star:
        changes.append(
            _change(
                after,
                kind="star_changed",
                field="star",
                before=left.get("star"),
                after=right.get("star"),
                summary=f"Star rating moved from {left.get('star')} to {right.get('star')}.",
            )
        )
    left_count = _digits(left.get("rating"))
    right_count = _digits(right.get("rating"))
    if left_count is not None and right_count is not None and left_count != right_count:
        changes.append(
            _change(
                after,
                kind="rating_changed",
                field="rating",
                before=left.get("rating"),
                after=right.get("rating"),
                summary=f"Rating count moved from {left.get('rating')} to {right.get('rating')}.",
            )
        )
    if _seller_identity(left.get("seller")) != _seller_identity(right.get("seller")):
        changes.append(
            _change(
                after,
                kind="seller_changed",
                field="seller",
                before=_seller_name(left.get("seller")),
                after=_seller_name(right.get("seller")),
                summary=(
                    "Product-detail seller changed from "
                    f"{_seller_name(left.get('seller')) or 'empty'} to {_seller_name(right.get('seller')) or 'empty'}."
                ),
            )
        )
    changes.extend(_bsr_changes(before, after, left, right))
    if _text(left.get("followSeller")) != _text(right.get("followSeller")):
        changes.append(
            _change(
                after,
                kind="follow_seller_summary_changed",
                field="followSeller",
                before=_text(left.get("followSeller")),
                after=_text(right.get("followSeller")),
                summary="Product-detail followSeller text changed.",
            )
        )
    if _text(left.get("shipper")) != _text(right.get("shipper")):
        changes.append(
            _change(
                after,
                kind="shipper_changed",
                field="shipper",
                before=_text(left.get("shipper")),
                after=_text(right.get("shipper")),
                summary=f"Shipper changed from {_text(left.get('shipper')) or 'empty'} to {_text(right.get('shipper')) or 'empty'}.",
            )
        )
    if _delivery_text(left.get("delivery")) != _delivery_text(right.get("delivery")):
        changes.append(
            _change(
                after,
                kind="delivery_changed",
                field="delivery",
                before=_delivery_text(left.get("delivery")),
                after=_delivery_text(right.get("delivery")),
                summary="Delivery text changed.",
            )
        )
    if _text(left.get("sales")) != _text(right.get("sales")):
        changes.append(
            _change(
                after,
                kind="sales_changed",
                field="sales",
                before=_text(left.get("sales")),
                after=_text(right.get("sales")),
                summary=f"Sales text changed from {_text(left.get('sales')) or 'empty'} to {_text(right.get('sales')) or 'empty'}.",
            )
        )
    if _text(left.get("category_name")) != _text(right.get("category_name")):
        changes.append(
            _change(
                after,
                kind="category_changed",
                field="category_name",
                before=_text(left.get("category_name")),
                after=_text(right.get("category_name")),
                summary=(
                    "Category name changed from "
                    f"{_text(left.get('category_name')) or 'empty'} to {_text(right.get('category_name')) or 'empty'}."
                ),
            )
        )
    if _text(left.get("parentAsin")) != _text(right.get("parentAsin")):
        changes.append(
            _change(
                after,
                kind="parent_asin_changed",
                field="parentAsin",
                before=_text(left.get("parentAsin")),
                after=_text(right.get("parentAsin")),
                summary=f"Parent ASIN changed from {_text(left.get('parentAsin')) or 'empty'} to {_text(right.get('parentAsin')) or 'empty'}.",
            )
        )
    return changes


def _offer_changes(before: dict, after: dict) -> list[dict]:
    left = _ready_items(before)
    right = _ready_items(after)
    if left is None or right is None:
        return []
    changes = []
    left_featured = _featured(left)
    right_featured = _featured(right)
    left_name = _offer_seller(left_featured)
    right_name = _offer_seller(right_featured)
    ours = _norm(after.get("our_seller") or before.get("our_seller"))
    if left_name != right_name and (left_name or right_name):
        if ours and left_name == ours and right_name != ours:
            kind = "featured_offer_lost"
            summary = (
                f"Featured offer moved from {left_featured.get('soldBy')} "
                f"({left_featured.get('price') or 'no price'}) to "
                f"{right_featured.get('soldBy') if right_featured else 'none'} "
                f"({right_featured.get('price') if right_featured else 'no featured offer'})."
            )
        elif ours and right_name == ours and left_name != ours:
            kind = "featured_offer_gained"
            summary = f"Featured offer is now {right_featured.get('soldBy')} at {right_featured.get('price')}."
        else:
            kind = "featured_offer_changed"
            summary = (
                "Featured offer changed from "
                f"{left_name or 'none'} to {right_name or 'none'}."
            )
        changes.append(
            _change(
                after,
                kind=kind,
                field="followSeller.isFeatured",
                before=None if not left_featured else left_featured.get("soldBy"),
                after=None if not right_featured else right_featured.get("soldBy"),
                summary=" ".join(summary.split()),
            )
        )
    left_map = {_offer_key(item): item for item in left}
    right_map = {_offer_key(item): item for item in right}
    for key, item in right_map.items():
        if key not in left_map:
            changes.append(
                _change(
                    after,
                    kind="follow_seller_appeared",
                    field="followSeller.soldBy",
                    before=None,
                    after=_offer_label(item),
                    summary=f"A follow seller appeared: {_offer_label(item)}.",
                )
            )
        else:
            old_price = _text(left_map[key].get("price"))
            new_price = _text(item.get("price"))
            old_num = _price_number(old_price)
            new_num = _price_number(new_price)
            moved = (old_num is not None and new_num is not None and old_num != new_num) or (
                old_num is None and new_num is None and old_price != new_price
            )
            if moved:
                changes.append(
                    _change(
                        after,
                        kind="follow_seller_price_changed",
                        field="followSeller.price",
                        before=old_price,
                        after=new_price,
                        summary=f"{item.get('soldBy') or 'A follow seller'} changed offer price from {old_price or 'empty'} to {new_price or 'empty'}.",
                    )
                )
    for key, item in left_map.items():
        if key not in right_map:
            changes.append(
                _change(
                    after,
                    kind="follow_seller_left",
                    field="followSeller.soldBy",
                    before=_offer_label(item),
                    after=None,
                    summary=f"A follow seller is no longer listed: {_offer_label(item)}.",
                )
            )
    return changes


def _review_changes(before: dict, after: dict, settings: dict) -> list[dict]:
    changes = []
    left_product = _ready_product(before)
    right_product = _ready_product(after)
    if left_product is not None and right_product is not None:
        left_dist = _distribution(left_product.get("ratingDistribution"))
        right_dist = _distribution(right_product.get("ratingDistribution"))
        threshold = float(settings["negative_review_percentage_points"])
        for bucket, label in (("1", "1-star"), ("2", "2-star")):
            if bucket in left_dist and bucket in right_dist:
                delta = right_dist[bucket] - left_dist[bucket]
                if delta >= threshold:
                    changes.append(
                        _change(
                            after,
                            kind="negative_review_spike",
                            field=f"ratingDistribution.{bucket}",
                            before=f"{_trim(left_dist[bucket])}%",
                            after=f"{_trim(right_dist[bucket])}%",
                            summary=(
                                f"The {label} share in ratingDistribution rose from "
                                f"{_trim(left_dist[bucket])}% to {_trim(right_dist[bucket])}%."
                            ),
                        )
                    )
    left_reviews = _ready_reviews(before)
    right_reviews = _ready_reviews(after)
    if left_reviews is None or right_reviews is None:
        return changes
    seen = {item.get("reviewId") for item in left_reviews}
    fresh = []
    for item in right_reviews:
        review_id = item.get("reviewId")
        if review_id and review_id not in seen and _is_critical(item.get("star")):
            fresh.append(item)
    if len(fresh) >= int(settings["new_critical_reviews"]):
        shown = ", ".join(f"{item.get('reviewId')} ({item.get('star')})" for item in fresh)
        changes.append(
            _change(
                after,
                kind="new_critical_reviews",
                field="reviews",
                before=0,
                after=len(fresh),
                summary=f"{len(fresh)} new reviews with a 1-star or 2-star rating: {shown}.",
            )
        )
    return changes


def _listing_changes(before: dict, after: dict, section: str, rank_field: str, rank_kind: str, presence_kind: str) -> list[dict]:
    left = _ready_match(before, section)
    right = _ready_match(after, section)
    if left is _MISSING or right is _MISSING:
        return []
    if bool(left) != bool(right):
        summary = (
            f"ASIN is no longer on the returned {section.replace('_', ' ')} page."
            if left and not right
            else f"ASIN appeared on the returned {section.replace('_', ' ')} page at rank {right.get(rank_field)}."
        )
        return [
            _change(
                after,
                kind=presence_kind,
                field=f"{section}.{rank_field}",
                before=(left or {}).get(rank_field) if left else None,
                after=(right or {}).get(rank_field) if right else None,
                summary=summary,
            )
        ]
    if not left and not right:
        return []
    left_rank = _rank_number(left.get(rank_field))
    right_rank = _rank_number(right.get(rank_field))
    if left_rank is not None and right_rank is not None and left_rank != right_rank:
        return [
            _change(
                after,
                kind=rank_kind,
                field=f"{section}.{rank_field}",
                before=left.get(rank_field),
                after=right.get(rank_field),
                summary=(
                    f"Rank on the {section.replace('_', ' ')} page moved from "
                    f"{left.get(rank_field)} to {right.get(rank_field)}."
                ),
            )
        ]
    return []


def _bsr_changes(before: dict, after: dict, left: dict, right: dict) -> list[dict]:
    pairs = _align_bsr(left, right)
    changes = []
    for previous, current in pairs:
        previous_rank = _rank_number(previous)
        current_rank = _rank_number(current)
        if previous_rank is not None and current_rank is not None and previous_rank != current_rank:
            kind = "bsr_declined" if current_rank > previous_rank else "bsr_improved"
            direction = "worse" if kind == "bsr_declined" else "better"
            changes.append(
                _change(
                    after,
                    kind=kind,
                    field="bestSellersRankItems",
                    before=previous,
                    after=current,
                    summary=(
                        f"Best Sellers Rank moved from {previous} to {current}. "
                        f"A {'larger' if direction == 'worse' else 'smaller'} number is a {direction} rank."
                    ),
                )
            )
        elif previous != current and previous_rank is None:
            changes.append(
                _change(
                    after,
                    kind="bsr_changed",
                    field="bestSellersRank",
                    before=previous,
                    after=current,
                    summary="Best Sellers Rank text changed.",
                )
            )
    return changes


def _align_bsr(left: dict, right: dict) -> list[tuple[str, str]]:
    left_items = _bsr_items(left)
    right_items = _bsr_items(right)
    if left_items or right_items:
        right_by_key = {_bsr_key(item): item for item in right_items}
        pairs = []
        used = set()
        for item in left_items:
            key = _bsr_key(item)
            match = right_by_key.get(key)
            if match is not None:
                used.add(key)
                pairs.append((_text(item.get("text")), _text(match.get("text"))))
        return [(previous, current) for previous, current in pairs if previous or current]
    left_text = _text(left.get("bestSellersRank"))
    right_text = _text(right.get("bestSellersRank"))
    if left_text or right_text:
        return [(left_text, right_text)]
    return []


def _bsr_items(product: dict) -> list[dict]:
    items = product.get("bestSellersRankItems") or []
    return [item for item in items if isinstance(item, dict) and (item.get("text") or item.get("link"))]


def _bsr_key(item: dict) -> str:
    link = _text(item.get("link"))
    if link:
        return "link:" + link
    return "cat:" + _category_label(item.get("text"))


def _category_label(text: str | None) -> str:
    match = re.search(r"\bin\s+(.+?)(?:\s+\(|$)", _text(text))
    if not match:
        return ""
    return match.group(1).strip()


def _price_change(snapshot: dict, after: dict, before_price: Any, after_price: Any) -> list[dict]:
    before_text = _text(before_price)
    after_text = _text(after_price)
    before_num = _price_number(before_text)
    after_num = _price_number(after_text)
    if before_num is not None and after_num is not None:
        if before_num == after_num:
            return []
        kind = "price_drop" if after_num < before_num else "price_rise"
        verb = "fell" if kind == "price_drop" else "rose"
        summary = f"Price {verb} from {before_text} to {after_text}."
    elif before_text != after_text:
        kind = "price_changed"
        summary = f"Price text changed from {before_text or 'empty'} to {after_text or 'empty'}."
    else:
        return []
    return [
        _change(
            after,
            kind=kind,
            field="price",
            before=before_text,
            after=after_text,
            summary=summary,
        )
    ]


def _change(snapshot: dict, *, kind: str, field: str, before: Any, after: Any, summary: str) -> dict:
    return {
        "kind": kind,
        "field": field,
        "target_id": snapshot.get("target_id"),
        "asin": snapshot.get("asin"),
        "site": snapshot.get("site"),
        "label": snapshot.get("label") or snapshot.get("asin"),
        "before": before,
        "after": after,
        "summary": summary,
        "next": NEXT_STEP.get(kind, ""),
        "example": bool(snapshot.get("example")),
    }


def _ready_product(snapshot: dict) -> dict | None:
    section = snapshot.get("product_detail") or {}
    if not section.get("ok") or section.get("skipped"):
        return None
    product = section.get("product")
    return product if isinstance(product, dict) else None


def _ready_items(snapshot: dict) -> list[dict] | None:
    section = snapshot.get("follow_seller") or {}
    if not section.get("ok") or section.get("skipped"):
        return None
    items = section.get("items")
    if items is None:
        return None
    return [item for item in items if isinstance(item, dict)]


def _ready_reviews(snapshot: dict) -> list[dict] | None:
    section = snapshot.get("reviews") or {}
    if not section.get("ok") or section.get("skipped"):
        return None
    results = section.get("results")
    if results is None:
        return None
    return [item for item in results if isinstance(item, dict)]


_MISSING = object()


def _ready_match(snapshot: dict, section_name: str):
    section = snapshot.get(section_name) or {}
    if not section or section.get("skipped"):
        return _MISSING
    if not section.get("ok"):
        return _MISSING
    return section.get("match")


def _featured(items: list[dict]) -> dict | None:
    for item in items:
        if item.get("isFeatured") is True:
            return item
    return None


def _offer_seller(item: dict | None) -> str:
    if not item:
        return ""
    return _norm(item.get("soldBy"))


def _offer_key(item: dict) -> tuple[str, str, str]:
    return (_norm(item.get("soldBy")), _norm(item.get("options")), _norm(item.get("shipsFrom")))


def _offer_label(item: dict) -> str:
    parts = [item.get("soldBy") or "Unknown seller", item.get("price") or "no price"]
    if item.get("options"):
        parts.append(str(item.get("options")))
    return " · ".join(parts)


def _seller_identity(seller: Any) -> tuple[str, str]:
    if not isinstance(seller, dict):
        return (_norm(seller), "")
    return (_norm(seller.get("name")), _norm(seller.get("id")))


def _seller_name(seller: Any) -> str:
    if isinstance(seller, dict):
        return _text(seller.get("name"))
    return _text(seller)


def _distribution(items: Any) -> dict[str, float]:
    found = {}
    if not isinstance(items, list):
        return found
    for item in items:
        if not isinstance(item, dict):
            continue
        match = re.search(r"(\d)", str(item.get("star") or ""))
        percent = re.search(r"(\d+(?:\.\d+)?)", str(item.get("percentage") or ""))
        if match and percent:
            found[match.group(1)] = float(percent.group(1))
    return found


def _is_critical(star: Any) -> bool:
    value = _number(star)
    return value is not None and value <= 2


def _strike_changed(left: Any, right: Any) -> bool:
    return _show_strike(left) != _show_strike(right)


def _show_strike(value: Any) -> str:
    if not value:
        return "none"
    if isinstance(value, dict):
        key = _text(value.get("key"))
        amount = _text(value.get("value"))
        if key and amount:
            return f"{key} {amount}"
        return amount or key or "none"
    return _text(value) or "none"


def _delivery_text(value: Any) -> str:
    if not isinstance(value, dict):
        return _text(value)
    return " | ".join(
        part
        for part in (_text(value.get("deliveryTime")), _text(value.get("fastestDelivery")))
        if part
    )


def _price_number(value: str) -> float | None:
    if not value:
        return None
    cleaned = re.sub(r"[^\d,.\-]", "", value)
    if not cleaned or cleaned in {"-", ".", ",", "-."}:
        return None
    if "," in cleaned and "." in cleaned:
        if cleaned.rfind(",") > cleaned.rfind("."):
            cleaned = cleaned.replace(".", "").replace(",", ".")
        else:
            cleaned = cleaned.replace(",", "")
    elif "," in cleaned:
        parts = cleaned.split(",")
        if len(parts[-1]) == 2 and len(parts) <= 2:
            cleaned = cleaned.replace(",", ".")
        else:
            cleaned = cleaned.replace(",", "")
    try:
        return float(cleaned)
    except ValueError:
        return None


def _rank_number(value: Any) -> int | None:
    match = re.search(r"#?\s*([\d][\d.,]*)", _text(value))
    if not match:
        return None
    digits = re.sub(r"[^\d]", "", match.group(1))
    return int(digits) if digits else None


def _number(value: Any) -> float | None:
    match = re.search(r"(\d+(?:\.\d+)?)", _text(value))
    if not match:
        return None
    return float(match.group(1))


def _digits(value: Any) -> int | None:
    digits = re.sub(r"[^\d]", "", _text(value))
    return int(digits) if digits else None


def _text(value: Any) -> str:
    if value is None:
        return ""
    return " ".join(str(value).split())


def _norm(value: Any) -> str:
    return _text(value).casefold()


def _trim(value: float) -> str:
    if value == int(value):
        return str(int(value))
    return str(value)
