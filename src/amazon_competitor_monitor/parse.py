"""Turn documented scrape envelopes into the snapshot sections we diff."""

from __future__ import annotations

import json
from typing import Any

from amazon_competitor_monitor.constants import (
    FOLLOW_SELLER_FIELDS,
    PRODUCT_FIELDS,
    REVIEW_FIELDS,
)


def unwrap_blocks(body: dict) -> list[dict]:
    data = body.get("data") if isinstance(body, dict) else None
    raw = []
    if isinstance(data, dict):
        raw = data.get("json") or []
    blocks: list[dict] = []
    if not isinstance(raw, list):
        return blocks
    for item in raw:
        if isinstance(item, str):
            try:
                item = json.loads(item)
            except json.JSONDecodeError:
                continue
        if isinstance(item, dict):
            blocks.append(item)
    return blocks


def call_meta(body: dict) -> dict:
    data = body.get("data") if isinstance(body, dict) else {}
    if not isinstance(data, dict):
        data = {}
    return {
        "code": body.get("code"),
        "message": body.get("message"),
        "pointCost": body.get("pointCost"),
        "taskId": data.get("taskId"),
    }


def normalize_product(record: dict | None) -> dict | None:
    if not isinstance(record, dict):
        return None
    product: dict[str, Any] = {}
    for field in PRODUCT_FIELDS:
        if field not in record:
            continue
        product[field] = _clean_product_field(field, record[field])
    return product


def normalize_offers(items: list) -> list[dict]:
    offers = []
    for item in items:
        if not isinstance(item, dict):
            continue
        offer = {}
        for field in FOLLOW_SELLER_FIELDS:
            if field in item:
                offer[field] = item[field]
        if offer:
            offers.append(offer)
    return offers


def normalize_reviews(results: list) -> list[dict]:
    reviews = []
    for item in results:
        if not isinstance(item, dict) or not item.get("reviewId"):
            continue
        review = {field: item.get(field) for field in REVIEW_FIELDS}
        reviews.append(review)
    return reviews


def product_section(body: dict, *, asin: str) -> dict:
    meta = call_meta(body)
    if body.get("code") != 0:
        return {"ok": False, "skipped": False, **meta, "product": None}
    results = _collect(body, "results")
    chosen = None
    for record in results:
        if str(record.get("asin") or "").upper() == asin.upper():
            chosen = record
            break
    if chosen is None and results:
        chosen = results[0]
    product = normalize_product(chosen)
    return {"ok": product is not None, "skipped": False, **meta, "product": product}


def follow_section(body: dict) -> dict:
    meta = call_meta(body)
    if body.get("code") != 0:
        return {"ok": False, "skipped": False, **meta, "items": None}
    items = normalize_offers(_collect(body, "items"))
    return {"ok": True, "skipped": False, **meta, "items": items}


def review_section(body: dict) -> dict:
    meta = call_meta(body)
    if body.get("code") != 0:
        return {"ok": False, "skipped": False, **meta, "totalReviews": None, "results": None}
    total = None
    results: list = []
    for block in unwrap_blocks(body):
        data = block.get("data") if isinstance(block.get("data"), dict) else {}
        if total is None and data.get("totalReviews") not in (None, ""):
            total = data.get("totalReviews")
        for item in data.get("results") or []:
            if isinstance(item, dict):
                results.append(item)
    return {
        "ok": True,
        "skipped": False,
        **meta,
        "totalReviews": total or "",
        "results": normalize_reviews(results),
    }


def listing_section(body: dict, *, asin: str, fields: tuple[str, ...]) -> dict:
    meta = call_meta(body)
    if body.get("code") != 0:
        return {"ok": False, "skipped": False, **meta, "match": None}
    match = None
    for record in _collect(body, "results"):
        if str(record.get("asin") or "").upper() == asin.upper():
            match = {field: record.get(field) for field in fields if field in record}
            match["asin"] = record.get("asin")
            break
    return {"ok": True, "skipped": False, **meta, "match": match}


def skipped_section() -> dict:
    return {"ok": True, "skipped": True}


def _collect(body: dict, key: str) -> list[dict]:
    found: list[dict] = []
    for block in unwrap_blocks(body):
        data = block.get("data") if isinstance(block.get("data"), dict) else {}
        for item in data.get(key) or []:
            if isinstance(item, dict):
                found.append(item)
    return found


def _clean_product_field(field: str, value: Any) -> Any:
    if field == "seller" and isinstance(value, dict):
        return {
            "name": value.get("name"),
            "id": value.get("id"),
            "link": value.get("link"),
            "hasLink": value.get("hasLink"),
        }
    if field == "delivery" and isinstance(value, dict):
        cleaned = {}
        if "deliveryTime" in value:
            cleaned["deliveryTime"] = value.get("deliveryTime")
        if "fastestDelivery" in value:
            cleaned["fastestDelivery"] = value.get("fastestDelivery")
        return cleaned
    if field == "strikethroughPrice" and isinstance(value, dict):
        cleaned = {"key": value.get("key"), "value": value.get("value")}
        if "tip" in value:
            cleaned["tip"] = value.get("tip")
        return cleaned
    if field == "bestSellersRankItems" and isinstance(value, list):
        items = []
        for item in value:
            if isinstance(item, dict):
                items.append({"link": item.get("link"), "text": item.get("text")})
        return items
    if field == "ratingDistribution" and isinstance(value, list):
        items = []
        for item in value:
            if isinstance(item, dict):
                items.append({"star": item.get("star"), "percentage": item.get("percentage")})
        return items
    return value
