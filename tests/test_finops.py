"""Fictional FinOps arithmetic and governance scope contracts."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from fastapi.testclient import TestClient
from securecloud.app import create_app
from securecloud.cloud import load_cloud_fixture
from securecloud.finops import finops_report,load_finops_report

ROOT=Path(__file__).resolve().parents[1]


class FinopsTests(unittest.TestCase):
    def setUp(self):
        self.fixture=json.loads((ROOT/"fixtures/finops-demo.json").read_text(encoding="utf-8"))
        self.cloud=load_cloud_fixture(ROOT/"fixtures/cloud-demo.json")

    def test_summary_and_scope(self):
        r=finops_report(self.fixture,self.cloud)
        self.assertEqual(r["summary"],{"resources":6,"monthly_example_aed":750,"monthly_example_budget_aed":770,"difference_aed":20,"above_example_budget_count":1,"review_counts":{"review_example":2,"no_threshold_flag":3,"unknown":1}})
        self.assertEqual(r["classification"],"synthetic")
        self.assertFalse(r["production_approved"])

    def test_allocation_reconciles_to_original(self):
        before=deepcopy(self.cloud)
        r=finops_report(self.fixture,self.cloud)
        self.assertEqual(self.cloud,before)
        total=sum(v["monthly_aed"] for v in self.cloud["resources"])
        self.assertEqual(sum(v["monthly_example_aed"] for v in r["owners"]),total)
        self.assertEqual(sum(v["monthly_example_aed"] for v in r["providers"]),total)
        self.assertEqual([v["monthly_example_aed"] for v in r["owners"]],[490,180,80])
        self.assertEqual([v["difference_aed"] for v in r["providers"]],[-20,20,20])

    def test_budget_equality_and_utilization_boundary(self):
        self.fixture["provider_envelopes"][0]["monthly_example_budget_aed"]=300
        self.fixture["resource_review_examples"][1]["example_utilization_pct"]=20
        r=finops_report(self.fixture,self.cloud)
        self.assertEqual(r["providers"][0]["difference_aed"],0)
        self.assertEqual(r["providers"][0]["status"],"within_example_budget")
        self.assertEqual(r["resources"][1]["review_status"],"no_threshold_flag")
        self.assertEqual(r["resources"][3]["review_status"],"unknown")

    def test_invalid_amounts_and_samples(self):
        for key,field,values in (("provider_envelopes","monthly_example_budget_aed",(True,0,-1,2.5)),("resource_review_examples","example_utilization_pct",(True,-1,101,2.5))):
            for value in values:
                f=deepcopy(self.fixture)
                f[key][0][field]=value
                with self.assertRaises(ValueError):
                    finops_report(f,self.cloud)

    def test_broken_or_duplicate_references(self):
        for key,field,value in (("provider_envelopes","provider","AWS"),("provider_envelopes","provider","Other"),("resource_review_examples","resource_id","UNKNOWN"),("resource_review_examples","resource_id","AZ-DEMO-DATA")):
            f=deepcopy(self.fixture)
            f[key][0][field]=value
            with self.assertRaises(ValueError):
                finops_report(f,self.cloud)

    def test_nonfictional_source_rejected(self):
        f=deepcopy(self.fixture)
        f["classification"]="real"
        with self.assertRaises(ValueError):
            finops_report(f,self.cloud)

    def test_api_and_dashboard_contract(self):
        with TemporaryDirectory() as tmp:
            app=create_app(Path(tmp)/"demo.sqlite")
            with TestClient(app) as client:
                before=client.get("/api/cases").json()
                response=client.get("/api/finops")
                self.assertEqual(response.status_code,200)
                self.assertEqual(response.json(),load_finops_report(ROOT,self.cloud))
                self.assertEqual(before,client.get("/api/cases").json())
                self.assertEqual([r.methods for r in app.routes if getattr(r,"path",None)=="/api/finops"],[{"GET"}])
                html,js=client.get("/").text,client.get("/app.js").text
                for token in ('href="#finops"','id="finops-scope" role="status"','id="finops-providers"','id="finops-owners"','id="finops-resources"'):
                    self.assertIn(token,html)
                for token in ('api("/api/finops")','renderFinops(finops);','invalidateFinops();'):
                    self.assertIn(token,js)
