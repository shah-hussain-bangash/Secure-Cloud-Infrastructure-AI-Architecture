"""Server-side dashboard contracts; not a real browser or accessibility audit."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fastapi.testclient import TestClient
from securecloud.app import create_app


class DashboardHTML(HTMLParser):
    def __init__(self):
        super().__init__()
        self.elements = []

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))


class DashboardContracts(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.client = TestClient(create_app(Path(self.tmp.name) / "ui.sqlite3"))
        self.addCleanup(self.client.close)
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.html = DashboardHTML()
        self.html.feed(response.text)
        self.source = response.text
        self.ids = Counter(a["id"] for _, a in self.html.elements if "id" in a)

    def test_unique_ids_and_form_labels(self):
        self.assertTrue(self.ids)
        self.assertTrue(all(count == 1 for count in self.ids.values()))
        for tag, attrs in self.html.elements:
            if tag == "label" and "for" in attrs:
                self.assertEqual(self.ids[attrs["for"]], 1)

    def test_overview_and_queue_bindings(self):
        for identifier in ("assets-count", "events-count", "duplicates-count",
                           "reject-count", "intake-total", "intake-bar",
                           "intake-legend", "queue-summary", "refresh", "health"):
            self.assertEqual(self.ids[identifier], 1)
        inventory = self.client.get("/api/inventory").json()
        report = self.client.get("/api/report").json()
        self.assertEqual(report["intake_counts"], inventory["intake_counts"])
        self.assertEqual(set(report["case_counts"]), {
            "IN_REVIEW", "APPROVED_DEMO", "RETURNED_DEMO"})
        self.assertEqual(sum(report["case_counts"].values()), 0)

    def test_keyboard_navigation_and_live_status(self):
        self.assertIn('class="skip-link" href="#overview"', self.source)
        self.assertIn('id="overview" aria-label="Local dataset summary" tabindex="-1"', self.source)
        statuses = {attrs.get("id"): attrs for _, attrs in self.html.elements
                    if attrs.get("role") in {"alert", "status"}}
        self.assertIn("health", statuses)
        self.assertEqual(statuses["workspace-error"]["role"], "alert")
        self.assertIn("hidden", statuses["workspace-error"])
        self.assertTrue(all(attrs.get("scope") == "col"
                            for tag, attrs in self.html.elements if tag == "th"))

    def test_local_assets_and_scope_warning(self):
        scripts = [attrs.get("src") for tag, attrs in self.html.elements if tag == "script"]
        self.assertEqual(scripts, ["/access-session.js", "/app.js", "/navigation-search.js", "/development-roadmap.js", "/implementation-workspace.js", "/workflow-audit.js", "/enterprise-delivery.js", "/offline-ai.js", "/operations.js", "/cloud-snapshots.js"])
        for tag, attrs in self.html.elements:
            if tag == "link" and attrs.get("rel") == "stylesheet":
                self.assertIn(attrs.get("href"), {"/style.css", "/enterprise-delivery.css", "/offline-ai.css", "/operations.css", "/cloud-snapshots.css"})
        self.assertIn("Local synthetic demonstration", self.source)
        self.assertIn("No authentication", self.source)
        self.assertIn("Enter fictional notes only", self.source)


if __name__ == "__main__":
    unittest.main()

