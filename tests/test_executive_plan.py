"""Synthetic executive planning contracts, not actual budget or release authorization."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fastapi.testclient import TestClient
from securecloud.app import create_app
from securecloud.architecture_governance import load_architecture_catalog
from securecloud.executive_plan import executive_plan, load_executive_plan

ROOT = Path(__file__).resolve().parents[1]


class ExecutivePlanTests(unittest.TestCase):
    def setUp(self):
        self.path = ROOT / "fixtures/executive-plan-demo.json"
        self.fixture = json.loads(self.path.read_text(encoding="utf-8"))
        self.catalog = load_architecture_catalog(ROOT / "fixtures/architecture-governance.json")

    def test_summary_and_scenario_arithmetic(self):
        report = load_executive_plan(self.path,self.catalog)
        self.assertEqual(report["summary"],{"workstreams":5,"scenarios":3,"proposed_decisions":5,"all_workstreams_cost_aed":135000})
        self.assertEqual(report["illustrative_envelope"],120000)
        self.assertEqual([s["illustrative_cost_aed"] for s in report["scenarios"]],[45000,110000,135000])
        self.assertEqual([s["envelope_difference_aed"] for s in report["scenarios"]],[75000,10000,-15000])
        self.assertEqual([s["arithmetic_status"] for s in report["scenarios"]],["within_example_envelope","within_example_envelope","above_example_envelope"])

    def test_exact_envelope_boundary(self):
        fixture=deepcopy(self.fixture)
        fixture["illustrative_envelope"]=45000
        result=executive_plan(fixture,self.catalog)["scenarios"][0]
        self.assertEqual(result["envelope_difference_aed"],0)
        self.assertEqual(result["arithmetic_status"],"within_example_envelope")
        self.assertFalse(result["approved"])

    def test_original_evidence_and_no_approval(self):
        before=self.catalog.model_dump()
        result=executive_plan(self.fixture,self.catalog)
        self.assertEqual(before,self.catalog.model_dump())
        self.assertEqual(result["classification"],"synthetic")
        self.assertFalse(result["production_approved"])
        self.assertTrue(all(not s["approved"] for s in result["scenarios"]))
        refs={r.id:r.status for r in self.catalog.requirements}
        gates={r.id:r.status for r in self.catalog.gates}
        for w in result["workstreams"]:
            self.assertEqual(w["decision_state"],"proposed_only")
            self.assertEqual(w["requirement_evidence"],[{"id":i,"status":refs[i]} for i in w["requirement_ids"]])
            self.assertEqual(w["gate_evidence"],[{"id":i,"status":gates[i]} for i in w["gate_ids"]])
        self.assertEqual(result["workstreams"][-1]["gate_evidence"][-1],{"id":"G5","status":"not_approved"})

    def test_invalid_cost_or_envelope_rejected(self):
        for value in (0,True,-1,1.2):
            for field in ("cost_aed","illustrative_envelope"):
                fixture=deepcopy(self.fixture)
                if field=="cost_aed":
                    fixture["workstreams"][0][field]=value
                else:
                    fixture[field]=value
                with self.assertRaises(ValueError):
                    executive_plan(fixture,self.catalog)

    def test_unknown_and_duplicate_references_rejected(self):
        for field,values in (("requirement_ids",["MISSING"]),("gate_ids",["G0","G0"])):
            fixture=deepcopy(self.fixture)
            fixture["workstreams"][0][field]=values
            with self.assertRaises(ValueError):
                executive_plan(fixture,self.catalog)
        for ids in (["UNKNOWN"],["PLAN-DEMO-01","PLAN-DEMO-01"]):
            fixture=deepcopy(self.fixture)
            fixture["scenarios"][0]["workstream_ids"]=ids
            with self.assertRaises(ValueError):
                executive_plan(fixture,self.catalog)

    def test_nonfictional_classification_rejected(self):
        self.fixture["classification"]="real"
        with self.assertRaises(ValueError):
            executive_plan(self.fixture,self.catalog)

    def test_read_only_api_and_dashboard_binding(self):
        with TemporaryDirectory() as tmp:
            app=create_app(Path(tmp)/"demo.sqlite")
            with TestClient(app) as client:
                before=client.get("/api/cases").json()
                response=client.get("/api/executive-plan")
                self.assertEqual(response.status_code,200)
                self.assertEqual(response.json(),load_executive_plan(self.path,self.catalog))
                self.assertEqual(before,client.get("/api/cases").json())
                self.assertEqual([r.methods for r in app.routes if getattr(r,"path",None)=="/api/executive-plan"],[{"GET"}])
                html=client.get("/").text
                js=client.get("/app.js").text
                for token in ('href="#executive-plan"','id="executive-scope" role="status"','id="executive-scenarios"','id="executive-rows"'):
                    self.assertIn(token,html)
                for token in ('api("/api/executive-plan")','renderExecutivePlan(executivePlan);','invalidateExecutivePlan();'):
                    self.assertIn(token,js)
