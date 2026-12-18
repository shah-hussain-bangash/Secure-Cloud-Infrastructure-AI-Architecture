"""Synthetic internal GRC reporting contracts; no real assessment."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fastapi.testclient import TestClient
from securecloud.app import create_app
from securecloud.grc import band, grc_report, load_grc_report

ROOT = Path(__file__).resolve().parents[1]


class GrcTests(unittest.TestCase):
    def setUp(self):
        def read(name):
            return json.loads((ROOT / "fixtures" / name).read_text(encoding="utf-8"))
        self.fixture = read("grc-demo.json")
        self.workspace = read("workspace-demo.json")
        self.architecture = read("architecture-governance.json")

    def test_rating_boundaries(self):
        for score, expected in ((1,"low"),(4,"low"),(5,"moderate"),(9,"moderate"),(10,"high"),(16,"high"),(17,"very_high"),(25,"very_high")):
            self.assertEqual(band(score), expected)

    def test_summary_and_scope(self):
        report = load_grc_report(ROOT)
        self.assertEqual(report["classification"], "synthetic")
        self.assertFalse(report["production_approved"])
        self.assertEqual(report["summary"], {
            "risks":8, "band_counts":{"low":1,"moderate":3,"high":3,"very_high":1},
            "linked_controls":8, "linked_requirements":17,
            "linked_requirement_status_counts":{"local_verified":3,"rehearsal_only":5,"proposed":9}})

    def test_heatmap_reconciles_exactly(self):
        report = load_grc_report(ROOT)
        self.assertEqual(len(report["heatmap"]), 25)
        self.assertEqual(len({(c["impact"],c["likelihood"]) for c in report["heatmap"]}), 25)
        self.assertEqual(sum(c["count"] for c in report["heatmap"]), 8)
        self.assertCountEqual([i for c in report["heatmap"] for i in c["risk_ids"]],[r["id"] for r in report["risks"]])
        for row in report["risks"]:
            self.assertEqual(row["score"], row["likelihood"] * row["impact"])
            self.assertEqual(row["band"], band(row["score"]))

    def test_existing_catalogs_unchanged_and_status_preserved(self):
        before = deepcopy((self.workspace,self.architecture))
        report = grc_report(self.fixture,self.workspace,self.architecture)
        self.assertEqual((self.workspace,self.architecture),before)
        req = {r["id"]:r["status"] for r in self.architecture["requirements"]}
        controls = {r["id"]:r["status"] for r in self.workspace["controls"]}
        for row in report["risks"]:
            self.assertEqual(row["control_status"],controls[row["control"]])
            for link in row["architecture_links"]:
                self.assertEqual(link["status"],req[link["id"]])

    def test_reject_invalid_ratings(self):
        for value in (0,6,True,2.5):
            fixture = deepcopy(self.fixture)
            fixture["risks"][0]["likelihood"] = value
            with self.assertRaises(ValueError):
                grc_report(fixture,self.workspace,self.architecture)

    def test_reject_broken_links_and_duplicate_ids(self):
        for key, value in (("requirements",["MISSING"]),("requirements",["CLD-02","CLD-02"]),("control","MISSING"),("id","GRC-DEMO-02")):
            fixture = deepcopy(self.fixture)
            fixture["risks"][0][key] = value
            with self.assertRaises(ValueError):
                grc_report(fixture,self.workspace,self.architecture)

    def test_reject_nonfictional_classification(self):
        self.fixture["classification"] = "real"
        with self.assertRaises(ValueError):
            grc_report(self.fixture,self.workspace,self.architecture)

    def test_read_only_api_and_dashboard_binding(self):
        with TemporaryDirectory() as tmp:
            app = create_app(Path(tmp)/"demo.sqlite")
            with TestClient(app) as client:
                before = client.get("/api/cases").json()
                response = client.get("/api/grc")
                self.assertEqual(response.status_code,200)
                self.assertEqual(response.json(),load_grc_report(ROOT))
                self.assertEqual(before,client.get("/api/cases").json())
                self.assertEqual([r.methods for r in app.routes if getattr(r,"path",None)=="/api/grc"],[{"GET"}])
                source = client.get("/").text
                script = client.get("/app.js").text
                for token in ('href="#grc"','id="grc-scope" role="status"','id="grc-heatmap"','id="grc-rows"'):
                    self.assertIn(token,source)
                self.assertIn('api("/api/grc")',script)
                self.assertIn('renderGrc(grc);',script)
