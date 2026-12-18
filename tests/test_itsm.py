"""Synthetic ITSM report contracts; no live operational activity."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from fastapi.testclient import TestClient
from securecloud.app import create_app
from securecloud.architecture_governance import load_architecture_catalog
from securecloud.continuity import load_continuity_fixture, continuity_report
from securecloud.itsm import itsm_report, load_itsm_report

ROOT=Path(__file__).resolve().parents[1]


class ItsmTests(unittest.TestCase):
    def setUp(self):
        self.fixture=json.loads((ROOT/"fixtures/itsm-demo.json").read_text(encoding="utf-8"))
        self.continuity=continuity_report(load_continuity_fixture(ROOT/"fixtures/continuity-demo.json"))
        self.catalog=load_architecture_catalog(ROOT/"fixtures/architecture-governance.json")

    def test_counts_and_scope(self):
        result=load_itsm_report(ROOT,self.continuity,self.catalog)
        self.assertEqual(result["summary"],{"services":4,"review_examples":6,"change_examples":3,"outcomes":{"within_example_target":3,"above_example_target":2,"unknown":1}})
        self.assertEqual(result["classification"],"synthetic")
        self.assertFalse(result["production_approved"])
        self.assertIn("No live ticketing",result["scope"])

    def test_equality_and_missing_outcome(self):
        result=itsm_report(self.fixture,self.continuity,self.catalog)
        rows={r["id"]:r for r in result["reviews"]}
        self.assertEqual(rows["ITSM-DEMO-03"]["example_elapsed_minutes"],rows["ITSM-DEMO-03"]["example_target_minutes"])
        self.assertEqual(rows["ITSM-DEMO-03"]["outcome"],"within_example_target")
        self.assertIsNone(rows["ITSM-DEMO-06"]["example_elapsed_minutes"])
        self.assertEqual(rows["ITSM-DEMO-06"]["outcome"],"unknown")

    def test_catalog_ownership_and_original_gate_status(self):
        before=deepcopy(self.continuity),self.catalog.model_dump()
        result=itsm_report(self.fixture,self.continuity,self.catalog)
        self.assertEqual(before,(self.continuity,self.catalog.model_dump()))
        source={s["id"]:s for s in self.continuity["services"]}
        gates={g.id:g.status for g in self.catalog.gates}
        for row in result["services"]:
            self.assertEqual(row["owner"],source[row["service_id"]]["owner"])
        for row in result["changes"]:
            self.assertEqual(row["gate_status"],gates[row["gate_id"]])
            self.assertFalse(row["approved"])
        self.assertEqual(result["changes"][-1]["gate_status"],"not_approved")

    def test_invalid_targets_or_elapsed(self):
        for key,row,values in (("example_ack_minutes","services",(0,True,-1,1.5)),("example_elapsed_minutes","reviews",(True,-1,1.5))):
            for value in values:
                fixture=deepcopy(self.fixture)
                fixture[row][0][key]=value
                with self.assertRaises(ValueError):
                    itsm_report(fixture,self.continuity,self.catalog)

    def test_broken_references_and_duplicate_ids(self):
        for rows,key,value in (("services","service_id","DEMO-APP"),("reviews","service_id","UNKNOWN"),("reviews","id","ITSM-DEMO-02"),("changes","gate_id","UNKNOWN"),("changes","decision","Approved")):
            fixture=deepcopy(self.fixture)
            fixture[rows][0][key]=value
            with self.assertRaises(ValueError):
                itsm_report(fixture,self.continuity,self.catalog)

    def test_nonfictional_rejected(self):
        self.fixture["classification"]="real"
        with self.assertRaises(ValueError):
            itsm_report(self.fixture,self.continuity,self.catalog)

    def test_api_and_ui_contract(self):
        with TemporaryDirectory() as tmp:
            app=create_app(Path(tmp)/"demo.sqlite")
            with TestClient(app) as client:
                before=client.get("/api/cases").json()
                response=client.get("/api/itsm")
                self.assertEqual(response.status_code,200)
                self.assertEqual(response.json(),load_itsm_report(ROOT,self.continuity,self.catalog))
                self.assertEqual(before,client.get("/api/cases").json())
                self.assertEqual([r.methods for r in app.routes if getattr(r,"path",None)=="/api/itsm"],[{"GET"}])
                html,js=client.get("/").text,client.get("/app.js").text
                for token in ('href="#itsm"','id="itsm-scope" role="status"','id="itsm-services"','id="itsm-reviews"','id="itsm-changes"'):
                    self.assertIn(token,html)
                for token in ('api("/api/itsm")','renderItsm(itsm);','invalidateItsm();'):
                    self.assertIn(token,js)
