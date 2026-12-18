import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from securecloud.app import create_app, load_fixture

class DemoTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "demo.sqlite3"
        self.client = TestClient(create_app(self.path))
    def tearDown(self):
        self.client.close()
        self.tmp.cleanup()
    def test_fixture_counts(self):
        self.assertEqual(load_fixture()["intake_counts"], {"accepted":3,"duplicates":1,"rejected":1})
    def test_inventory(self):
        response = self.client.get("/api/inventory")
        self.assertEqual(response.status_code,200)
        self.assertEqual(len(response.json()["assets"]),3)
        self.assertEqual(response.json()["classification"],"synthetic")
    def test_health(self):
        self.assertEqual(self.client.get("/api/health").json()["identity"],"not implemented")
    def test_reject_unknown_event(self):
        self.assertEqual(self.client.post("/api/cases",json={"event_id":"unknown","note":"example"}).status_code,400)
    def test_reject_blank_note(self):
        self.assertEqual(self.client.post("/api/cases",json={"event_id":"EVT-DEMO-02","note":" "}).status_code,422)
    def test_case_persistence_and_review(self):
        result=self.client.post("/api/cases",json={"event_id":"EVT-DEMO-02","note":"Review synthetic device record"})
        self.assertEqual(result.status_code,201)
        cid=result.json()["id"]
        self.assertEqual(self.client.post(f"/api/cases/{cid}/demo-review",json={"decision":"approved","rationale":"Synthetic example only"}).status_code,200)
        self.assertEqual(self.client.post(f"/api/cases/{cid}/demo-review",json={"decision":"returned","rationale":"Repeat"}).status_code,409)
        with TestClient(create_app(self.path)) as restarted:
            snapshot=restarted.get("/api/cases").json()
            self.assertEqual(snapshot["cases"][0]["state"],"APPROVED_DEMO")
            self.assertEqual(len(snapshot["history"]),2)
    def test_workspace_references(self):
        data = self.client.get("/api/workspace").json()
        self.assertEqual(data["classification"],"synthetic")
        self.assertEqual(len(data["asset_profiles"]),3)
        fixture = self.client.get("/api/inventory").json()
        self.assertEqual({x["asset_id"] for x in data["asset_profiles"]},{x["asset_id"] for x in fixture["assets"]})
        self.assertTrue({x["evidence_ref"] for x in data["asset_profiles"]} <= {x["event_id"] for x in fixture["events"]})
    def test_risk_control_links(self):
        data = self.client.get("/api/workspace").json()
        self.assertEqual(len(data["controls"]),8)
        self.assertTrue(all(r["control"] in {c["id"] for c in data["controls"]} for r in data["risks"]))
    def test_empty_report(self):
        report = self.client.get("/api/report").json()
        self.assertEqual(report["asset_count"],3)
        self.assertEqual(report["classification"],"synthetic")
        self.assertEqual(sum(report["domains"].values()),3)
        self.assertEqual(sum(report["case_counts"].values()),0)
        self.assertEqual(report["history_count"],0)
    def test_report_aggregate_excludes_notes(self):
        result = self.client.post("/api/cases",json={"event_id":"EVT-DEMO-02","note":"Fictional sensitive text for omission"})
        cid = result.json()["id"]
        self.assertEqual(self.client.get("/api/report").json()["case_counts"]["IN_REVIEW"],1)
        self.client.post(f"/api/cases/{cid}/demo-review",json={"decision":"returned","rationale":"Fictional private rationale"})
        report = self.client.get("/api/report")
        self.assertEqual(report.json()["case_counts"]["RETURNED_DEMO"],1)
        self.assertEqual(report.json()["history_count"],2)
        self.assertNotIn("Fictional sensitive text",report.text)
        self.assertNotIn("Fictional private rationale",report.text)
    def test_evaluation_regression(self):
        data = self.client.get("/api/evaluation").json()
        self.assertEqual(data["total"],10)
        self.assertEqual(data["passed"],10)
        self.assertEqual(data["evaluation"],"deterministic contract regression")
    def test_case_draft_and_exact_revision(self):
        case = self.client.post("/api/cases",json={"event_id":"EVT-DEMO-02","note":"Fictional note not in summary"}).json()["id"]
        a = self.client.post(f"/api/cases/{case}/drafts",json={})
        self.assertEqual(a.status_code,201)
        self.assertEqual(a.json()["body"]["evidence_refs"],["EVT-DEMO-02"])
        self.assertNotIn("Fictional note",a.json()["body"]["summary"])
        b = self.client.post(f"/api/cases/{case}/drafts",json={})
        self.assertEqual(b.json()["revision"],2)
        self.assertEqual(self.client.post(f"/api/cases/{case}/drafts/1/review",json={"decision":"accepted_demo","rationale":"Example"}).status_code,409)
        result=self.client.post(f"/api/cases/{case}/drafts/2/review",json={"decision":"accepted_demo","rationale":"Example only"})
        self.assertEqual(result.json()["state"],"ACCEPTED_DEMO")
        self.assertEqual(self.client.post(f"/api/cases/{case}/drafts/2/review",json={"decision":"returned_demo","rationale":"Repeat"}).status_code,409)
        with TestClient(create_app(self.path)) as restarted:
            data=restarted.get("/api/drafts").json()
            self.assertEqual([x["state"] for x in data["drafts"]],["ACCEPTED_DEMO","SUPERSEDED"])
            self.assertEqual(len(data["decisions"]),1)
            self.assertEqual(data["decisions"][0]["revision"],2)
    def test_unknown_case_draft(self):
        self.assertEqual(self.client.post("/api/cases/unknown/drafts",json={}).status_code,404)
    def test_draft_review_does_not_change_case_state(self):
        case=self.client.post("/api/cases",json={"event_id":"EVT-DEMO-01","note":"Demo"}).json()["id"]
        self.client.post(f"/api/cases/{case}/drafts",json={})
        self.assertEqual(self.client.post(f"/api/cases/{case}/drafts/1/review",json={"decision":"returned_demo","rationale":" "}).status_code,422)
        self.client.post(f"/api/cases/{case}/drafts/1/review",json={"decision":"returned_demo","rationale":"Example"})
        self.assertEqual(self.client.get("/api/cases").json()["cases"][0]["state"],"IN_REVIEW")
        self.assertNotIn("Example",self.client.get("/api/report").text)
    def test_portal_served(self):
        html = self.client.get("/").text
        self.assertIn("SecureCloud AI",html)
        for section in ["domains","risks","controls","reports","assistant","evaluation"]:
            self.assertIn(f'id="{section}"',html)
        self.assertEqual(self.client.get("/app.js").status_code,200)
        self.assertEqual(self.client.get("/style.css").status_code,200)

if __name__ == "__main__":
    unittest.main()
