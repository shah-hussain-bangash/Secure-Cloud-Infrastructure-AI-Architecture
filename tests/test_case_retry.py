"""Durable case receipts: replay, payload binding, access, rollback and races."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from fastapi.testclient import TestClient
from securecloud.access import AccessSettings
from securecloud.app import create_app

PAYLOAD={"event_id":"EVT-DEMO-02","note":"PRIVATE-RETRY-NOTE"}


class CaseRetryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        cls.public=cls.key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo).decode()
        cls.settings=AccessSettings("bearer",cls.public,"urn:retry-test","retry-api","workspace-a")

    def setUp(self):
        temp=TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.path=Path(temp.name)/"retry.sqlite"
        self.client=TestClient(create_app(self.path,access_settings=self.settings));self.addCleanup(self.client.close)

    def headers(self,key="retry-key-1",subject="PRIVATE-ANALYST",roles=None,workspace="workspace-a"):
        now=datetime.now(timezone.utc)
        token=jwt.encode({"sub":subject,"roles":roles or ["analyst"],"workspace_id":workspace,
            "iss":self.settings.issuer,"aud":self.settings.audience,"iat":now,"exp":now+timedelta(minutes=5)},self.key,algorithm="RS256")
        result={"Authorization":"Bearer "+token}
        if key is not None:result["Idempotency-Key"]=key
        return result

    def counts(self):
        with closing(sqlite3.connect(self.path)) as db:
            return tuple(db.execute("SELECT COUNT(*) FROM "+name).fetchone()[0] for name in ("demo_case","demo_history","demo_case_actor","demo_case_request"))

    def test_same_key_replays_receipt_without_duplicate_workflow(self):
        first=self.client.post("/api/cases",headers=self.headers(),json=PAYLOAD)
        second=self.client.post("/api/cases",headers=self.headers(),json=PAYLOAD)
        self.assertEqual((first.status_code,second.status_code),(201,200))
        self.assertEqual(first.json(),second.json())
        self.assertEqual(first.headers["idempotency-replayed"],"false")
        self.assertEqual(second.headers["idempotency-replayed"],"true")
        self.assertEqual(self.counts(),(1,1,1,1))

    def test_trimmed_note_is_the_same_creation_payload(self):
        first=self.client.post("/api/cases",headers=self.headers(),json=PAYLOAD)
        second=self.client.post("/api/cases",headers=self.headers(),json={**PAYLOAD,"note":"  "+PAYLOAD["note"]+"  "})
        self.assertEqual(second.status_code,200);self.assertEqual(first.json(),second.json())

    def test_conflicting_note_is_rejected_without_disclosure_or_mutation(self):
        self.client.post("/api/cases",headers=self.headers(),json=PAYLOAD)
        before=self.counts()
        result=self.client.post("/api/cases",headers=self.headers(),json={**PAYLOAD,"note":"PRIVATE-OTHER-NOTE"})
        self.assertEqual(result.status_code,409);self.assertEqual(self.counts(),before)
        for text in ("PRIVATE-RETRY","PRIVATE-OTHER","PRIVATE-ANALYST","retry-key-1"):
            self.assertNotIn(text,result.text)

    def test_conflicting_event_is_rejected(self):
        self.client.post("/api/cases",headers=self.headers(),json=PAYLOAD)
        result=self.client.post("/api/cases",headers=self.headers(),json={**PAYLOAD,"event_id":"OTHER-EVENT"})
        self.assertEqual(result.status_code,409);self.assertEqual(self.counts(),(1,1,1,1))

    def test_different_keys_allow_distinct_intentional_cases(self):
        first=self.client.post("/api/cases",headers=self.headers("first"),json=PAYLOAD)
        second=self.client.post("/api/cases",headers=self.headers("second"),json=PAYLOAD)
        self.assertEqual((first.status_code,second.status_code),(201,201))
        self.assertNotEqual(first.json()["id"],second.json()["id"])

    def test_missing_key_preserves_existing_creation_behavior(self):
        for _ in range(2):
            result=self.client.post("/api/cases",headers=self.headers(None),json=PAYLOAD)
            self.assertEqual(result.status_code,201);self.assertNotIn("idempotency-replayed",result.headers)
        self.assertEqual(self.counts(),(2,2,2,0))

    def test_keys_are_scoped_to_subject_not_shared_with_another_actor(self):
        first=self.client.post("/api/cases",headers=self.headers(),json=PAYLOAD)
        second=self.client.post("/api/cases",headers=self.headers(subject="PRIVATE-OTHER-ACTOR"),json=PAYLOAD)
        self.assertEqual(second.status_code,201);self.assertNotEqual(first.json()["id"],second.json()["id"])
        self.assertEqual(self.counts(),(2,2,2,2))

    def test_role_and_workspace_validation_precede_replay(self):
        self.client.post("/api/cases",headers=self.headers(),json=PAYLOAD)
        self.assertEqual(self.client.post("/api/cases",headers=self.headers(roles=["viewer"]),json=PAYLOAD).status_code,403)
        self.assertEqual(self.client.post("/api/cases",headers=self.headers(workspace="workspace-b"),json=PAYLOAD).status_code,401)
        self.assertEqual(self.client.post("/api/cases",headers={"Idempotency-Key":"retry-key-1"},json=PAYLOAD).status_code,401)
        self.assertEqual(self.counts(),(1,1,1,1))

    def test_invalid_keys_are_rejected_and_not_echoed(self):
        for key in ("","PRIVATE KEY","x"*129,"private#key"):
            with self.subTest(key_length=len(key)):
                result=self.client.post("/api/cases",headers=self.headers(key),json=PAYLOAD)
                self.assertEqual(result.status_code,422)
                self.assertNotIn("PRIVATE KEY",result.text);self.assertNotIn("private#key",result.text)
        self.assertEqual(self.counts(),(0,0,0,0))
        self.assertEqual(self.client.post("/api/cases",headers=self.headers("x"*128),json=PAYLOAD).status_code,201)

    def test_failed_validation_does_not_reserve_key(self):
        first=self.client.post("/api/cases",headers=self.headers(),json={**PAYLOAD,"event_id":"missing"})
        self.assertEqual(first.status_code,400);self.assertEqual(self.counts(),(0,0,0,0))
        self.assertEqual(self.client.post("/api/cases",headers=self.headers(),json=PAYLOAD).status_code,201)

    def test_receipt_survives_application_restart(self):
        first=self.client.post("/api/cases",headers=self.headers(),json=PAYLOAD)
        with TestClient(create_app(self.path,access_settings=self.settings)) as reopened:
            replay=reopened.post("/api/cases",headers=self.headers(),json=PAYLOAD)
        self.assertEqual(replay.status_code,200);self.assertEqual(first.json(),replay.json())
        self.assertEqual(self.counts(),(1,1,1,1))

    def test_original_receipt_is_not_a_current_state_claim(self):
        first=self.client.post("/api/cases",headers=self.headers(),json=PAYLOAD);case=first.json()["id"]
        review=self.client.post(f"/api/cases/{case}/demo-review",headers=self.headers(None,subject="reviewer-b",roles=["reviewer"]),json={"decision":"approved","rationale":"Generated review"})
        self.assertEqual(review.status_code,200)
        replay=self.client.post("/api/cases",headers=self.headers(),json=PAYLOAD)
        self.assertEqual(replay.json(),first.json());self.assertEqual(replay.status_code,200)
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute("SELECT state FROM demo_case WHERE id=?",(case,)).fetchone()[0],"APPROVED_DEMO")

    def test_concurrent_same_key_requests_commit_one_case(self):
        with TestClient(create_app(self.path,access_settings=self.settings)) as other,ThreadPoolExecutor(max_workers=2) as executor:
            results=list(executor.map(lambda client:client.post("/api/cases",headers=self.headers(),json=PAYLOAD),[self.client,other]))
        self.assertEqual(sorted(r.status_code for r in results),[200,201])
        self.assertEqual(results[0].json(),results[1].json());self.assertEqual(self.counts(),(1,1,1,1))

    def test_receipt_write_failure_rolls_back_case_history_and_author(self):
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("CREATE TRIGGER reject_retry BEFORE INSERT ON demo_case_request BEGIN SELECT RAISE(ABORT,'Generated insert failure'); END");db.commit()
        with TestClient(create_app(self.path,access_settings=self.settings),raise_server_exceptions=False) as failing:
            self.assertEqual(failing.post("/api/cases",headers=self.headers(),json=PAYLOAD).status_code,500)
        self.assertEqual(self.counts(),(0,0,0,0))
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("DROP TRIGGER reject_retry");db.commit()
        self.assertEqual(self.client.post("/api/cases",headers=self.headers(),json=PAYLOAD).status_code,201)

    def test_recovery_preserves_receipt_and_does_not_export_private_metadata(self):
        self.client.post("/api/cases",headers=self.headers(),json=PAYLOAD)
        before=self.path.read_bytes()
        result=self.client.post("/api/recovery/rehearse",headers=self.headers(None,subject="admin-b",roles=["admin"]))
        self.assertEqual(result.status_code,200);self.assertTrue(result.json()["passed"])
        row=next(r for r in result.json()["tables"] if r["table"]=="demo_case_request")
        self.assertEqual(row["rows"],1);self.assertTrue(row["matched"]);self.assertEqual(self.path.read_bytes(),before)
        for text in ("PRIVATE-ANALYST","retry-key-1","PRIVATE-RETRY"):
            self.assertNotIn(text,result.text)
