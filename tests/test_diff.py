import json
import unittest
from pathlib import Path

from amazon_competitor_monitor.demo import demo_changes, load_cases
from amazon_competitor_monitor.diff import diff_snapshots

ROOT = Path(__file__).resolve().parents[1] / "examples" / "fixtures" / "cases"


def load_pair(name):
    folder = ROOT / name
    before = json.loads((folder / "before.json").read_text(encoding="utf-8"))
    after = json.loads((folder / "after.json").read_text(encoding="utf-8"))
    return before, after


def kinds(changes):
    return [item["kind"] for item in changes]


class FixtureDiffTests(unittest.TestCase):
    def test_fixtures_are_labeled_examples(self):
        for before, after in load_cases(ROOT):
            self.assertTrue(before["example"])
            self.assertTrue(after["example"])
            self.assertIn("EXAMPLE FIXTURE", before["note"])

    def test_featured_offer_lost_to_follow_seller(self):
        before, after = load_pair("01-featured-offer")
        found = kinds(diff_snapshots(before, after))
        self.assertIn("featured_offer_lost", found)
        self.assertIn("seller_changed", found)
        self.assertIn("price_drop", found)
        lost = next(item for item in diff_snapshots(before, after) if item["kind"] == "featured_offer_lost")
        self.assertEqual(lost["before"], "Northline Home")
        self.assertEqual(lost["after"], "Harbor Goods")
        self.assertIn("Northline Home", lost["summary"])
        self.assertIn("Harbor Goods", lost["summary"])

    def test_competitor_price_drop_and_list_price(self):
        before, after = load_pair("02-price-drop")
        found = kinds(diff_snapshots(before, after))
        self.assertIn("price_drop", found)
        self.assertIn("strikethrough_price_changed", found)
        drop = next(item for item in diff_snapshots(before, after) if item["kind"] == "price_drop")
        self.assertEqual(drop["before"], "£34.99")
        self.assertEqual(drop["after"], "£27.50")

    def test_new_follow_seller(self):
        before, after = load_pair("03-new-seller")
        changes = diff_snapshots(before, after)
        self.assertEqual(kinds(changes), ["follow_seller_appeared"])
        self.assertIn("Nordlicht Markt", changes[0]["summary"])
        self.assertIn("21,99€", changes[0]["summary"])

    def test_bsr_decline(self):
        before, after = load_pair("04-bsr-decline")
        changes = diff_snapshots(before, after)
        self.assertEqual(kinds(changes), ["bsr_declined"])
        self.assertIn("#1,240", changes[0]["summary"])
        self.assertIn("#4,890", changes[0]["summary"])
        self.assertIn("worse", changes[0]["summary"])

    def test_negative_review_spike(self):
        before, after = load_pair("05-negative-reviews")
        found = kinds(diff_snapshots(before, after))
        self.assertIn("negative_review_spike", found)
        self.assertIn("new_critical_reviews", found)
        self.assertIn("star_changed", found)
        spike = next(item for item in diff_snapshots(before, after) if item["kind"] == "negative_review_spike")
        self.assertEqual(spike["before"], "4%")
        self.assertEqual(spike["after"], "11%")

    def test_demo_report_labels_example_data(self):
        changes, report = demo_changes(ROOT)
        self.assertGreaterEqual(len(changes), 5)
        self.assertIn("EXAMPLE REPORT", report)
        self.assertIn("Featured offer moved", report)
        self.assertIn("Price fell from £34.99 to £27.50", report)
        self.assertIn("Nordlicht Markt", report)
        self.assertIn("#4,890", report)
        self.assertIn("REXAMPLE001", report)

    def test_identical_snapshots_have_no_changes(self):
        before, _after = load_pair("02-price-drop")
        self.assertEqual(diff_snapshots(before, before), [])

    def test_first_snapshot_is_not_a_diff(self):
        _before, after = load_pair("02-price-drop")
        self.assertEqual(diff_snapshots(None, after), [])

    def test_failed_fetch_does_not_look_like_sellers_left(self):
        before, after = load_pair("03-new-seller")
        after = json.loads(json.dumps(after))
        after["follow_seller"] = {"ok": False, "skipped": False, "code": 9200, "message": "timeout", "items": None}
        self.assertEqual(diff_snapshots(before, after), [])

    def test_asin_not_found_does_not_wipe_fields(self):
        before, after = load_pair("02-price-drop")
        after = json.loads(json.dumps(after))
        after["product_detail"] = {
            "ok": False,
            "skipped": False,
            "code": 9204,
            "message": "ASIN not found on this marketplace: B0EXAMPLE2",
            "product": None,
        }
        after["follow_seller"] = {"ok": False, "skipped": False, "code": 9204, "items": None}
        self.assertEqual(diff_snapshots(before, after), [])

    def test_stock_and_eu_price(self):
        before, after = load_pair("03-new-seller")
        after = json.loads(json.dumps(after))
        after["follow_seller"] = before["follow_seller"]
        after["product_detail"]["product"]["price"] = "19,50€"
        after["product_detail"]["product"]["inStock"] = "Derzeit nicht verfügbar"
        found = {item["kind"]: item for item in diff_snapshots(before, after)}
        self.assertEqual(found["price_drop"]["after"], "19,50€")
        self.assertEqual(found["stock_changed"]["after"], "Derzeit nicht verfügbar")

    def test_bsr_improvement(self):
        before, after = load_pair("04-bsr-decline")
        before, after = after, before
        changes = diff_snapshots(before, after)
        self.assertEqual(changes[0]["kind"], "bsr_improved")

    def test_one_critical_review_stays_under_the_threshold(self):
        before, after = load_pair("05-negative-reviews")
        after = json.loads(json.dumps(after))
        after["product_detail"] = before["product_detail"]
        after["reviews"]["results"] = after["reviews"]["results"][:2]
        changes = diff_snapshots(before, after, {"new_critical_reviews": 2, "negative_review_percentage_points": 5})
        self.assertNotIn("new_critical_reviews", kinds(changes))


if __name__ == "__main__":
    unittest.main()
