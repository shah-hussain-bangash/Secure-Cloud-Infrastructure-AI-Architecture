"""Public recovery source/integrity/result checks without private source or a server."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.nawa_pg_recovery import file_inventory, validate_recovery_candidate, validate_recovery_result

ROOT = Path(__file__).resolve().parents[1]


class PostgresRecoveryTests(unittest.TestCase):
    def candidate(self):
        plan = json.loads((ROOT / "workloads/nawa/postgres-recovery-acceptance.json").read_text())
        parent = json.loads((ROOT / "workloads/nawa/postgres-identity-acceptance.json").read_text())
        lifecycle = json.loads((ROOT / "workloads/nawa/identity-acceptance.json").read_text())
        deployment = json.loads((ROOT / "workloads/nawa/contract.json").read_text())
        expected = {row["path"]: row["git_blob_sha"] for row in deployment["source"]["files"]}
        for previous in (parent, lifecycle):
            expected[previous["source"]["added_test_path"]] = previous["source"]["test_git_blob_sha"]
        return [plan, parent, plan["source"]["test_revision"], plan["source"]["parent_revision"],
                ["A\t" + plan["source"]["added_test_path"]],
                {**expected, plan["source"]["added_test_path"]: plan["source"]["test_git_blob_sha"]}, expected, ""]

    def test_exact_test_addition_is_accepted(self):
        self.assertTrue(validate_recovery_candidate(*self.candidate()))

    def test_source_changes_and_dirty_checkout_are_rejected(self):
        for kind in ("revision", "ancestor", "dirty", "runtime", "blob", "extra"):
            values = deepcopy(self.candidate())
            if kind == "revision": values[2] = "e" * 40
            elif kind == "ancestor": values[3] = "e" * 40
            elif kind == "dirty": values[7] = " M unreviewed"
            elif kind == "runtime": values[4].append("M\tportal/runtime.py")
            elif kind == "blob": values[5][values[0]["source"]["added_test_path"]] = "e" * 40
            else: values[5]["portal/extra.py"] = "e" * 40
            with self.subTest(kind=kind), self.assertRaises(RuntimeError):
                validate_recovery_candidate(*values)

    def test_scope_changes_are_rejected(self):
        for key, value in (("deployment_authorized", True), ("loopback_only", False),
                           ("postgres_major", 17), ("authentication", "production_oidc"),
                           ("phases", ["prepare", "verify"])):
            values = deepcopy(self.candidate())
            values[0][key] = value
            with self.subTest(key=key), self.assertRaises(RuntimeError):
                validate_recovery_candidate(*values)

    def test_original_inventory_detects_changed_bytes_and_refuses_unexpected_entries(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaises(RuntimeError):
                file_inventory(root)
            original = root / "source.txt"
            original.write_bytes(b"Synthetic original")
            before = file_inventory(root)
            self.assertEqual(before["source.txt"]["sha256"], hashlib.sha256(b"Synthetic original").hexdigest())
            original.write_bytes(b"Synthetic changed!")
            self.assertNotEqual(file_inventory(root), before)
            (root / "unexpected-directory").mkdir()
            with self.assertRaises(RuntimeError):
                file_inventory(root)

    def result(self):
        return {"checks": {key: True for key in (
            "source_database_and_originals_removed", "empty_replacement_database_verified",
            "all_table_sequence_and_original_state_equal_before_reconciliation",
            "actual_application_quarantine_and_reopen_passed", "private_recovery_material_removed")},
            "phases": [
                {"phase": "prepare", "application_checks_passed": True,
                 "approved_report_and_originals_verified": True, "active_sessions_at_capture": 4},
                {"phase": "advance", "application_checks_passed": True,
                 "post_snapshot_logout_verified": True, "authoritative_registers_exported": True},
                {"phase": "verify", "application_checks_passed": True,
                 **{key: True for key in ("quarantine_enforced", "stale_sessions_detected_and_cleared",
                    "all_old_cookies_rejected", "restored_readiness_passed", "approved_report_and_originals_verified",
                    "new_write_survives_restart")}, "restored_active_original_versions": 2}],
            "snapshot": {"original_files": 2}, "logical_recovery_seconds": 1.0}

    def test_result_requires_quarantine_consistency_reauthentication_and_cleanup(self):
        self.assertTrue(validate_recovery_result(self.result()))
        for phase_index, key in ((0, "approved_report_and_originals_verified"), (1, "post_snapshot_logout_verified"),
                                 (2, "quarantine_enforced"), (2, "stale_sessions_detected_and_cleared"),
                                 (2, "all_old_cookies_rejected"), (2, "restored_readiness_passed"),
                                 (2, "new_write_survives_restart")):
            result = self.result()
            result["phases"][phase_index][key] = False
            with self.subTest(key=key), self.assertRaises(RuntimeError):
                validate_recovery_result(result)
        for key in self.result()["checks"]:
            result = self.result()
            result["checks"][key] = False
            with self.subTest(key=key), self.assertRaises(RuntimeError):
                validate_recovery_result(result)

    def test_result_requires_complete_ordered_phases(self):
        for phases in ([self.result()["phases"][0]], list(reversed(self.result()["phases"]))):
            result = self.result()
            result["phases"] = phases
            with self.assertRaises(RuntimeError):
                validate_recovery_result(result)

    def test_published_receipts_bind_the_same_verifier_and_preserve_scope(self):
        from scripts.verify_nawa_pg_identity import validate_observation
        recovery = json.loads((ROOT / "evidence/nawa-postgres-recovery-20261223.json").read_text())
        identity = json.loads((ROOT / "evidence/nawa-postgres-ordering-regression-20261223.json").read_text())
        candidate = self.candidate()
        plan, parent = candidate[:2]
        deployment = json.loads((ROOT / "workloads/nawa/contract.json").read_text())
        self.assertEqual(recovery["classification"], "actual_private_owned_postgres_logical_recovery")
        self.assertEqual(recovery["authentication"], "synthetic_demo")
        self.assertEqual(recovery["test_revision"], plan["source"]["test_revision"])
        self.assertEqual(recovery["source_file_blobs"], candidate[5])
        self.assertTrue(validate_recovery_result(recovery["recovery"]))
        self.assertEqual(recovery["recovery"]["snapshot"]["sequence_count"], 0)
        self.assertEqual(identity["source_file_blobs"], candidate[6])
        self.assertEqual(identity["test_revision"], parent["source"]["test_revision"])
        self.assertEqual(len(identity["cases"]), 6)
        for scenario in parent["scenarios"]:
            cases = [row for row in identity["cases"] if row["scenario"] == scenario]
            self.assertEqual(sorted(row["iteration"] for row in cases), [1, 2, 3])
            for row in cases:
                self.assertTrue(validate_observation(row, scenario))
        self.assertEqual(recovery["infrastructure_revision"], identity["infrastructure_revision"])
        for record in (recovery, identity):
            self.assertTrue(record["passed"] and all(record["checks"].values()))
            self.assertTrue(record["infrastructure_checkout_clean"])
            self.assertEqual(record["application_revision"], deployment["source"]["revision"])
            self.assertTrue(record["environment"]["platform_lock_versions_match"])
            for key in ("docker_used", "existing_database_url_accepted", "external_identity_provider_verified",
                        "tls_handshake_verified", "deployment_authorized"):
                self.assertIs(record[key], False)


if __name__ == "__main__":
    unittest.main()
