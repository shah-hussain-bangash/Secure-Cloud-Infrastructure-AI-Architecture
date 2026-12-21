"""Offline snapshot completeness, freshness, privacy and API boundaries."""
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
from securecloud.app import create_app,ROOT
from securecloud.cloud import load_cloud_fixture
from securecloud.cloud_connectors import load_connector_fixture,FIELDS,MAX_AGE,timestamp
from securecloud.cloud_snapshots import catalog,generated_example,compare_upload,SnapshotError,StaleCatalog,MAX_BYTES


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.plan=load_cloud_fixture(ROOT/"fixtures/cloud-demo.json")
        self.fixture=load_connector_fixture(ROOT/"fixtures/cloud-connector-demo.json")
        self.data=generated_example(self.plan,self.fixture)

    def compare(self,data=None):
        return compare_upload(json.dumps(self.data if data is None else data).encode(),self.plan,self.fixture)

    def test_example_separates_missing_partial_and_stale(self):
        summary=self.compare()["summary"]
        self.assertEqual(summary,{"unchanged":1,"changed":1,"missing_from_complete":1,"not_observed_in_partial":1,"not_assessed":2,
                                  "expected_resources":6,"fresh_example_batches":2,"unexpected_records_in_compared_batches":1})

    def test_changed_fields_omit_imported_values(self):
        self.data["batches"][0]["records"][0]["demo_owner"]="PRIVATE-OWNER-<script>"
        self.data["batches"][0]["records"][1]["demo_group"]="PRIVATE-RESOURCE-ID"
        result=self.compare();encoded=json.dumps(result)
        self.assertNotIn("PRIVATE",encoded)
        row=next(r for r in result["resources"] if r["assessment"]=="changed")
        self.assertEqual(row["changed_fields"],["owner"])

    def test_partial_empty_does_not_establish_missing(self):
        self.data["batches"]=[{**self.data["batches"][0],"completeness":"partial","records":[]}]
        result=self.compare()
        self.assertEqual(result["summary"]["missing_from_complete"],0)
        self.assertEqual(result["summary"]["not_observed_in_partial"],2)
        self.assertFalse(result["resource_deletion_established"])

    def test_complete_empty_is_absence_in_upload_not_deletion(self):
        self.data["batches"]=[{**self.data["batches"][0],"records":[]}]
        result=self.compare()
        self.assertEqual(result["summary"]["missing_from_complete"],2)
        self.assertFalse(result["resource_deletion_established"])

    def test_absent_provider_not_assessed(self):
        self.data["batches"]=self.data["batches"][:1]
        result=self.compare()
        self.assertEqual(result["summary"]["not_assessed"],4)
        self.assertTrue(all(p["status"]=="not_supplied_example" for p in result["providers"][1:]))

    def test_future_and_stale_batches_are_not_missing(self):
        reference=timestamp(self.fixture["reference_at"])
        for observed in (reference+timedelta(seconds=1),reference-MAX_AGE-timedelta(microseconds=1)):
            data=copy.deepcopy(self.data);data["batches"]=[{**data["batches"][0],"observed_at":observed.isoformat(),"records":[]}]
            with self.subTest(observed=observed):
                result=self.compare(data)
                self.assertEqual(result["summary"]["missing_from_complete"],0)
                self.assertEqual(result["summary"]["not_assessed"],6)
                self.assertIsNone(result["providers"][0]["unexpected_records_in_compared_batch"])

    def test_freshness_boundary_is_inclusive(self):
        self.data["batches"][0]["observed_at"]=(timestamp(self.fixture["reference_at"])-MAX_AGE).isoformat()
        self.assertTrue(self.compare()["providers"][0]["status"].startswith("compared_"))

    def test_unknown_id_is_count_only(self):
        self.assertEqual(self.compare()["providers"][0]["unexpected_records_in_compared_batch"],1)
        self.assertNotIn("GENERATED-UNEXPECTED",json.dumps(self.compare()))

    def test_input_and_planning_are_unchanged(self):
        before=copy.deepcopy((self.data,self.plan,self.fixture));self.compare()
        self.assertEqual((self.data,self.plan,self.fixture),before)

    def test_catalog_binds_clock_and_expected_metadata(self):
        before=catalog(self.plan,self.fixture)["catalog_id"]
        changed=copy.deepcopy(self.plan);changed["resources"][0]["owner"]="Different generated owner"
        self.assertNotEqual(before,catalog(changed,self.fixture)["catalog_id"])
        changed_clock={**self.fixture,"reference_at":"2026-12-19T09:00:00Z"}
        self.assertNotEqual(before,catalog(self.plan,changed_clock)["catalog_id"])

    def test_stale_catalog_is_conflict(self):
        self.data["catalog_id"]="0"*64
        with self.assertRaises(StaleCatalog):self.compare()

    def test_duplicate_provider_and_resource_rejected(self):
        for change in ("provider","known","unknown"):
            data=copy.deepcopy(self.data)
            if change=="provider":data["batches"][1]=copy.deepcopy(data["batches"][0])
            else:data["batches"][0]["records"].append(copy.deepcopy(data["batches"][0]["records"][0 if change=="known" else 1]))
            with self.subTest(change=change),self.assertRaises(SnapshotError):self.compare(data)

    def test_scope_classification_provider_completeness_and_time_are_strict(self):
        for field,value in (("scope","PRIVATE"),("classification","external"),("provider","Other"),("completeness","inferred"),("observed_at","2026-12-18T09:00:00"),("observed_at",None)):
            data=copy.deepcopy(self.data);data["batches"][0][field]=value
            with self.subTest(field=field,value=value),self.assertRaises(SnapshotError):self.compare(data)

    def test_unknown_or_invalid_record_fields_are_rejected(self):
        for field,value in (("extra","PRIVATE"),("demo_group",1),("demo_owner"," "),("demo_service","x"*129)):
            data=copy.deepcopy(self.data);data["batches"][0]["records"][0][field]=value
            with self.subTest(field=field),self.assertRaises(SnapshotError):self.compare(data)

    def test_case_and_spaces_are_not_silently_normalized(self):
        self.data["batches"][0]["records"][0]["demo_group"]=" az-demo-app "
        result=self.compare()
        self.assertEqual(result["providers"][0]["unexpected_records_in_compared_batch"],2)
        self.assertEqual(result["providers"][0]["counts"]["missing_from_complete"],2)

    def test_root_shape_and_numeric_coercion_are_rejected(self):
        for field,value in (("format_version",True),("format_version",1.0),("input_origin","verified_live"),("private_note","SECRET")):
            data=copy.deepcopy(self.data);data[field]=value
            with self.subTest(field=field),self.assertRaises(SnapshotError):self.compare(data)

    def test_limits_and_json_failures(self):
        for raw in (b"x"*(MAX_BYTES+1),b'{"format_version":1,"format_version":1}',b'{"x":NaN}',b'\xff',b'['*2000+b']'*2000,b'null'):
            with self.subTest(raw=raw[:20]),self.assertRaises(SnapshotError):compare_upload(raw,self.plan,self.fixture)
        self.data["batches"][0]["records"]*=11
        with self.assertRaises(SnapshotError):self.compare()

    def test_bom_and_no_network_no_authority(self):
        with patch("socket.create_connection",side_effect=AssertionError("No network")) as network:
            result=compare_upload(b"\xef\xbb\xbf"+json.dumps(self.data).encode(),self.plan,self.fixture)
        network.assert_not_called()
        for key in ("source_authorization_verified","uploaded_records_retained","resource_deletion_established","enterprise_release_approved","production_ready"):
            self.assertFalse(result[key])
        self.assertEqual(result["live_connections"],0);self.assertEqual(result["operational_actions"],0)


class SnapshotApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        public=cls.key.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo).decode()
        cls.settings=AccessSettings("bearer",public,"urn:snapshot-test","snapshot-api","generated-cloud-workspace")

    def setUp(self):
        temp=TemporaryDirectory();self.addCleanup(temp.cleanup);self.path=Path(temp.name)/"active.sqlite"
        self.client=TestClient(create_app(self.path,access_settings=self.settings));self.addCleanup(self.client.close)
        self.data=self.client.get("/api/cloud-snapshots/example",headers=self.headers()).json()

    def headers(self,role="analyst",workspace="generated-cloud-workspace"):
        now=datetime.now(timezone.utc)
        return {"Authorization":"Bearer "+jwt.encode({"sub":"PRIVATE-SUBJECT-"+role,"roles":[role],"workspace_id":workspace,
            "iss":self.settings.issuer,"aud":self.settings.audience,"iat":now,"exp":now+timedelta(minutes=5)},self.key,algorithm="RS256")}

    def test_auth_and_role_boundaries(self):
        self.assertEqual(self.client.get("/api/cloud-snapshots/catalog").status_code,401)
        for role,allowed in (("viewer",False),("reviewer",False),("analyst",True),("admin",True)):
            with self.subTest(role=role):
                result=self.client.get("/api/cloud-snapshots/catalog",headers=self.headers(role))
                self.assertEqual(result.status_code,200);self.assertEqual(result.json()["can_compare"],allowed)
                self.assertEqual(self.client.post("/api/cloud-snapshots/compare",headers=self.headers(role),json=self.data).status_code,200 if allowed else 403)

    def test_workspace_and_stream_content_boundaries(self):
        self.assertEqual(self.client.post("/api/cloud-snapshots/compare",headers=self.headers(workspace="other"),json=self.data).status_code,401)
        self.assertEqual(self.client.post("/api/cloud-snapshots/compare",headers=self.headers(),content="text").status_code,415)
        self.assertEqual(self.client.post("/api/cloud-snapshots/compare",headers={**self.headers(),"Content-Type":"application/json"},content=b"x"*(MAX_BYTES+1)).status_code,413)

    def test_invalid_input_is_not_reflected_and_stale_is_409(self):
        data={**self.data,"PRIVATE-FIELD":"SECRET"}
        result=self.client.post("/api/cloud-snapshots/compare",headers=self.headers(),json=data)
        self.assertEqual(result.status_code,422);self.assertNotIn("PRIVATE",result.text);self.assertNotIn("SECRET",result.text)
        self.data["catalog_id"]="a"*64
        self.assertEqual(self.client.post("/api/cloud-snapshots/compare",headers=self.headers(),json=self.data).status_code,409)

    def test_database_is_unchanged_and_response_not_cached(self):
        before=self.path.read_bytes()
        result=self.client.post("/api/cloud-snapshots/compare",headers=self.headers(),json=self.data)
        self.assertEqual(result.status_code,200);self.assertEqual(result.headers["cache-control"],"no-store")
        self.assertEqual(before,self.path.read_bytes())
