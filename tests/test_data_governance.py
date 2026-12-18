"""Fixed fictional catalog and deterministic AI-assurance reference tests."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from fastapi.testclient import TestClient
from securecloud.app import create_app, load_fixture
from securecloud.architecture_governance import load_architecture_catalog
from securecloud.data_governance import data_governance_report, load_data_governance
from securecloud.governed_ai import governance_evaluation

ROOT=Path(__file__).resolve().parents[1]


class DataGovernanceTests(unittest.TestCase):
    def setUp(self):
        self.fixture=json.loads((ROOT/"fixtures/data-governance-demo.json").read_text(encoding="utf-8"))
        self.catalog=load_architecture_catalog(ROOT/"fixtures/architecture-governance.json")
        self.ai=governance_evaluation(load_fixture())

    def report(self,fixture=None,ai=None):
        return data_governance_report(fixture if fixture is not None else self.fixture,self.catalog,ai if ai is not None else self.ai)

    def test_summary_and_scope(self):
        result=self.report()
        self.assertEqual(result["summary"],{"catalog_entries":5,"quality_counts":{"counts_match_example":2,"review_example":2,"unknown":1},"retention_proposals":4,"conceptual_links":5})
        self.assertEqual(result["classification"],"synthetic")
        self.assertFalse(result["production_approved"])

    def test_quality_unknown_and_retention_proposals(self):
        rows=self.report()["catalog"]
        self.assertEqual([r["quality_outcome"] for r in rows],["counts_match_example","review_example","review_example","counts_match_example","unknown"])
        self.assertEqual([r["retention_status"] for r in rows],["proposed_only"]*4+["not_supplied"])

    def test_original_evidence_and_ai_scope(self):
        before=(deepcopy(self.fixture),self.catalog.model_dump(),deepcopy(self.ai))
        result=self.report()
        self.assertEqual(before,(self.fixture,self.catalog.model_dump(),self.ai))
        refs={r.id:r.status for r in self.catalog.requirements}
        for row in result["catalog"]:
            self.assertEqual(row["evidence"],[{"id":r,"status":refs[r]} for r in row["requirement_ids"]])
        ai=result["ai_assurance"]
        self.assertEqual(ai["deterministic_contract"],self.ai["summary"])
        self.assertFalse(ai["model_inference"])
        self.assertFalse(ai["production_approved"])
        self.assertEqual(ai["model_quality_status"],refs["AI-03"])

    def test_reject_invalid_counts_and_retention(self):
        for value in (True,-1,13,1.5):
            fixture=deepcopy(self.fixture)
            fixture["catalog"][0]["sample"]["complete"]=value
            with self.assertRaises(ValueError):
                self.report(fixture)
        for value in (0,False,-1,1.5):
            fixture=deepcopy(self.fixture)
            fixture["catalog"][0]["retention_days"]=value
            with self.assertRaises(ValueError):
                self.report(fixture)

    def test_lineage_cycle_unknown_or_duplicate_rejected(self):
        for parents in (["UNKNOWN"],["DATA-DEMO-01"],["DATA-DEMO-03"],["DATA-DEMO-02","DATA-DEMO-02"]):
            fixture=deepcopy(self.fixture)
            fixture["catalog"][0]["parents"]=parents
            with self.assertRaises(ValueError):
                self.report(fixture)

    def test_unknown_reference_and_nonfictional_rejected(self):
        fixture=deepcopy(self.fixture)
        fixture["catalog"][0]["requirement_ids"]=["UNKNOWN"]
        with self.assertRaises(ValueError):
            self.report(fixture)
        fixture=deepcopy(self.fixture)
        fixture["classification"]="real"
        with self.assertRaises(ValueError):
            self.report(fixture)

    def test_no_real_model_or_operational_action(self):
        for key in ("model_inference","operational_action"):
            ai=deepcopy(self.ai)
            ai[key]=True
            with self.assertRaises(ValueError):
                self.report(ai=ai)

    def test_read_only_api_and_ui_contract(self):
        with TemporaryDirectory() as tmp:
            app=create_app(Path(tmp)/"demo.sqlite")
            with TestClient(app) as client:
                before=client.get("/api/cases").json()
                response=client.get("/api/data-governance")
                self.assertEqual(response.status_code,200)
                self.assertEqual(response.json(),load_data_governance(ROOT,self.catalog,self.ai))
                self.assertEqual(before,client.get("/api/cases").json())
                self.assertEqual([r.methods for r in app.routes if getattr(r,"path",None)=="/api/data-governance"],[{"GET"}])
                html,js=client.get("/").text,client.get("/app.js").text
                for token in ('href="#data-governance"','id="data-governance-scope" role="status"','id="data-catalog-rows"','id="data-lineage-rows"','id="data-ai-summary"'):
                    self.assertIn(token,html)
                for token in ('api("/api/data-governance")','renderDataGovernance(dataGovernance);','invalidateDataGovernance();'):
                    self.assertIn(token,js)
