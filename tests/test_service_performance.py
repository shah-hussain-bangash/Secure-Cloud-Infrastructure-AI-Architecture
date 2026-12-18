import copy
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from fastapi.testclient import TestClient
from scripts.portfolio_overview_snapshot import snapshot
from securecloud.app import create_app
from securecloud.service_performance import performance_report

class ServicePerformanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = snapshot()
        cls.itsm, cls.continuity, cls.report = (r[k] for k in ("itsm","continuity","servicePerformance"))
        cls.raw = json.loads((Path(__file__).resolve().parents[1]/"fixtures/service-performance-demo.json").read_text(encoding="utf-8"))

    def test_scope_and_counts(self):
        self.assertEqual(self.report["summary"],{"services":4,"availability_within_example":1,"availability_gap_example":2,"availability_unknown":1,"capacity_review_examples":1,"capacity_unknown":1,"actual_measurements":0})
        for key in ("live_monitoring","actual_measurement_available","service_targets_approved","production_approved"):
            self.assertIs(self.report[key],False)
        for row in self.report["services"]:
            self.assertIsNone(row["actual_observed_availability_pct"])
            self.assertIsNone(row["actual_observed_capacity_pct"])
            self.assertEqual(row["improvement_status"],"proposed_only")

    def test_exact_examples_and_unknowns(self):
        self.assertEqual([(r["example_availability_pct"],r["example_demand_to_capacity_pct"]) for r in self.report["services"]],
                         [("99.50","80.00"),("98.20","95.00"),(None,None),("99.00","75.00")])
        self.assertEqual(self.report["services"][2]["availability_state"],"unknown")
        self.assertEqual(self.report["services"][2]["capacity_state"],"unknown")
        modified=copy.deepcopy(self.raw)
        modified["services"][0]["availability_example"]={"eligible_minutes":20001,"unavailable_minutes":101}
        modified["services"][0]["capacity_example"]["demand_units"]=85
        row=performance_report(modified,self.itsm,self.continuity)["services"][0]
        self.assertEqual(row["availability_state"],"below_example_target")
        self.assertEqual(row["capacity_state"],"review_example")
        # Rounded display can equal target without incorrectly passing.
        modified["services"][0]["availability_example"]={"eligible_minutes":100001,"unavailable_minutes":501}
        row=performance_report(modified,self.itsm,self.continuity)["services"][0]
        self.assertEqual((row["example_availability_pct"],row["availability_state"]),("99.50","below_example_target"))

    def test_itsm_and_recovery_reconciled(self):
        for row in self.report["services"]:
            sid=row["service_id"]
            source=next(r for r in self.itsm["services"] if r["service_id"]==sid)
            rec=next(r for r in self.continuity["services"] if r["id"]==sid)
            self.assertEqual((row["service"],row["proposed_owner"],row["acknowledgement_target_minutes"]),(source["service"],source["owner"],source["example_ack_minutes"]))
            self.assertEqual(row["recovery_tabletop_outcome"],rec["outcome"])
            self.assertEqual(sum(row["acknowledgement_example_counts"].values()),sum(r["service_id"]==sid for r in self.itsm["reviews"]))

    def test_invalid_scenarios(self):
        edits=[
            lambda r:r["services"].pop(),
            lambda r:r["services"][1].update(service_id="DEMO-DATA"),
            lambda r:r["services"][0].update(availability_target_bps=10001),
            lambda r:r["services"][0]["availability_example"].update(eligible_minutes=0),
            lambda r:r["services"][0]["availability_example"].update(unavailable_minutes=10001),
            lambda r:r["services"][0]["capacity_example"].update(capacity_units=0),
            lambda r:r["services"][0]["capacity_example"].update(demand_units=True),
            lambda r:r.update(capacity_review_threshold_pct=0),
            lambda r:r.update(live_monitoring=True),
            lambda r:r.update(actual_measurement_available=True),
            lambda r:r.update(service_targets_approved=True),
            lambda r:r.update(production_approved=True),
        ]
        for i,edit in enumerate(edits):
            with self.subTest(i=i):
                raw=copy.deepcopy(self.raw);edit(raw)
                with self.assertRaises(ValueError): performance_report(raw,self.itsm,self.continuity)

    def test_readonly_portal(self):
        with TemporaryDirectory() as t, TestClient(create_app(Path(t)/"service.sqlite")) as client:
            self.assertEqual(client.get("/api/service-performance").json(),self.report)
            self.assertEqual(client.post("/api/service-performance",json={}).status_code,405)
            html=client.get("/").text
            for token in ('id="service-performance"','href="#service-performance"','for="performance-filter"','id="performance-export"'):
                self.assertIn(token,html)
            self.assertIn("invalidateServicePerformance();",client.get("/app.js").text)
