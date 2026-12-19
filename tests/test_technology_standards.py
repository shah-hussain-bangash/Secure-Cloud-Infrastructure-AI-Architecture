import copy
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from fastapi.testclient import TestClient
from scripts.portfolio_overview_snapshot import snapshot
from securecloud.app import create_app
from securecloud.technology_standards import standards_report

class StandardsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        reports=snapshot()
        cls.assessment,cls.report=reports["assessment"],reports["technologyStandards"]
        cls.raw=json.loads((Path(__file__).resolve().parents[1]/"fixtures/technology-standards-demo.json").read_text(encoding="utf-8"))
        cls.decisions={f"ADR-P17-{i:02d}" for i in range(1,9)}

    def test_summary(self):
        self.assertEqual(self.report["summary"],{"standards":7,"maintain":3,"modernize":1,"evaluate":2,"retire_proposal":1,"exception_requests":2,"approved_exceptions":0})

    def test_never_approves_changes(self):
        for key in ("approved_standards","approved_exceptions","modernization_authorized","production_approved"):
            self.assertIs(self.report[key],False)
        for row in self.report["standards"]:
            for key in ("standard_approved","exception_approved","change_authorized"):
                self.assertIs(row[key],False)
            self.assertEqual(row["exception_status"],"pending_proposed_review" if row["exception_requested"] else "not_requested")

    def test_reference_reconciliation(self):
        refs={r["id"]:r["evidence_status"] for r in self.assessment["requirements"]}
        gates={g["id"]:g["disposition"] for g in self.assessment["gates"]}
        for r in self.report["standards"]:
            self.assertIn(r["decision"],self.decisions)
            self.assertEqual(r["review_gate_disposition"],gates[r["review_gate"]])
            self.assertEqual(r["requirement_evidence"],[{"id":i,"status":refs[i]} for i in r["requirement_ids"]])

    def test_reject_invalid_examples(self):
        edits=[
            lambda r:r["standards"][1].update(id="STD-DEMO-01"),
            lambda r:r["standards"][0].update(decision="ADR-P17-99"),
            lambda r:r["standards"][0].update(requirement_ids=["UNKNOWN"]),
            lambda r:r["standards"][0].update(requirement_ids=["ENT-01","ENT-01"]),
            lambda r:r["standards"][0].update(review_gate="G9"),
            lambda r:r["standards"][0].update(debt_effort=0),
            lambda r:r["standards"][0].update(debt_impact=True),
            lambda r:r["standards"][0].update(lifecycle="approved"),
            lambda r:r.update(approved_standards=True),
            lambda r:r.update(approved_exceptions=True),
            lambda r:r.update(modernization_authorized=True),
            lambda r:r.update(production_approved=True),
        ]
        for i,edit in enumerate(edits):
            with self.subTest(i=i):
                raw=copy.deepcopy(self.raw);edit(raw)
                with self.assertRaises(ValueError):standards_report(raw,self.assessment,self.decisions)

    def test_readonly_portal(self):
        with TemporaryDirectory() as t,TestClient(create_app(Path(t)/"standards.sqlite")) as client:
            self.assertEqual(client.get("/api/technology-standards").json(),self.report)
            self.assertEqual(client.post("/api/technology-standards",json={}).status_code,405)
            for token in ('id="technology-standards"','href="#technology-standards"','for="standards-filter"','id="standards-export"'):
                self.assertIn(token,client.get("/").text)
            self.assertIn("invalidateTechnologyStandards();",client.get("/app.js").text)
