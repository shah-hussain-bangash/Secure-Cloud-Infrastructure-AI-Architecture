"""Fixed tabletop and visual demo contract tests."""
import copy
import unittest
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient
from securecloud.app import create_app
from securecloud.continuity import continuity_report, load_continuity_fixture

ROOT = Path(__file__).resolve().parents[1]


class ContinuityTests(unittest.TestCase):
    def setUp(self):
        self.fixture = load_continuity_fixture(ROOT / "fixtures/continuity-demo.json")
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.app = create_app(Path(temp.name) / "demo.db")
        self.client = TestClient(self.app)
        self.addCleanup(self.client.close)

    def test_tabletop_outcomes(self):
        report = continuity_report(self.fixture)
        self.assertEqual(report["summary"], {"targets_met_example": 1, "target_gap_example": 2, "not_rehearsed": 1})
        by_id = {s["id"]: s for s in report["services"]}
        self.assertTrue(by_id["DEMO-EUC"]["dependency_review_suggested"])
        self.assertFalse(by_id["DEMO-FAC"]["dependency_review_suggested"])
        self.assertIs(report["production_approved"], False)

    def test_boundary_target_equality(self):
        data = copy.deepcopy(self.fixture)
        service = data["services"][0]
        service["exercise"] = {"elapsed_minutes": service["rto_minutes"], "loss_minutes": service["rpo_minutes"]}
        self.assertEqual(continuity_report(data)["services"][0]["outcome"], "targets_met_example")

    def test_unknown_dependency_and_cycle_rejected(self):
        for dep in ("DEMO-UNKNOWN", "DEMO-APP"):
            data = copy.deepcopy(self.fixture)
            data["services"][0]["dependencies"] = [dep]
            with self.assertRaises(ValueError):
                continuity_report(data)

    def test_invalid_targets_and_nonfictional_classification(self):
        for value in (0, True, -1, 2.5):
            data = copy.deepcopy(self.fixture)
            data["services"][0]["rto_minutes"] = value
            with self.assertRaises(ValueError):
                continuity_report(data)
        data = copy.deepcopy(self.fixture)
        data["classification"] = "real"
        with self.assertRaises(ValueError):
            continuity_report(data)

    def test_read_only_api(self):
        before = self.client.get("/api/cases").json()
        response = self.client.get("/api/continuity")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), continuity_report(self.fixture))
        routes = [r for r in self.app.routes if getattr(r, "path", None) == "/api/continuity"]
        self.assertEqual(routes[0].methods, {"GET"})
        self.assertEqual(self.client.get("/api/cases").json(), before)

    def test_dashboard_contract(self):
        html = self.client.get("/").text
        js = self.client.get("/app.js").text
        for token in ('href="#continuity"', 'id="continuity-scope" role="status"', 'id="continuity-rows"', 'href="/signin.html"'):
            self.assertIn(token, html)
        self.assertIn('api("/api/continuity")', js)
        self.assertIn('renderContinuity(continuity);', js)

    def test_signin_is_explicitly_visual_and_local(self):
        html = self.client.get("/signin.html").text
        js = self.client.get("/signin.js").text
        self.assertIn('Never enter a real password', html)
        self.assertIn('No real authentication', html)
        self.assertIn('for="demo-password"', html)
        self.assertIn('type="password"', html)
        self.assertIn('event.preventDefault()', js)
        self.assertNotIn("fetch(", js)
        self.assertNotIn("localStorage", js)
        self.assertNotIn("sessionStorage", js)
        self.assertNotIn('name="demo-password"', html)
        for image in ("datacenter", "operations-center"):
            response = self.client.get(f"/images/{image}.webp")
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.headers["content-type"].startswith("image/webp"))

    def test_webp_content_type_independent_of_platform_guess(self):
        # Windows registries can yield an unrelated or generic MIME type.
        with patch("mimetypes.guess_type", return_value=("application/octet-stream", None)):
            for image in ("datacenter", "operations-center"):
                with self.subTest(image=image):
                    response = self.client.get(f"/images/{image}.webp")
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response.headers["content-type"], "image/webp")
                    self.assertEqual(response.content[:4], b"RIFF")
                    self.assertEqual(response.content[8:12], b"WEBP")
