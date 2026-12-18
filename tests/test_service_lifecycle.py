"""Contracts for the offline fictional service-lifecycle rehearsal."""
import copy
import json
import unittest
from scripts.rehearse_service_lifecycle import FIXTURE, summarize

class ServiceLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def record(self, asset_id, fixture=None):
        return next(r for r in summarize(fixture or self.fixture)["records"] if r["asset_id"] == asset_id)

    def test_balanced_aggregate(self):
        report = summarize(self.fixture)
        self.assertEqual(report["overall"]["records"], 10)
        self.assertEqual(report["overall"]["freshness_counts"], dict.fromkeys(("fresh","stale","unavailable","unknown","not_applicable"),2))
        self.assertEqual(report["overall"]["owner_review_suggested"], 6)

    def test_fresh_threshold_inclusive(self):
        self.assertEqual(self.record("FAC-DEMO-LIFE-01")["freshness"],"fresh")

    def test_stale_threshold(self):
        self.assertEqual(self.record("FAC-DEMO-LIFE-02")["freshness"],"stale")

    def test_unavailable_precedence(self):
        self.assertEqual(self.record("FAC-DEMO-LIFE-03")["freshness"],"unavailable")

    def test_future_is_unknown(self):
        self.assertEqual(self.record("EUC-DEMO-LIFE-05")["freshness"],"unknown")

    def test_no_observation_is_unknown(self):
        self.assertEqual(self.record("FAC-DEMO-LIFE-05")["freshness"],"unknown")

    def test_retired_not_in_current_review(self):
        r=self.record("FAC-DEMO-LIFE-04")
        self.assertEqual(r["freshness"],"not_applicable")
        self.assertFalse(r["owner_review_suggested"])

    def test_declared_review_separate_from_freshness(self):
        fixture=copy.deepcopy(self.fixture)
        fixture["records"][0]["declared_evidence"]="review_due"
        r=self.record("EUC-DEMO-LIFE-01",fixture)
        self.assertEqual(r["freshness"],"fresh")
        self.assertTrue(r["owner_review_suggested"])

    def test_duplicate_rejected(self):
        self.fixture["records"].append(self.fixture["records"][0])
        with self.assertRaises(ValueError): summarize(self.fixture)

    def test_undeclared_field_rejected(self):
        self.fixture["records"][0]["personal_detail"]="fictional placeholder"
        with self.assertRaises(ValueError): summarize(self.fixture)

    def test_nonfictional_id_rejected(self):
        self.fixture["records"][0]["asset_id"]="OTHER"
        with self.assertRaises(ValueError): summarize(self.fixture)

    def test_naive_timestamp_rejected(self):
        self.fixture["records"][0]["observed_at"]="2026-12-18T08:00:00"
        with self.assertRaises(ValueError): summarize(self.fixture)

    def test_production_never_approved(self):
        self.assertFalse(summarize(self.fixture)["production_approved"])
        self.fixture["classification"]="production"
        with self.assertRaises(ValueError): summarize(self.fixture)

if __name__ == "__main__":
    unittest.main()
