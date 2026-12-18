import copy
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from fastapi.testclient import TestClient
from scripts.portfolio_overview_snapshot import snapshot
from securecloud.app import create_app
from securecloud.business_value import business_value_report

class BusinessValueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = snapshot()
        cls.executive, cls.assessment, cls.grc, cls.report = (r[k] for k in ("executivePlan","assessment","grc","businessValue"))
        cls.raw = json.loads((Path(__file__).resolve().parents[1]/"fixtures/business-value-demo.json").read_text(encoding="utf-8"))

    def test_scope_and_no_measured_kpis(self):
        self.assertEqual(self.report["summary"],{"objectives":5,"scenarios":3,"measured_kpis":0,"proposed_decisions":5})
        for key in ("actual_measurement_available","budget_approved","production_approved"):
            self.assertIs(self.report[key],False)
        for o in self.report["objectives"]:
            self.assertIsNone(o["observed_value"])
            self.assertFalse(o["target_approved"])
            self.assertEqual(o["measurement_status"],"not_measured")

    def test_reference_reconciliation(self):
        workstreams = {r["id"]:r for r in self.executive["workstreams"]}
        for o in self.report["objectives"]:
            w = workstreams[o["workstream_id"]]
            self.assertEqual(o["proposed_owner"],w["owner"])
            self.assertEqual([r["id"] for r in o["requirements"]],w["requirement_ids"])
            self.assertEqual(o["gate_ids"],w["gate_ids"])
            expected = [r["id"] for r in self.grc["risks"] if set(r["requirements"]) & set(w["requirement_ids"])]
            self.assertEqual([r["id"] for r in o["fictional_risk_refs"]],expected)

    def test_one_year_arithmetic(self):
        self.assertEqual([(s["initial_example_cost_aed"],s["example_year_one_tco_aed"],s["example_year_one_net_value_aed"],s["example_roi_pct"]) for s in self.report["scenarios"]],
                         [(45000,53000,-18000,"-33.96"),(110000,130000,25000,"19.23"),(135000,165000,-15000,"-9.09")])
        self.assertTrue(all(not s["approved"] for s in self.report["scenarios"]))

    def test_invalid_fixture_examples(self):
        edits = [
            lambda r: r["objectives"].pop(),
            lambda r: r["objectives"][1].update(workstream_id="PLAN-DEMO-01"),
            lambda r: r["objectives"][0].update(proposed_target=101),
            lambda r: r["objectives"][2].update(proposed_target=12),
            lambda r: r["objectives"][0].update(example_baseline=True),
            lambda r: r["objectives"][0].update(observed_value=99),
            lambda r: r["scenarios"][0].update(scenario_id="UNKNOWN"),
            lambda r: r["scenarios"][0].update(example_annual_gross_benefit_aed=-1),
            lambda r: r.update(horizon_months=24),
            lambda r: r.update(actual_measurement_available=True),
            lambda r: r.update(budget_approved=True),
            lambda r: r.update(production_approved=True),
        ]
        for i, edit in enumerate(edits):
            with self.subTest(i=i):
                raw = copy.deepcopy(self.raw); edit(raw)
                with self.assertRaises(ValueError): business_value_report(raw,self.executive,self.assessment,self.grc)

    def test_readonly_portal(self):
        with TemporaryDirectory() as t, TestClient(create_app(Path(t)/"value.sqlite")) as client:
            self.assertEqual(client.get("/api/business-value").json(),self.report)
            self.assertEqual(client.post("/api/business-value",json={}).status_code,405)
            html=client.get("/").text
            for token in ('id="business-value"','href="#business-value"','for="value-search"','id="value-export"','Baselines are invented'):
                self.assertIn(token,html)
            self.assertIn("invalidateBusinessValue();",client.get("/app.js").text)
