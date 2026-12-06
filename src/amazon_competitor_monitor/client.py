"""HTTP client for the documented Pangolinfo scrape endpoints."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Callable

from amazon_competitor_monitor.constants import (
    API_BASE,
    FOLLOW_SELLER_PATH,
    RETRY_CODES,
    SCRAPE_PATH,
)

Transport = Callable[[urllib.request.Request, float], tuple[int, bytes]]


class PangolinfoError(Exception):
    def __init__(self, message: str, *, status: int | None = None, code: int | None = None):
        super().__init__(message)
        self.status = status
        self.code = code


def check_base_url(base_url: str) -> str:
    base = base_url.rstrip("/")
    host = base.split("://", 1)[-1].split("/", 1)[0]
    if host != "scrapeapi.pangolinfo.com" and not host.startswith("127.0.0.1") and host != "localhost":
        raise PangolinfoError(
            "Refusing API base "
            f"{base!r}. The documented base is {API_BASE}."
        )
    return base


def _urllib_transport(request: urllib.request.Request, timeout: float) -> tuple[int, bytes]:
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as exc:
        payload = exc.read()
        return exc.code, payload


class Client:
    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = API_BASE,
        timeout: float = 120,
        retries: int = 1,
        transport: Transport | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ):
        if not api_key or not api_key.strip():
            raise PangolinfoError("PANGOLINFO_API_KEY is empty.")
        self.api_key = api_key.strip()
        self.base_url = check_base_url(base_url)
        self.timeout = timeout
        self.retries = retries
        self.transport = transport or _urllib_transport
        self.sleep = sleep

    def product_detail(
        self,
        *,
        asin: str,
        site: str | None = None,
        url: str | None = None,
        zipcode: str | None = None,
    ) -> dict:
        return self.post(SCRAPE_PATH, product_detail_body(asin=asin, site=site, url=url, zipcode=zipcode))

    def follow_seller(
        self,
        *,
        asin: str,
        site: str | None = None,
        url: str | None = None,
        zipcode: str | None = None,
    ) -> dict:
        return self.post(FOLLOW_SELLER_PATH, follow_seller_body(asin=asin, site=site, url=url, zipcode=zipcode))

    def reviews(self, body: dict) -> dict:
        return self.post(SCRAPE_PATH, body)

    def keyword(self, body: dict) -> dict:
        return self.post(SCRAPE_PATH, body)

    def best_sellers(self, body: dict) -> dict:
        return self.post(SCRAPE_PATH, body)

    def post(self, path: str, body: dict) -> dict:
        if path not in (SCRAPE_PATH, FOLLOW_SELLER_PATH):
            raise PangolinfoError(f"Unsupported path {path}.")
        url = self.base_url + path
        data = json.dumps(body).encode("utf-8")
        request = urllib.request.Request(
            url,
            data=data,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": "amazon-competitor-monitor/0.1",
            },
            method="POST",
        )
        attempt = 0
        while True:
            attempt += 1
            try:
                status, raw = self.transport(request, self.timeout)
            except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
                if attempt <= self.retries:
                    self.sleep(1)
                    continue
                raise PangolinfoError(f"Request failed: {exc}") from exc
            try:
                parsed = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise PangolinfoError(f"Response was not JSON (HTTP {status}).", status=status) from exc
            if not isinstance(parsed, dict):
                raise PangolinfoError(f"Response JSON was not an object (HTTP {status}).", status=status)
            code = parsed.get("code")
            if status >= 400 and code not in RETRY_CODES:
                message = parsed.get("message") or f"HTTP {status}"
                raise PangolinfoError(str(message), status=status, code=code if isinstance(code, int) else None)
            if isinstance(code, int) and code in RETRY_CODES and attempt <= self.retries:
                self.sleep(1)
                continue
            return parsed


def product_detail_body(
    *,
    asin: str,
    site: str | None = None,
    url: str | None = None,
    zipcode: str | None = None,
) -> dict:
    body: dict = {"parserName": "amzProductDetail", "format": "json"}
    _attach_target(body, asin=asin, site=site, url=url, zipcode=zipcode, content_field="content")
    return body


def follow_seller_body(
    *,
    asin: str,
    site: str | None = None,
    url: str | None = None,
    zipcode: str | None = None,
) -> dict:
    # Follow seller takes the ASIN inside bizContext. `url` is the marketplace
    # site URL when used; `site` is the documented alternative.
    context: dict = {"asin": asin}
    if zipcode:
        context["zipcode"] = zipcode
    body: dict = {"bizContext": context}
    if url:
        body["url"] = url
    elif site:
        body["site"] = site
    else:
        raise PangolinfoError("Follow seller requires site or url.")
    return body


def review_body(
    *,
    asin: str,
    site: str,
    page_count: int = 1,
    filter_by_star: str = "all_stars",
    sort_by: str = "recent",
    format_type: str = "current_format",
    media_type: str = "all_contents",
    filter_by_keyword: str | None = None,
    url: str | None = None,
) -> dict:
    context: dict = {
        "bizKey": "review",
        "pageCount": page_count,
        "asin": asin,
        "filterByStar": filter_by_star,
        "sortBy": sort_by,
    }
    if filter_by_keyword:
        context["filterByKeyword"] = filter_by_keyword
    body: dict = {
        "parserName": "amzReviewV2",
        "format": "json",
        "formatType": format_type,
        "mediaType": media_type,
        "bizContext": context,
    }
    if url:
        body["url"] = url
    else:
        body["site"] = site
    return body


def keyword_body(
    *,
    site: str | None,
    content: str | None,
    url: str | None,
    zipcode: str | None,
) -> dict:
    body: dict = {"parserName": "amzKeyword", "format": "json"}
    if url:
        body["url"] = url
    else:
        if not site or not content:
            raise PangolinfoError("Keyword search requires url, or site and content.")
        body["site"] = site
        body["content"] = content
    if zipcode:
        body["bizContext"] = {"zipcode": zipcode}
    return body


def best_sellers_body(
    *,
    site: str | None,
    content: str | None,
    url: str | None,
    zipcode: str | None,
) -> dict:
    body: dict = {"parserName": "amzBestSellers", "format": "json"}
    if url:
        body["url"] = url
    else:
        if not site or not content:
            raise PangolinfoError("Best Sellers requires url, or site and content.")
        body["site"] = site
        body["content"] = content
    if zipcode:
        body["bizContext"] = {"zipcode": zipcode}
    return body


def _attach_target(body: dict, *, asin: str, site: str | None, url: str | None, zipcode: str | None, content_field: str) -> None:
    if url:
        body["url"] = url
        if site:
            body["site"] = site
    else:
        if not site:
            raise PangolinfoError("A target needs site when url is omitted.")
        body["site"] = site
        body[content_field] = asin
    if zipcode:
        body["bizContext"] = {"zipcode": zipcode}
