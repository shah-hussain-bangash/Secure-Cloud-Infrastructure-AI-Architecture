"""Source-bound local gates and isolated-pilot API, without invented human approval."""
import copy
from datetime import datetime,timedelta,timezone
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from concurrent.futures import ThreadPoolExecutor
import unittest
from unittest.mock import patch
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from fastapi.testclient import TestClient
from securecloud.access import AccessSettings
from securecloud.app import create_app
from securecloud.enterprise_delivery import delivery_report,reference_verified,postgres_verified,load_catalog,REFERENCE_CRITERIA,POSTGRES_CRITERIA,REFERENCE_PROOF,POSTGRES_PROOF
from securecloud.pilot_rehearsal import PilotError

ROOT=Path(__file__).resolve().parents[1]
SOURCE="a"*64


def reference_record():
    return {"format_version":1,"source_id":SOURCE,"classification":"local_reference_acceptance",
            "quality":{"environment":{"reference_environment_matches":True},
                "tests":{"run":305,"successful":True,"failures":0,"errors":0,"skipped":0,"expected_failures":0,"unexpected_successes":0},
                "decision":{"criteria":{name:True for name in REFERENCE_CRITERIA},"local_reference_accepted":True,"production_ready":False}},
            "browser":{"fixture":{"passed":True,"checks":30},"bearer":{"passed":True,"checks":30}}}


class DeliveryProofTests(unittest.TestCase):
    def setUp(self):
        temp=TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name)
        (self.root/"fixtures").mkdir();(self.root/"evidence").mkdir()
        (self.root/"fixtures/enterprise-delivery-plan.json").write_bytes((ROOT/"fixtures/enterprise-delivery-plan.json").read_bytes())

    def write(self,name,record):
        (self.root/name).write_text(json.dumps(record),encoding="utf-8")

    def report(self,environment_match=True,pilot=None):
        with patch("securecloud.enterprise_delivery.describe_package",return_value={"available":True,"content_id":SOURCE}),patch("securecloud.enterprise_delivery.environment_status",return_value={"reference_environment_matches":environment_match}):
            return delivery_report(self.root,"demo","sqlite",last_pilot=pilot,can_rehearse=True)

    def test_ten_phases_never_imply_enterprise_approval(self):
        report=self.report()
        self.assertEqual({p["id"] for p in report["phases"]},{f"R{i:02}" for i in range(1,11)})
        self.assertEqual(report["summary"]["local_gates_verified"],0)
        self.assertFalse(report["enterprise_release_approved"]);self.assertFalse(report["production_ready"])

    def test_matching_reference_proof_closes_only_local_gate(self):
        self.write(REFERENCE_PROOF,reference_record())
        report=self.report()
        self.assertTrue(report["phases"][0]["local_gate_verified"])
        self.assertEqual(report["summary"]["local_gates_verified"],1)
        self.assertFalse(report["independent_approval"]);self.assertFalse(report["enterprise_release_approved"])

    def test_changed_source_invalidates_recorded_proof(self):
        record=reference_record();record["source_id"]="b"*64;self.write(REFERENCE_PROOF,record)
        self.assertFalse(self.report()["phases"][0]["local_gate_verified"])

    def test_active_runtime_mismatch_keeps_gate_open(self):
        self.write(REFERENCE_PROOF,reference_record())
        self.assertFalse(self.report(environment_match=False)["phases"][0]["local_gate_verified"])

    def test_skips_failed_browser_or_missing_criteria_block_proof(self):
        for change in ("skip","browser","criteria"):
            record=reference_record()
            if change=="skip":record["quality"]["tests"]["skipped"]=1
            elif change=="browser":record["browser"]["bearer"]["passed"]=False
            else:record["quality"]["decision"]["criteria"].pop("integrated_checks")
            with self.subTest(change=change):self.assertFalse(reference_verified(record))

    def test_malformed_nested_proof_fails_closed(self):
        for value in (None,[],{"classification":"local_reference_acceptance","quality":[]},{"classification":"local_reference_acceptance","quality":{"tests":{"run":"many"}}}):
            with self.subTest(value=value):self.assertFalse(reference_verified(value))

    def test_incomplete_engine_proof_does_not_verify_postgres(self):
        record={"format_version":1,"source_id":SOURCE,"classification":"isolated_postgresql_acceptance","passed":True,"production_ready":False,"checks":{name:True for name in POSTGRES_CRITERIA}}
        self.assertTrue(postgres_verified(record));self.write(POSTGRES_PROOF,record)
        self.assertTrue(next(p for p in self.report()["phases"] if p["id"]=="R04")["local_gate_verified"])
        record["checks"]["dump_restore_parity"]=False
        self.assertFalse(postgres_verified(record))

    def test_generated_pilot_does_not_close_human_or_provider_gates(self):
        report=self.report(pilot={"passed_local_rehearsal":True})
        self.assertEqual(report["summary"]["local_gates_verified"],0)
        self.assertIn("enterprise decision pending",report["phases"][-1]["status"])
        self.assertTrue(all(not p["enterprise_release_authority"] for p in report["phases"]))

    def test_invalid_catalog_or_path_is_rejected(self):
        path=self.root/"fixtures/enterprise-delivery-plan.json"
        data=json.loads(path.read_text(encoding="utf-8"));data["phases"][0]["evidence"]=["docs/../../private.txt"]
        path.write_text(json.dumps(data),encoding="utf-8")
        with self.assertRaises(ValueError):load_catalog(self.root)

    def test_oversized_proof_is_ignored(self):
        (self.root/REFERENCE_PROOF).write_text("x"*131073,encoding="utf-8")
        self.assertEqual(self.report()["summary"]["local_gates_verified"],0)


class PilotApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        public=cls.key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo).decode()
        cls.settings=AccessSettings("bearer",public,"urn:delivery-test","delivery-api","delivery-test")

    def setUp(self):
        temp=TemporaryDirectory();self.addCleanup(temp.cleanup);self.path=Path(temp.name)/"active.sqlite"
        self.client=TestClient(create_app(self.path,access_settings=self.settings));self.addCleanup(self.client.close)

    def headers(self,role="admin"):
        now=datetime.now(timezone.utc)
        return {"Authorization":"Bearer "+jwt.encode({"sub":"generated-"+role,"roles":[role],"workspace_id":self.settings.workspace_id,
            "iss":self.settings.issuer,"aud":self.settings.audience,"iat":now,"exp":now+timedelta(minutes=5)},self.key,algorithm="RS256")}

    def test_read_requires_auth_and_non_admin_cannot_run(self):
        self.assertEqual(self.client.get("/api/development-status").status_code,401)
        for role in ("viewer","analyst","reviewer"):
            report=self.client.get("/api/development-status",headers=self.headers(role))
            self.assertEqual(report.status_code,200);self.assertFalse(report.json()["pilot"]["can_rehearse"])
            self.assertEqual(self.client.post("/api/pilot/rehearse",headers=self.headers(role)).status_code,403)

    def test_isolated_pilot_passes_without_changing_active_database(self):
        before=self.path.read_bytes()
        response=self.client.post("/api/pilot/rehearse",headers=self.headers())
        self.assertEqual(response.status_code,200);report=response.json()
        self.assertTrue(report["passed_local_rehearsal"]);self.assertGreaterEqual(len(report["checks"]),15)
        self.assertFalse(report["active_workspace_modified"]);self.assertFalse(report["temporary_workspace_retained"])
        self.assertEqual(report["human_participants"],0);self.assertFalse(report["human_identity_established"])
        self.assertFalse(report["enterprise_release_approved"]);self.assertEqual(before,self.path.read_bytes())
        status=self.client.get("/api/development-status",headers=self.headers()).json()
        self.assertEqual(status["pilot"]["last_rehearsal"],report);self.assertFalse(status["enterprise_release_approved"])

    def test_failure_clears_result_and_releases_lock(self):
        with patch("securecloud.app.rehearse_pilot",side_effect=PilotError("Generated controlled failure")):
            self.assertEqual(self.client.post("/api/pilot/rehearse",headers=self.headers()).status_code,422)
        self.assertIsNone(self.client.get("/api/development-status",headers=self.headers()).json()["pilot"]["last_rehearsal"])
        with patch("securecloud.app.rehearse_pilot",return_value={"passed_local_rehearsal":True,"checks":{"generated":True}}):
            self.assertEqual(self.client.post("/api/pilot/rehearse",headers=self.headers()).status_code,200)

    def test_concurrent_run_is_rejected_without_second_workspace(self):
        entered,release=Event(),Event()
        def paused():
            entered.set()
            if not release.wait(10):raise PilotError("Generated timeout")
            return {"passed_local_rehearsal":True,"checks":{"generated":True}}
        with patch("securecloud.app.rehearse_pilot",side_effect=paused) as mock,ThreadPoolExecutor(max_workers=1) as executor:
            pending=executor.submit(self.client.post,"/api/pilot/rehearse",headers=self.headers())
            try:
                self.assertTrue(entered.wait(5))
                self.assertEqual(self.client.post("/api/pilot/rehearse",headers=self.headers()).status_code,409)
            finally:release.set()
            self.assertEqual(pending.result(timeout=5).status_code,200);self.assertEqual(mock.call_count,1)

    def test_report_is_session_local_not_persistent_approval(self):
        with patch("securecloud.app.rehearse_pilot",return_value={"passed_local_rehearsal":True,"checks":{"generated":True}}):
            self.client.post("/api/pilot/rehearse",headers=self.headers())
        with TestClient(create_app(self.path,access_settings=self.settings)) as restarted:
            value=restarted.get("/api/development-status",headers=self.headers()).json()
        self.assertIsNone(value["pilot"]["last_rehearsal"]);self.assertFalse(value["enterprise_release_approved"])

    def test_explicit_connection_setting_must_be_boolean(self):
        with self.assertRaises(ValueError):create_app(self.path,access_settings=self.settings,allow_external_connections="false")
