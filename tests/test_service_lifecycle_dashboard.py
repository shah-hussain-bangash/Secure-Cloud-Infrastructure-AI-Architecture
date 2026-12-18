"""In-process API and static UI contracts, not browser acceptance."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from html.parser import HTMLParser

from fastapi.testclient import TestClient
from securecloud.app import create_app
from scripts.rehearse_service_lifecycle import FIXTURE, summarize


class LifecycleDashboardTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.app = create_app(Path(temp.name) / "demo.sqlite")
        self.client = TestClient(self.app)
        self.addCleanup(self.client.close)

    def test_matches_offline_rehearsal_exactly(self):
        response = self.client.get("/api/service-lifecycle")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), summarize(json.loads(FIXTURE.read_text(encoding="utf-8"))))
        self.assertEqual(response.json(), self.client.get("/api/service-lifecycle").json())

    def test_domain_totals_and_record_labels(self):
        report = self.client.get("/api/service-lifecycle").json()
        self.assertEqual(report["overall"]["records"], 10)
        self.assertEqual(report["overall"]["owner_review_suggested"], 6)
        self.assertEqual(report["overall"]["freshness_counts"], {
            state: 2 for state in ("fresh", "stale", "unavailable", "unknown", "not_applicable")})
        self.assertEqual(report["overall"]["lifecycle_counts"], {"active": 7, "retired": 2, "unknown": 1})
        for counts in report["by_domain"].values():
            self.assertEqual(counts["records"], 5)
            self.assertEqual(counts["owner_review_suggested"], 3)
        self.assertEqual(sum(r["owner_review_suggested"] for r in report["records"]), 6)

    def test_scope_is_fixed_and_read_only(self):
        data = self.client.get("/api/service-lifecycle").json()
        self.assertEqual(data["classification"], "synthetic")
        self.assertIs(data["production_approved"], False)
        self.assertEqual(data["illustrative_freshness_hours"], 24)
        self.assertIn("No operational monitoring", data["scope"])
        routes = [r for r in self.app.routes if getattr(r, "path", None) == "/api/service-lifecycle"]
        self.assertEqual(len(routes), 1)
        self.assertEqual(routes[0].methods, {"GET"})

    def test_report_reads_do_not_change_case_data(self):
        before = self.client.get("/api/cases").json()
        self.client.get("/api/service-lifecycle")
        self.assertEqual(self.client.get("/api/cases").json(), before)

    def test_dashboard_navigation_and_accessible_regions(self):
        class Parser(HTMLParser):
            def __init__(self):
                super().__init__()
                self.nodes = []
            def handle_starttag(self, tag, attrs):
                self.nodes.append((tag, dict(attrs)))
        source = self.client.get("/").text
        parser = Parser()
        parser.feed(source)
        self.assertIn(("a", {"href": "#service-lifecycle"}), parser.nodes)
        by_id = {attrs["id"]: (tag, attrs) for tag, attrs in parser.nodes if "id" in attrs}
        self.assertEqual(by_id["service-lifecycle"][0], "section")
        self.assertEqual(by_id["lifecycle-scope"][1]["role"], "status")
        for name in ("lifecycle-domains", "lifecycle-records"):
            self.assertEqual(by_id[name][0], "tbody")
        regions = [a for _, a in parser.nodes if a.get("role") == "region"
                   and "lifecycle" in a.get("aria-label", "").lower()]
        self.assertEqual(len(regions), 2)
        self.assertTrue(all(a.get("tabindex") == "0" for a in regions))

    def test_dashboard_refresh_binding(self):
        js = self.client.get("/app.js").text
        self.assertIn('api("/api/service-lifecycle")', js)
        self.assertIn("renderServiceLifecycle(lifecycle);", js)
        self.assertIn('el("lifecycle-scope").textContent=', js)
        self.assertIn('fillRows("lifecycle-domains"', js)
        self.assertIn('fillRows("lifecycle-records"', js)
