import json
import unittest
import urllib.error
import urllib.request

from amazon_competitor_monitor.client import (
    Client,
    PangolinfoError,
    best_sellers_body,
    follow_seller_body,
    keyword_body,
    product_detail_body,
    review_body,
)
from amazon_competitor_monitor.constants import API_BASE, FOLLOW_SELLER_PATH, SCRAPE_PATH
from amazon_competitor_monitor.parse import follow_section, product_section, review_section


class RequestShapeTests(unittest.TestCase):
    def test_product_detail_uses_the_documented_parser(self):
        body = product_detail_body(asin="B0EXAMPLE1", site="amz_us", zipcode="10041")
        self.assertEqual(body["parserName"], "amzProductDetail")
        self.assertEqual(body["format"], "json")
        self.assertEqual(body["site"], "amz_us")
        self.assertEqual(body["content"], "B0EXAMPLE1")
        self.assertEqual(body["bizContext"], {"zipcode": "10041"})
        self.assertNotIn("url", body)

    def test_product_detail_can_send_a_caller_supplied_url(self):
        body = product_detail_body(
            asin="B0EXAMPLE1",
            site="amz_de",
            url="https://www.amazon.de/dp/B0EXAMPLE1",
        )
        self.assertEqual(body["url"], "https://www.amazon.de/dp/B0EXAMPLE1")
        self.assertEqual(body["parserName"], "amzProductDetail")

    def test_follow_seller_body(self):
        body = follow_seller_body(asin="B0EXAMPLE1", site="amz_jp", zipcode="100-0004")
        self.assertEqual(body["site"], "amz_jp")
        self.assertEqual(body["bizContext"]["asin"], "B0EXAMPLE1")
        self.assertEqual(body["bizContext"]["zipcode"], "100-0004")
        self.assertNotIn("parserName", body)

    def test_review_body_matches_the_documented_fields(self):
        body = review_body(asin="B0EXAMPLE5", site="amz_es", page_count=1, filter_by_star="critical")
        self.assertEqual(body["parserName"], "amzReviewV2")
        self.assertEqual(body["format"], "json")
        self.assertEqual(body["bizContext"]["bizKey"], "review")
        self.assertEqual(body["bizContext"]["asin"], "B0EXAMPLE5")
        self.assertEqual(body["bizContext"]["filterByStar"], "critical")
        self.assertNotIn("zipcode", body["bizContext"])

    def test_keyword_and_best_sellers_parsers(self):
        keyword = keyword_body(site="amz_uk", content="desk lamp", url=None, zipcode="W1S 3AS")
        ranks = best_sellers_body(
            site=None,
            content=None,
            url="https://www.amazon.com/gp/bestsellers/electronics",
            zipcode=None,
        )
        self.assertEqual(keyword["parserName"], "amzKeyword")
        self.assertEqual(keyword["content"], "desk lamp")
        self.assertEqual(ranks["parserName"], "amzBestSellers")
        self.assertEqual(ranks["url"], "https://www.amazon.com/gp/bestsellers/electronics")

    def test_client_posts_to_the_documented_paths(self):
        seen = []

        def transport(request: urllib.request.Request, timeout: float):
            seen.append(request.full_url)
            self.assertTrue(request.get_header("Authorization").startswith("Bearer test-key"))
            payload = {
                "code": 0,
                "message": "ok",
                "pointCost": 1,
                "data": {"taskId": "example-task", "json": [{"code": 0, "data": {"results": []}}]},
            }
            return 200, json.dumps(payload).encode()

        client = Client("test-key", transport=transport, sleep=lambda _seconds: None)
        client.product_detail(asin="B0EXAMPLE1", site="amz_us")
        client.follow_seller(asin="B0EXAMPLE1", site="amz_us")
        self.assertEqual(
            seen,
            [
                API_BASE + SCRAPE_PATH,
                API_BASE + FOLLOW_SELLER_PATH,
            ],
        )

    def test_redirect_and_missing_asin_are_not_retried(self):
        for code in (9204, 9206):
            calls = {"n": 0}

            def transport(request, timeout, code=code):
                calls["n"] += 1
                body = {"code": code, "message": "do not retry", "pointCost": 1, "data": {"json": []}}
                return 200, json.dumps(body).encode()

            client = Client("test-key", transport=transport, retries=2, sleep=lambda _seconds: None)
            parsed = client.product_detail(asin="B0EXAMPLE1", site="amz_de")
            self.assertEqual(parsed["code"], code)
            self.assertEqual(calls["n"], 1)

    def test_timeout_code_is_retried_once(self):
        calls = {"n": 0}

        def transport(request, timeout):
            calls["n"] += 1
            if calls["n"] == 1:
                body = {"code": 9200, "message": "Task timed out. Please retry later.", "data": {}}
            else:
                body = {
                    "code": 0,
                    "message": "ok",
                    "data": {"json": [{"code": 0, "data": {"results": [{"asin": "B0EXAMPLE1", "price": "$10.00"}]}}]},
                }
            return 200, json.dumps(body).encode()

        client = Client("test-key", transport=transport, retries=1, sleep=lambda _seconds: None)
        parsed = client.product_detail(asin="B0EXAMPLE1", site="amz_us")
        self.assertEqual(parsed["code"], 0)
        self.assertEqual(calls["n"], 2)

    def test_network_error_retries_then_raises(self):
        def transport(request, timeout):
            raise urllib.error.URLError("offline")

        client = Client("test-key", transport=transport, retries=1, sleep=lambda _seconds: None)
        with self.assertRaises(PangolinfoError):
            client.product_detail(asin="B0EXAMPLE1", site="amz_us")

    def test_wrong_api_host_is_refused(self):
        with self.assertRaises(PangolinfoError):
            Client("test-key", base_url="https://api.pangolinfo.com")

    def test_parse_product_and_follow_seller_envelopes(self):
        product = product_section(
            {
                "code": 0,
                "message": "ok",
                "pointCost": 1,
                "data": {
                    "taskId": "t1",
                    "json": [
                        {
                            "code": 0,
                            "data": {
                                "results": [
                                    {
                                        "asin": "B0EXAMPLE1",
                                        "price": "$10.00",
                                        "seller": {"name": "Northline Home", "id": "A1", "link": "", "hasLink": True},
                                        "bestSellersRankItems": [{"link": "/x", "text": "#10 in Example"}],
                                        "ignored": "not stored",
                                    }
                                ]
                            },
                        }
                    ],
                },
            },
            asin="B0EXAMPLE1",
        )
        self.assertEqual(product["product"]["price"], "$10.00")
        self.assertNotIn("ignored", product["product"])
        self.assertEqual(product["pointCost"], 1)
        offers = follow_section(
            {
                "code": 0,
                "message": "ok",
                "data": {
                    "json": [
                        {
                            "data": {
                                "items": [
                                    {
                                        "options": "New",
                                        "price": "$10.00",
                                        "delivery": "Thursday",
                                        "shipsFrom": "Northline Home",
                                        "soldBy": "Northline Home",
                                        "hasSoldByLink": True,
                                        "isFeatured": True,
                                    }
                                ]
                            }
                        }
                    ]
                },
            }
        )
        self.assertTrue(offers["items"][0]["isFeatured"])

    def test_parse_review_pages(self):
        section = review_section(
            {
                "code": 0,
                "message": "ok",
                "pointCost": 5,
                "data": {
                    "json": [
                        {
                            "data": {
                                "totalReviews": "2",
                                "results": [
                                    {
                                        "reviewId": "REXAMPLE001",
                                        "star": "1.0 out of 5 stars",
                                        "title": "Example",
                                        "content": "should not be stored",
                                        "author": "should not be stored",
                                        "date": "May 1, 2026",
                                        "purchased": True,
                                    }
                                ],
                            }
                        }
                    ]
                },
            }
        )
        stored = section["results"][0]
        self.assertEqual(stored["reviewId"], "REXAMPLE001")
        self.assertNotIn("content", stored)
        self.assertNotIn("author", stored)


if __name__ == "__main__":
    unittest.main()
