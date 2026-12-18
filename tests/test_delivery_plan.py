import copy
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from fastapi.testclient import TestClient
from scripts.portfolio_overview_snapshot import snapshot
from securecloud.app import create_app
from securecloud.delivery_plan import delivery_report

class DeliveryPlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = snapshot()
        cls.assessment, cls.finops, cls.report = r["assessment"], r["finops"], r["deliveryPlan"]
        cls.raw = json.loads((Path(__file__).resolve().parents[1]/"docs/architecture/delivery-planning-scenario.json").read_text())

    def test_totals_and_scope(self):
        self.assertEqual(self.report["summary"], {"gates":6,"requirements":27,"proposed":11,"example_low_days":28,"example_high_days":52})
        self.assertFalse(self.report["actual_budget_approved"])
        self.assertFalse(self.report["production_approved"])
        self.assertEqual(self.report["enterprise_evaluation"], "not_started")
        self.assertEqual(self.report["independent_review"], "pending")
        c = self.report["existing_fictional_cloud_costs"]
        self.assertEqual((c["total_cost"],c["total_envelope"],c["envelope_minus_cost"]),(750,770,20))

    def test_review_order_not_completion(self):
        rows = self.report["work_packages"]
        self.assertEqual([r["predecessor_gate"] for r in rows],[None,"G0","G1","G2","G3","G4"])
        self.assertEqual(rows[2]["status"], "Prior local verification recorded")
        self.assertEqual(rows[-1]["status"], "Not approved")

    def test_invalid_scenarios_rejected(self):
        edits = [
            lambda r: r["work_packages"].reverse(),
            lambda r: r["work_packages"][1]["requirement_ids"].append("ENT-02"),
            lambda r: r["work_packages"][1].update(proposed_requirements=0),
            lambda r: r["work_packages"][2].update(status="Approved"),
            lambda r: r["work_packages"][0].update(example_low_days=9),
            lambda r: r["illustrative_effort_total"].update(low=29),
            lambda r: r["work_packages"][0].update(example_low_days=True),
            lambda r: r["existing_fictional_cloud_costs"]["providers"][0].update(example_cost=301),
            lambda r: r["existing_fictional_cloud_costs"].update(total_cost=749),
            lambda r: r.update(actual_budget_approved=True),
            lambda r: r.update(production_approved=True),
        ]
        for i, edit in enumerate(edits):
            with self.subTest(i=i):
                candidate = copy.deepcopy(self.raw)
                edit(candidate)
                with self.assertRaises(ValueError):
                    delivery_report(candidate,self.assessment,self.finops)

    def test_readonly_endpoint_and_dashboard(self):
        with TemporaryDirectory() as tmp, TestClient(create_app(Path(tmp)/"delivery.sqlite")) as client:
            self.assertEqual(client.get("/api/delivery-plan").json(),self.report)
            self.assertEqual(client.post("/api/delivery-plan",json={}).status_code,405)
            html = client.get("/").text
            for token in ('id="delivery-plan"','href="#delivery-plan"','for="delivery-search"','id="delivery-export"','No approved budget or production release'):
                self.assertIn(token,html)
            self.assertIn("invalidateDeliveryPlan();",client.get("/app.js").text)
