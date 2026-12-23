"""Configuration/source/result checks without a database or certificate operations."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from urllib.parse import parse_qs, urlsplit

from scripts.nawa_pg_tls import database_uri, prepare_tls, validate_tls_candidate, validate_tls_result

ROOT = Path(__file__).resolve().parents[1]


class DatabaseTLSRunnerTests(unittest.TestCase):
    def candidate(self):
        plan = json.loads((ROOT / "workloads/nawa/postgres-tls-acceptance.json").read_text())
        parent = json.loads((ROOT / "workloads/nawa/postgres-worker-acceptance.json").read_text())
        contract = json.loads((ROOT / "workloads/nawa/contract.json").read_text())
        expected = {row["path"]: row["git_blob_sha"] for row in contract["source"]["files"]}
        for name in ("identity-acceptance.json", "postgres-identity-acceptance.json",
                     "postgres-recovery-acceptance.json", "postgres-worker-acceptance.json"):
            previous = json.loads((ROOT / "workloads/nawa" / name).read_text())["source"]
            expected[previous["added_test_path"]] = previous["test_git_blob_sha"]
        return [plan, parent, plan["source"]["test_revision"], plan["source"]["parent_revision"],
                ["A\t" + plan["source"]["added_test_path"]],
                {**expected, plan["source"]["added_test_path"]: plan["source"]["test_git_blob_sha"]}, expected, ""]

    def test_pinned_test_only_source_is_accepted(self):
        self.assertTrue(validate_tls_candidate(*self.candidate()))

    def test_dirty_unreviewed_or_wrong_source_is_rejected(self):
        for kind in ("revision", "ancestor", "dirty", "runtime", "blob"):
            args = deepcopy(self.candidate())
            if kind == "revision": args[2] = "f"*40
            elif kind == "ancestor": args[3] = "f"*40
            elif kind == "dirty": args[7] = " M unreviewed"
            elif kind == "runtime": args[4].append("M\tportal/runtime.py")
            else: args[5][args[0]["source"]["added_test_path"]] = "f"*40
            with self.subTest(kind=kind), self.assertRaises(RuntimeError):
                validate_tls_candidate(*args)

    def test_profile_scope_cannot_disable_verification_or_change_shared_trust(self):
        for key, value in (("sslmode", "disable"), ("server_hostssl_only", False),
                           ("system_trust_store_modified", True), ("deployment_authorized", True)):
            args = deepcopy(self.candidate())
            args[0][key] = value
            with self.subTest(key=key), self.assertRaises(RuntimeError):
                validate_tls_candidate(*args)

    def test_runtime_uri_is_loopback_and_encodes_the_explicit_ca_path(self):
        with TemporaryDirectory() as directory:
            ca = Path(directory) / "lab ca.pem"
            ca.write_text("URI fixture only; never used for a handshake")
            profile = {"ca_file": ca, "sslmode": "verify-full"}
            uri = database_uri("nawa_identity_" + "a"*12, "nawa_identity_app", "b"*48, 5444, profile, driver=True)
            parsed = urlsplit(uri)
            self.assertEqual(parsed.hostname, "127.0.0.1")
            query = parse_qs(parsed.query)
            self.assertEqual(query["sslmode"], ["verify-full"])
            self.assertEqual(query["sslrootcert"], [ca.resolve().as_posix()])
            profile["sslmode"] = "prefer"
            with self.assertRaises(RuntimeError):
                database_uri("nawa_identity_" + "a"*12, "nawa_identity_app", "b"*48, 5444, profile)

    def test_control_database_is_available_only_to_the_owned_admin(self):
        with TemporaryDirectory() as directory:
            ca = Path(directory) / "ca.pem"
            ca.write_text("URI fixture only")
            profile = {"ca_file": ca, "sslmode": "verify-full"}
            self.assertIn("/postgres?", database_uri("postgres", "nawa_identity_admin", "b"*48, 5444, profile))
            with self.assertRaises(RuntimeError):
                database_uri("postgres", "nawa_identity_app", "b"*48, 5444, profile)

    def test_result_requires_actual_database_scope_and_application_behavior(self):
        record = {"database_tls_handshake_verified": True, "database_sslmode": "verify-full",
                  "negotiated_protocol": "TLSv1.3", "negotiated_cipher": "observed-native-cipher",
                  **{key: True for key in ("server_tls_settings_verified", "authenticated_application_request_verified",
                    "session_write_and_logout_verified", "fresh_session_verified", "runtime_role_checked", "schema_checked")},
                  "inbound_tls_handshake_verified": False, "external_identity_provider_verified": False}
        self.assertTrue(validate_tls_result(record))
        for key, value in (("database_tls_handshake_verified", False), ("database_sslmode", "disable"),
                           ("session_write_and_logout_verified", False), ("runtime_role_checked", False),
                           ("inbound_tls_handshake_verified", True), ("external_identity_provider_verified", True)):
            candidate = {**record, key: value}
            with self.subTest(key=key), self.assertRaises(RuntimeError):
                validate_tls_result(candidate)

    def test_certificate_setup_requires_the_owned_cluster_path(self):
        with TemporaryDirectory() as directory:
            root = Path(directory) / "private"
            root.mkdir()
            with self.assertRaises(RuntimeError):
                prepare_tls(root, Path(directory) / "outside")
            with self.assertRaises(RuntimeError):
                prepare_tls(root, root / "other-cluster")

    def test_published_receipts_keep_database_tls_separate_from_other_scopes(self):
        record = json.loads((ROOT / "evidence/nawa-native-database-tls-20261223.json").read_text())
        identity = json.loads((ROOT / "evidence/nawa-database-tls-identity-regression-20261223.json").read_text())
        restore = json.loads((ROOT / "evidence/nawa-database-tls-restore-regression-20261223.json").read_text())
        candidate = self.candidate()
        self.assertEqual(record["source_file_blobs"], candidate[5])
        self.assertEqual(record["test_revision"], candidate[0]["source"]["test_revision"])
        self.assertTrue(record["passed"] and all(record["checks"].values()))
        self.assertTrue(record["infrastructure_checkout_clean"])
        self.assertTrue(record["tls_handshake_verified"])
        self.assertTrue(validate_tls_result(record["database_tls"]))
        self.assertFalse(record["inbound_tls_handshake_verified"])
        self.assertFalse(record["external_identity_provider_verified"])
        self.assertFalse(record["deployment_authorized"])
        self.assertFalse(record["database_tls_profile"]["system_trust_store_modified"])
        self.assertTrue(record["checks"]["ephemeral_tls_material_removed"])
        self.assertTrue(record["environment"]["platform_lock_versions_match"])
        self.assertEqual(len(record["database_tls_profile"]["ca_sha256"]), 64)
        self.assertNotIn("PRIVATE KEY", json.dumps(record))
        for previous in (identity, restore):
            self.assertEqual(previous["infrastructure_revision"], record["infrastructure_revision"])
            self.assertTrue(previous["passed"] and all(previous["checks"].values()))
            self.assertFalse(previous["tls_handshake_verified"])
            self.assertFalse(previous["deployment_authorized"])
        self.assertEqual(len(identity["cases"]), 6)
        self.assertEqual(len(restore["recovery"]["phases"]), 3)


if __name__ == "__main__":
    unittest.main()
