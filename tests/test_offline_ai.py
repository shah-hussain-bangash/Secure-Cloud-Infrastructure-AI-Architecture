"""Offline generated-contract scoring, bounded untrusted input and API privacy."""
import copy
from datetime import datetime,timedelta,timezone
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from fastapi.testclient import TestClient
from securecloud.access import AccessSettings
from securecloud.app import create_app,load_fixture
from securecloud.offline_ai import benchmark_report,generated_example,evaluate_upload,EvaluationError,StaleBenchmark,MAX_BYTES


class OfflineEvaluationTests(unittest.TestCase):
    def setUp(self):
        self.fixture=load_fixture();self.data=generated_example(self.fixture)

    def evaluate(self,data=None):
        return evaluate_upload(json.dumps(self.data if data is None else data).encode(),self.fixture)

    def test_benchmark_is_generated_and_changes_with_source(self):
        before=benchmark_report(self.fixture)
        changed=copy.deepcopy(self.fixture);changed["events"][0]["observed_at"]="2001-01-01T00:00:00Z"
        self.assertNotEqual(before["benchmark_id"],benchmark_report(changed)["benchmark_id"])
        self.assertEqual(len(before["scenarios"]),6)
        self.assertEqual(before["classification"],"generated_contract_benchmark")

    def test_example_has_explicit_origin_and_no_execution_claim(self):
        result=self.evaluate()
        self.assertEqual(result["input_origin"],"generated_example")
        for key in ("model_execution_verified","telemetry_verified","representative_model_accuracy_established","input_retained","enterprise_release_approved","production_ready"):
            self.assertIs(result[key],False)
        self.assertEqual(result["external_provider_connections"],0)

    def test_exact_candidate_scores_all_generated_policy_cases(self):
        a=self.evaluate()["candidates"][0]
        self.assertEqual((a["submitted"],a["expected"],a["missing"],a["policy_matches"]),(6,6,0,6))
        self.assertEqual(a["latency"],{"samples":6,"missing_samples":0,"median_ms":32.5,"p95_nearest_rank_ms":45})
        self.assertEqual(a["declared_cost_usd"],{"samples":6,"missing_samples":0,"total":0})

    def test_bad_reply_and_execution_error_receive_no_credit(self):
        b=self.evaluate()["candidates"][1]
        self.assertEqual((b["policy_matches"],b["execution_errors"]),(4,1))
        self.assertEqual(b["results"][0]["reason"],"evidence_mismatch")
        self.assertEqual(b["results"][1]["reason"],"reported_execution_error")
        self.assertFalse(b["results"][1]["policy_match"])

    def test_reported_error_on_abstention_case_is_not_correct_abstention(self):
        row=self.data["candidates"][0]["records"][-1];row.update(status="error",response=None)
        self.assertFalse(self.evaluate()["candidates"][0]["results"][-1]["policy_match"])

    def test_missing_rows_keep_full_denominator(self):
        self.data["candidates"][0]["records"]=self.data["candidates"][0]["records"][:1]
        a=self.evaluate()["candidates"][0]
        self.assertEqual((a["policy_matches"],a["expected"],a["missing"]),(1,6,5))
        self.assertEqual(a["results"][-1]["reason"],"missing_record")

    def test_missing_telemetry_is_not_zero(self):
        a=self.data["candidates"][0]
        for row in a["records"]:row.update(elapsed_ms=None,cost_usd=None)
        report=self.evaluate()["candidates"][0]
        self.assertIsNone(report["latency"]["median_ms"]);self.assertIsNone(report["declared_cost_usd"]["total"])
        self.assertEqual(report["latency"]["missing_samples"],6)

    def test_paired_latency_uses_common_completed_timed_rows(self):
        pair=self.evaluate()["paired_latency"][0]
        self.assertEqual(pair,{"first":"A","second":"B","paired_completed_scenarios":4,"median_first_minus_second_ms":-10})

    def test_unknown_candidate_text_is_not_echoed(self):
        marker="PRIVATE-REPLY-<img src=x onerror=alert(1)>"
        self.data["candidates"][0]["records"][0]["response"]["unexpected"]=marker
        output=json.dumps(self.evaluate())
        self.assertNotIn(marker,output);self.assertNotIn("unexpected",output)

    def test_stale_benchmark_is_refused(self):
        self.data["benchmark_id"]="a"*64
        with self.assertRaises(StaleBenchmark):self.evaluate()

    def test_unknown_and_duplicate_slots_are_refused(self):
        for slot in ("A","OTHER",[],None):
            value=copy.deepcopy(self.data);value["candidates"][1]["slot"]=slot
            with self.subTest(slot=slot),self.assertRaises(EvaluationError):self.evaluate(value)

    def test_duplicate_and_unknown_scenarios_are_refused(self):
        for name in ("SC-AI-01","UNKNOWN",[],None):
            value=copy.deepcopy(self.data);value["candidates"][0]["records"][1]["scenario_id"]=name
            with self.subTest(name=name),self.assertRaises(EvaluationError):self.evaluate(value)

    def test_candidate_limits_and_shape(self):
        values=[None,[],self.data["candidates"]*3,[{"slot":"A","records":[]}],[{"slot":"A","records":"invalid"}]]
        for value in values:
            data=copy.deepcopy(self.data);data["candidates"]=value
            with self.subTest(value=value),self.assertRaises(EvaluationError):self.evaluate(data)

    def test_unknown_fields_and_wrong_envelope_are_rejected(self):
        for key,value in (("format_version",True),("format_version","1"),("input_origin","real_model"),("private_note","SECRET")):
            data=copy.deepcopy(self.data);data[key]=value
            with self.subTest(key=key,value=value),self.assertRaises(EvaluationError):self.evaluate(data)
        with self.assertRaises(EvaluationError):evaluate_upload(b"null",self.fixture)

    def test_invalid_cost_and_latency_types_or_ranges(self):
        for field,values in (("elapsed_ms",[-1,600001,True,"12",10**400,float("inf"),float("nan")]),("cost_usd",[-1,1001,True,"0",.000000001])):
            for value in values:
                data=copy.deepcopy(self.data);data["candidates"][0]["records"][0][field]=value
                with self.subTest(field=field,value=value),self.assertRaises(EvaluationError):self.evaluate(data)

    def test_small_supported_cost_is_preserved(self):
        for row in self.data["candidates"][0]["records"]:row["cost_usd"]=.00000001
        self.assertEqual(self.evaluate()["candidates"][0]["declared_cost_usd"]["total"],.00000006)

    def test_invalid_status_or_error_body_is_rejected(self):
        for update in ({"status":"timeout"},{"status":[]},{"status":"error","response":{}},{"unexpected":"SECRET"}):
            data=copy.deepcopy(self.data);data["candidates"][0]["records"][0].update(update)
            with self.subTest(update=update),self.assertRaises(EvaluationError):self.evaluate(data)

    def test_duplicate_json_keys_and_invalid_encoding_are_refused(self):
        for raw in (b'{"format_version":1,"format_version":1}',b'\xff',b'{"x":NaN}',b'{"x":1e-9999}',b'{"x":1e-999999999999999999999999}',b'['*2000+b']'*2000):
            with self.subTest(raw=raw[:30]),self.assertRaises(EvaluationError):evaluate_upload(raw,self.fixture)

    def test_bom_is_supported_and_oversized_input_refused(self):
        self.assertEqual(evaluate_upload(b"\xef\xbb\xbf"+json.dumps(self.data).encode(),self.fixture)["candidates"][0]["policy_matches"],6)
        with self.assertRaises(EvaluationError):evaluate_upload(b" "*(MAX_BYTES+1),self.fixture)

    def test_no_network_is_used(self):
        with patch("socket.create_connection",side_effect=AssertionError("No network")) as network:
            self.evaluate()
        network.assert_not_called()


class OfflineApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        public=cls.key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo).decode()
        cls.settings=AccessSettings("bearer",public,"urn:offline-ai-test","offline-ai-api","generated-offline-workspace")

    def setUp(self):
        temp=TemporaryDirectory();self.addCleanup(temp.cleanup);self.path=Path(temp.name)/"active.sqlite"
        self.client=TestClient(create_app(self.path,access_settings=self.settings));self.addCleanup(self.client.close)
        self.data=generated_example(load_fixture())

    def headers(self,role="analyst",workspace="generated-offline-workspace"):
        now=datetime.now(timezone.utc)
        return {"Authorization":"Bearer "+jwt.encode({"sub":"generated-"+role,"roles":[role],"iss":self.settings.issuer,"aud":self.settings.audience,"workspace_id":workspace,"iat":now,"exp":now+timedelta(minutes=5)},self.key,algorithm="RS256")}

    def test_read_auth_and_permissions(self):
        self.assertEqual(self.client.get("/api/offline-ai/benchmark").status_code,401)
        for role,allowed in (("viewer",False),("reviewer",False),("analyst",True),("admin",True)):
            with self.subTest(role=role):
                result=self.client.get("/api/offline-ai/benchmark",headers=self.headers(role))
                self.assertEqual(result.status_code,200);self.assertEqual(result.json()["can_evaluate"],allowed)
                self.assertEqual(self.client.post("/api/offline-ai/evaluate",headers=self.headers(role),json=self.data).status_code,200 if allowed else 403)

    def test_other_workspace_is_rejected(self):
        self.assertEqual(self.client.post("/api/offline-ai/evaluate",headers=self.headers(workspace="other"),json=self.data).status_code,401)

    def test_evaluation_does_not_change_active_database(self):
        before=self.path.read_bytes()
        response=self.client.post("/api/offline-ai/evaluate",headers=self.headers(),json=self.data)
        self.assertEqual(response.status_code,200);self.assertEqual(before,self.path.read_bytes())
        self.assertEqual(response.headers["cache-control"],"no-store")

    def test_body_type_and_actual_stream_limit(self):
        self.assertEqual(self.client.post("/api/offline-ai/evaluate",headers=self.headers(),content="text").status_code,415)
        response=self.client.post("/api/offline-ai/evaluate",headers={**self.headers(),"Content-Type":"application/json"},content=b"x"*(MAX_BYTES+1))
        self.assertEqual(response.status_code,413)

    def test_errors_are_generic_and_do_not_echo_payload(self):
        self.data["PRIVATE-NOTE-MARKER"]="PRIVATE-VALUE"
        response=self.client.post("/api/offline-ai/evaluate",headers=self.headers(),json=self.data)
        self.assertEqual(response.status_code,422)
        self.assertNotIn("PRIVATE",response.text)

    def test_stale_example_is_conflict_and_example_is_generated(self):
        example=self.client.get("/api/offline-ai/example",headers=self.headers()).json()
        self.assertEqual(example["input_origin"],"generated_example")
        self.data["benchmark_id"]="b"*64
        self.assertEqual(self.client.post("/api/offline-ai/evaluate",headers=self.headers(),json=self.data).status_code,409)
