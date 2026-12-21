"""Readiness truthfulness, bounded header metrics, access and database preservation."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime,timedelta,timezone
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from fastapi.testclient import TestClient
from securecloud.access import AccessSettings
from securecloud.app import create_app
from securecloud.operations import OperationMetrics,database_probe,readiness_report,BUCKETS
from securecloud.persistence import Database


class MetricsTests(unittest.TestCase):
    def setUp(self):
        self.metrics=OperationMetrics();self.metrics.configure_routes({"/api/known"})

    def test_empty_has_no_invented_latency(self):
        report=self.metrics.snapshot()
        self.assertEqual(report["summary"]["requests"],0)
        self.assertIsNone(report["summary"]["mean_header_ms"])
        self.assertEqual(report["summary"]["p95_header_bucket"],"No samples")

    def test_bucket_boundaries_and_overflow(self):
        for value in (*BUCKETS,5001):self.metrics.record("/api/known","GET",200,value)
        result=self.metrics.snapshot()["summary"]
        self.assertEqual([r["count"] for r in result["duration_histogram"]],[1]*9)
        self.assertEqual(result["p95_header_bucket"],"> 5000 ms")
        self.assertEqual(result["max_header_ms"],5001)

    def test_status_and_method_normalization(self):
        for status in (200,301,400,503,199):self.metrics.record("/api/known","PRIVATE-METHOD",status,2)
        row=self.metrics.snapshot()["series"][0]
        self.assertEqual(row["method"],"OTHER")
        self.assertTrue(all(v==1 for v in row["status_classes"].values()))
        self.assertEqual(row["p95_header_bucket"],"<= 5 ms")

    def test_unresolved_paths_and_queries_are_not_stored(self):
        self.metrics.record("/api/PRIVATE-PATH?PRIVATE-QUERY=yes","GET",404,1)
        output=json.dumps(self.metrics.snapshot())
        self.assertNotIn("PRIVATE",output);self.assertIn("unresolved",output)

    def test_series_are_bounded_and_overflow_preserves_counts(self):
        paths={f"/api/fixed-{n}" for n in range(100)};self.metrics.configure_routes(paths)
        for path in paths:
            for method in ("GET","POST"):self.metrics.record(path,method,200,1)
        result=self.metrics.snapshot()
        self.assertEqual(len(result["series"]),65)
        self.assertEqual(result["summary"]["requests"],200)
        overflow=next(r for r in result["series"] if r["route_template"]=="other_routes")
        self.assertEqual(overflow["requests"],136)

    def test_concurrent_requests_do_not_lose_counts(self):
        with ThreadPoolExecutor(max_workers=8) as executor:
            list(executor.map(lambda _:self.metrics.record("/api/known","GET",200,3),range(1000)))
        result=self.metrics.snapshot()["summary"]
        self.assertEqual(result["requests"],1000)
        self.assertEqual(sum(x["count"] for x in result["duration_histogram"]),1000)

    def test_snapshot_mutation_does_not_change_counters(self):
        self.metrics.record("/api/known","GET",200,2)
        before=self.metrics.snapshot();before["series"][0]["requests"]=999
        self.assertEqual(self.metrics.snapshot()["series"][0]["requests"],1)

    def test_invalid_internal_duration_is_dropped_without_content(self):
        for value in (-1,float("nan"),float("inf"),"PRIVATE"):self.metrics.record("/api/known","GET",200,value)
        result=self.metrics.snapshot()
        self.assertEqual(result["invalid_duration_samples_dropped"],4)
        self.assertEqual(result["summary"]["requests"],0)


class DatabaseReadinessTests(unittest.TestCase):
    def setUp(self):
        temp=TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.path=Path(temp.name)/"read only storage.sqlite"
        create_app(self.path,access_settings=AccessSettings())
        self.database=Database(self.path)

    def test_probe_is_read_only_and_has_expected_tables(self):
        before=self.path.read_bytes()
        self.assertEqual(database_probe(self.database),{"kind":"sqlite","query_ok":True,"required_tables_present":True})
        self.assertEqual(before,self.path.read_bytes())

    def test_missing_storage_is_not_created(self):
        path=self.path.parent/"missing.sqlite"
        result=database_probe(Database(path))
        self.assertFalse(result["query_ok"]);self.assertFalse(path.exists())

    def test_corrupt_storage_is_reported_without_path_or_exception(self):
        self.path.write_bytes(b"PRIVATE-CORRUPT-CONTENT")
        result=database_probe(self.database)
        self.assertFalse(result["query_ok"]);self.assertNotIn("PRIVATE",json.dumps(result))

    def test_missing_required_table_keeps_query_distinct_from_schema(self):
        with closing(sqlite3.connect(self.path)) as connection:
            with connection:connection.execute("DROP TABLE demo_case_request")
        result=database_probe(self.database)
        self.assertTrue(result["query_ok"]);self.assertFalse(result["required_tables_present"])

    def test_environment_mismatch_blocks_local_readiness_not_claims(self):
        with patch("securecloud.operations.environment_status",return_value={"available":True,"reference_environment_matches":False}):
            result=readiness_report(self.database)
        self.assertFalse(result["ready_for_local_reference"]);self.assertFalse(result["production_ready"])

    def test_environment_failure_is_sanitized(self):
        with patch("securecloud.operations.environment_status",side_effect=RuntimeError("PRIVATE-CONFIG-PATH")):
            result=readiness_report(self.database)
        self.assertFalse(result["ready_for_local_reference"])
        self.assertNotIn("PRIVATE",json.dumps(result))


class OperationsApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        public=cls.key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo).decode()
        cls.settings=AccessSettings("bearer",public,"urn:operations-test","operations-api","generated-operations")

    def setUp(self):
        temp=TemporaryDirectory();self.addCleanup(temp.cleanup);self.path=Path(temp.name)/"active.sqlite"
        self.app=create_app(self.path,access_settings=self.settings)
        self.client=TestClient(self.app);self.addCleanup(self.client.close)
        env=patch("securecloud.operations.environment_status",return_value={"available":True,"reference_environment_matches":True});env.start();self.addCleanup(env.stop)

    def headers(self,role="admin",workspace="generated-operations"):
        now=datetime.now(timezone.utc)
        return {"Authorization":"Bearer "+jwt.encode({"sub":"PRIVATE-SUBJECT-"+role,"roles":[role],"iss":self.settings.issuer,"aud":self.settings.audience,"workspace_id":workspace,"iat":now,"exp":now+timedelta(minutes=5)},self.key,algorithm="RS256")}

    def metrics(self):
        result=self.client.get("/api/operations/metrics",headers=self.headers())
        self.assertEqual(result.status_code,200);return result.json()

    def test_bearer_and_admin_boundaries(self):
        for path in ("/api/operations/readiness","/api/operations/metrics"):
            self.assertEqual(self.client.get(path).status_code,401)
        for role in ("viewer","analyst","reviewer"):
            report=self.client.get("/api/operations/readiness",headers=self.headers(role))
            self.assertEqual(report.status_code,200);self.assertFalse(report.json()["can_read_metrics"])
            self.assertEqual(self.client.get("/api/operations/metrics",headers=self.headers(role)).status_code,403)
        self.assertTrue(self.client.get("/api/operations/readiness",headers=self.headers()).json()["can_read_metrics"])

    def test_workspace_boundary_applies_before_diagnostics(self):
        for path in ("/api/operations/readiness","/api/operations/metrics"):
            self.assertEqual(self.client.get(path,headers=self.headers(workspace="other")).status_code,401)

    def test_live_and_ready_are_separate(self):
        with patch("securecloud.operations.environment_status",return_value={"reference_environment_matches":False}):
            self.assertEqual(self.client.get("/api/health").status_code,200)
            result=self.client.get("/api/operations/readiness",headers=self.headers())
        self.assertEqual(result.status_code,503);self.assertFalse(result.json()["ready_for_local_reference"])
        self.assertEqual(result.headers["cache-control"],"no-store")

    def test_readiness_and_metrics_do_not_write_database(self):
        before=self.path.read_bytes()
        self.client.get("/api/operations/readiness",headers=self.headers());self.metrics()
        self.assertEqual(before,self.path.read_bytes())

    def test_metrics_exclude_their_own_endpoint(self):
        before=self.metrics()["summary"]["requests"]
        self.metrics()
        self.assertEqual(self.metrics()["summary"]["requests"],before)

    def test_case_ids_queries_subjects_and_bodies_are_omitted(self):
        created=self.client.post("/api/cases",headers=self.headers("analyst"),json={"event_id":"EVT-DEMO-02","note":"PRIVATE-NOTE"})
        case=created.json()["id"]
        self.client.post(f"/api/cases/{case}/drafts",headers=self.headers("analyst"))
        self.client.get("/api/cases?PRIVATE-QUERY=SECRET",headers=self.headers())
        self.client.get("/api/PRIVATE-PATH",headers=self.headers())
        report=self.metrics();encoded=json.dumps(report)
        for value in (case,"PRIVATE","SECRET"):self.assertNotIn(value,encoded)
        self.assertTrue(any("{case_id}" in row["route_template"] for row in report["series"]))

    def test_unauthorized_api_request_is_counted_without_raw_path(self):
        self.client.get("/api/inventory")
        report=self.metrics()
        self.assertEqual(report["summary"]["status_classes"]["4xx"],1)
        self.assertEqual(report["series"][0]["route_template"],"unresolved")

    def test_handler_exception_records_500_without_exception_text(self):
        @self.app.get("/api/generated-failure")
        def fail():raise RuntimeError("PRIVATE-ERROR")
        # The production catch-all static mount precedes routes added by this test.
        self.app.router.routes.insert(0,self.app.router.routes.pop())
        with TestClient(self.app,raise_server_exceptions=False) as client:
            self.assertEqual(client.get("/api/generated-failure",headers=self.headers()).status_code,500)
        report=self.metrics()
        self.assertEqual(report["summary"]["status_classes"]["5xx"],1)
        self.assertNotIn("PRIVATE",json.dumps(report))

    def test_new_app_instance_resets_metrics(self):
        self.client.get("/api/inventory",headers=self.headers())
        self.assertEqual(self.metrics()["summary"]["requests"],1)
        with TestClient(create_app(self.path,access_settings=self.settings)) as fresh:
            result=fresh.get("/api/operations/metrics",headers=self.headers()).json()
        self.assertEqual(result["summary"]["requests"],0)
