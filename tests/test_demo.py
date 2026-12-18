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
    def test_portal_served(self):
        self.assertIn("SecureCloud AI",self.client.get("/").text)

if __name__ == "__main__":
    unittest.main()
