"""Synthetic acceptance preparation contracts; no operational or independent assessment."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from fastapi.testclient import TestClient
from securecloud.app import create_app
from securecloud.assessment import assessment_report
from securecloud.architecture_governance import load_architecture_catalog

ROOT=Path(__file__).resolve().parents[1]

class AssessmentTests(unittest.TestCase):
    def setUp(self):
        self.raw=json.loads((ROOT/"docs/architecture/current-acceptance-register.json").read_text())
        self.catalog=load_architecture_catalog(ROOT/"fixtures/architecture-governance.json")

    def test_exact_category_counts_and_independent_outcomes(self):
        report=assessment_report(self.raw,self.catalog)
        self.assertEqual(report["summary"],dict(requirements=27,domains=11,local_verified=9,rehearsal_only=7,proposed=11,independent_not_assessed=27))
        self.assertTrue(all(r["independent_outcome"]=="not_assessed" and r["production_approved"] is False for r in report["requirements"]))

    def test_review_gates_reconcile_and_release_not_approved(self):
        report=assessment_report(self.raw,self.catalog)
        self.assertEqual([g["id"] for g in report["gates"]],[f"G{i}" for i in range(6)])
        self.assertEqual(sum(g["linked_requirements"] for g in report["gates"]),27)
        self.assertEqual(report["gates"][-1]["disposition"],"Not approved")
        self.assertFalse(report["production_approved"])

    def test_reject_missing_or_duplicate_rows(self):
        for mutate in (lambda rows:rows.pop(),lambda rows:rows.__setitem__(0,deepcopy(rows[1]))):
            raw=deepcopy(self.raw);mutate(raw["requirements"])
            with self.assertRaises(ValueError):assessment_report(raw,self.catalog)

    def test_reject_status_or_metadata_drift(self):
        for field,value in (("evidence_status","P"),("domain","Other"),("requirement","Other")):
            raw=deepcopy(self.raw);raw["requirements"][0][field]=value
            with self.assertRaises(ValueError):assessment_report(raw,self.catalog)

    def test_reject_independent_or_production_approval(self):
        for field,value in (("production_approved",True),("independent_outcome","accepted")):
            raw=deepcopy(self.raw);raw["requirements"][0][field]=value
            with self.assertRaises(ValueError):assessment_report(raw,self.catalog)

    def test_proposed_rows_have_next_gate_not_implementation_evidence(self):
        raw=deepcopy(self.raw);row=next(r for r in raw["requirements"] if r["evidence_status"]=="P")
        row["evidence_refs"]=["fictional.md"]
        with self.assertRaises(ValueError):assessment_report(raw,self.catalog)

    def test_read_only_api_and_scope(self):
        with TemporaryDirectory() as tmp:
            app=create_app(Path(tmp)/"demo.sqlite")
            with TestClient(app) as client:
                r=client.get("/api/architecture-assessment")
                self.assertEqual(r.status_code,200)
                self.assertEqual(r.json(),assessment_report(self.raw,self.catalog))
                self.assertEqual(client.post("/api/architecture-assessment",json={}).status_code,405)
                self.assertIn("no production approval",r.json()["scope"].lower())

    def test_portal_bindings_and_error_clear(self):
        html=(ROOT/"securecloud/static/index.html").read_text()
        js=(ROOT/"securecloud/static/app.js").read_text()
        for token in ('id="assessment"','href="#assessment"','id="assessment-category"','id="assessment-gate"','id="assessment-search"','id="assessment-export"','id="assessment-count" role="status"'):
            self.assertIn(token,html)
        for token in ('api("/api/architecture-assessment")','renderAssessment(assessment);','invalidateAssessment();','securecloud-acceptance-assessment.json'):
            self.assertIn(token,js)
