"""Local portfolio governance catalog and read-only API contracts."""
import copy
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

from fastapi.testclient import TestClient
from pydantic import ValidationError

from securecloud.app import create_app
from securecloud.architecture_governance import ArchitectureCatalog, architecture_report

ROOT = Path(__file__).resolve().parent.parent


class ArchitectureTests(unittest.TestCase):
    def setUp(self):
        self.raw = json.loads((ROOT / "fixtures/architecture-governance.json").read_text())
        self.catalog = ArchitectureCatalog.model_validate(self.raw)

    def test_summary_exact_status_counts(self):
        report = architecture_report(self.catalog)
        self.assertEqual(report["summary"], {"total": 27, "local_verified": 9,
                                              "rehearsal_only": 7, "proposed": 11})
        self.assertFalse(report["production_ready"])

    def test_domain_totals_reconcile(self):
        report = architecture_report(self.catalog)
        for key in report["summary"]:
            self.assertEqual(report["summary"][key], sum(d[key] for d in report["domains"]))
        self.assertEqual(len(report["domains"]), 11)

    def test_matches_phase17_matrix(self):
        status = {"L": "local_verified", "R": "rehearsal_only", "P": "proposed"}
        source = (ROOT / "docs/architecture/requirements-traceability.md").read_text(encoding="utf-8")
        parsed = {}
        for line in source.splitlines():
            row = re.match(r"^\| ([A-Z]+-\d+) \| (.*?) \| (.*?) \| ([LRP]) \|", line)
            if row:
                parsed[row[1]] = (row[2], row[3], status[row[4]])
        self.assertEqual(parsed, {r.id: (r.domain, r.requirement, r.status) for r in self.catalog.requirements})

    def test_reject_duplicate_requirement(self):
        raw = copy.deepcopy(self.raw)
        raw["requirements"].append(raw["requirements"][0])
        with self.assertRaises(ValidationError):
            ArchitectureCatalog.model_validate(raw)

    def test_reject_unknown_status_and_empty_owner(self):
        for field, value in [("status", "certified"), ("owner", " ")]:
            raw = copy.deepcopy(self.raw)
            raw["requirements"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValidationError):
                ArchitectureCatalog.model_validate(raw)

    def test_production_release_cannot_be_approved(self):
        raw = copy.deepcopy(self.raw)
        raw["gates"][-1]["status"] = "local_verified"
        with self.assertRaises(ValidationError):
            ArchitectureCatalog.model_validate(raw)

    def test_requires_synthetic_classification(self):
        raw = copy.deepcopy(self.raw)
        raw["classification"] = "production"
        with self.assertRaises(ValidationError):
            ArchitectureCatalog.model_validate(raw)

    def test_read_only_api_and_no_case_data(self):
        with TemporaryDirectory() as tmp, TestClient(create_app(Path(tmp) / "demo.sqlite")) as client:
            response = client.get("/api/architecture-governance")
            self.assertEqual(response.status_code, 200)
            baseline = response.json()
            self.assertEqual(baseline, architecture_report(self.catalog))
            self.assertEqual(client.post("/api/architecture-governance", json={}).status_code, 405)
            event = client.get("/api/inventory").json()["events"][0]["event_id"]
            self.assertEqual(client.post("/api/cases", json={"event_id": event, "note": "fictional-private-note"}).status_code, 201)
            self.assertEqual(client.get("/api/architecture-governance").json(), baseline)

    def test_dashboard_contract(self):
        with TemporaryDirectory() as tmp, TestClient(create_app(Path(tmp) / "demo.sqlite")) as client:
            html = client.get("/").text
            for identifier in ("architecture", "architecture-summary", "architecture-domain",
                               "architecture-status", "architecture-search", "architecture-count",
                               "architecture-rows", "architecture-gates", "architecture-export"):
                self.assertEqual(html.count(f'id="{identifier}"'), 1)
            self.assertIn('href="#architecture"', html)
            self.assertIn("not compliance scores or production approvals", html)
            self.assertIn('api("/api/architecture-governance")', client.get("/app.js").text)
