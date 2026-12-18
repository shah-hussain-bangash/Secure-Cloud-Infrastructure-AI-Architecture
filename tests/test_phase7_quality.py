"""Regression checks for the generated reference application only."""
import sqlite3
from contextlib import closing
import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from securecloud.app import create_app
from securecloud.drafts import summarize

class QualityTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.db=Path(self.temp.name)/"demo.sqlite3"
        self.client=TestClient(create_app(self.db))
    def tearDown(self):
        self.client.close()
        self.temp.cleanup()
    def case(self):
        return self.client.post("/api/cases",json={"event_id":"EVT-DEMO-02","note":"Synthetic quality example"}).json()["id"]
    def test_review_history_survives_new_revision(self):
        cid=self.case()
        self.client.post(f"/api/cases/{cid}/drafts",json={})
        self.client.post(f"/api/cases/{cid}/drafts/1/review",json={"decision":"accepted_demo","rationale":"Fictional"})
        self.client.post(f"/api/cases/{cid}/drafts",json={})
        snapshot=self.client.get("/api/drafts").json()
        self.assertEqual([d["state"] for d in snapshot["drafts"]],["PENDING_DEMO","ACCEPTED_DEMO"])
        self.assertEqual(snapshot["decisions"][0]["revision"],1)
    def test_multiple_case_counts(self):
        first=self.case()
        second=self.case()
        self.client.post(f"/api/cases/{second}/demo-review",json={"decision":"returned","rationale":"Fictional"})
        counts=self.client.get("/api/report").json()["case_counts"]
        self.assertEqual(counts,{"IN_REVIEW":1,"APPROVED_DEMO":0,"RETURNED_DEMO":1})
        self.assertNotEqual(first,second)
    def test_snapshot_restore(self):
        cid=self.case()
        self.client.post(f"/api/cases/{cid}/drafts",json={})
        self.client.post(f"/api/cases/{cid}/drafts/1/review",json={"decision":"accepted_demo","rationale":"Fictional"})
        dest=Path(self.temp.name)/"copy.sqlite3"
        with closing(sqlite3.connect(self.db)) as source, closing(sqlite3.connect(dest)) as target:
            source.backup(target)
        with TestClient(create_app(dest)) as restored:
            for path in ("/api/cases","/api/drafts","/api/report"):
                self.assertEqual(restored.get(path).json(),self.client.get(path).json())
    def test_demo_environment_labels(self):
        for path in ("/api/inventory","/api/workspace","/api/cloud","/api/report","/api/drafts","/api/evaluation"):
            self.assertEqual(self.client.get(path).json()["classification"],"synthetic")
    def test_wrong_environment_abstains(self):
        data=self.client.get("/api/inventory").json()
        answer=summarize(data["events"][0],{**data["assets"][0],"environment":"other"})
        self.assertEqual(answer["outcome"],"insufficient_evidence")
        self.assertEqual(answer["evidence_refs"],[])
    def test_legacy_case_tables_preserved(self):
        legacy=Path(self.temp.name)/"legacy.sqlite3"
        with closing(sqlite3.connect(legacy)) as db:
            with db:
                db.executescript("""
                CREATE TABLE demo_case(id TEXT PRIMARY KEY,event_id TEXT NOT NULL,note TEXT NOT NULL,state TEXT NOT NULL,created_at TEXT NOT NULL);
                CREATE TABLE demo_history(id INTEGER PRIMARY KEY AUTOINCREMENT,case_id TEXT NOT NULL,kind TEXT NOT NULL,detail TEXT NOT NULL,at TEXT NOT NULL);
                """)
                db.execute("INSERT INTO demo_case VALUES (?,?,?,?,?)",("CASE-DEMO-LEGACY","EVT-DEMO-02","Fictional legacy note","IN_REVIEW","2026-12-18T08:00:00Z"))
        with TestClient(create_app(legacy)) as reopened:
            self.assertEqual(reopened.get("/api/cases").json()["cases"][0]["id"],"CASE-DEMO-LEGACY")
            self.assertEqual(reopened.get("/api/drafts").json()["drafts"],[])
    def test_static_navigation_targets(self):
        from html.parser import HTMLParser
        class Inspector(HTMLParser):
            def __init__(self):
                super().__init__();self.ids=set();self.links=set()
            def handle_starttag(self,tag,attrs):
                props=dict(attrs)
                if "id" in props:self.ids.add(props["id"])
                if tag=="a" and props.get("href","").startswith("#"):self.links.add(props["href"][1:])
        inspector=Inspector();inspector.feed(self.client.get("/").text)
        self.assertTrue(inspector.links)
        self.assertFalse(inspector.links-inspector.ids)

if __name__=="__main__":
    unittest.main()
