"""Worker source/scope/observation acceptance without private code or a database."""
from copy import deepcopy
import json
from pathlib import Path
import unittest
from scripts.nawa_pg_worker import validate_worker_candidate, validate_worker_result

ROOT = Path(__file__).resolve().parents[1]


class WorkerAcceptanceTests(unittest.TestCase):
    def candidate(self):
        plan = json.loads((ROOT / "workloads/nawa/postgres-worker-acceptance.json").read_text())
        parent = json.loads((ROOT / "workloads/nawa/postgres-recovery-acceptance.json").read_text())
        deployment = json.loads((ROOT / "workloads/nawa/contract.json").read_text())
        expected = {row["path"]: row["git_blob_sha"] for row in deployment["source"]["files"]}
        for name in ("identity-acceptance.json", "postgres-identity-acceptance.json", "postgres-recovery-acceptance.json"):
            previous = json.loads((ROOT / "workloads/nawa" / name).read_text())
            expected[previous["source"]["added_test_path"]] = previous["source"]["test_git_blob_sha"]
        return [plan, parent, plan["source"]["test_revision"], plan["source"]["parent_revision"],
                ["A\t" + plan["source"]["added_test_path"]],
                {**expected, plan["source"]["added_test_path"]: plan["source"]["test_git_blob_sha"]}, expected, ""]

    def test_exact_test_only_source_is_accepted(self):
        self.assertTrue(validate_worker_candidate(*self.candidate()))

    def test_revision_ancestry_dirty_or_runtime_changes_are_rejected(self):
        for kind in ("revision", "ancestor", "dirty", "runtime", "blob"):
            values = deepcopy(self.candidate())
            if kind == "revision": values[2] = "e" * 40
            elif kind == "ancestor": values[3] = "e" * 40
            elif kind == "dirty": values[7] = " M unrelated"
            elif kind == "runtime": values[4].append("M\tportal/runtime.py")
            else: values[5][values[0]["source"]["added_test_path"]] = "e" * 40
            with self.subTest(kind=kind), self.assertRaises(RuntimeError):
                validate_worker_candidate(*values)

    def test_accelerated_clock_or_broader_scope_is_rejected(self):
        for key, value in (("natural_lease_expiry", False), ("database_timestamp_edits", True),
                           ("lease_seconds", 1), ("loopback_only", False), ("deployment_authorized", True),
                           ("authentication", "production_oidc"), ("postgres_major", 17)):
            values = deepcopy(self.candidate())
            values[0][key] = value
            with self.subTest(key=key), self.assertRaises(RuntimeError):
                validate_worker_candidate(*values)

    def observation(self):
        return {**{key: True for key in ("natural_lease_expiry",
            "original_process_force_stopped_after_committed_claim", "replacement_module_unmodified",
            "real_parser_and_original_bytes_verified", "active_lease_preserved", "replacement_heartbeat_progressed",
            "replacement_health_after_recovery", "queue_drained", "owned_worker_processes_exited")},
            "database_timestamps_edited": False, "attempts_before": 1, "attempts_after": 2,
            "successful_processing_audit_events": 1, "processing_stop_audit_events": 0,
            "live_lease_observation_polls": 590, "lease_remaining_at_crash_seconds": 299.4,
            "crash_to_ready_seconds": 301.2, "eligible_to_ready_seconds": .8}

    def test_complete_natural_recovery_observation_is_accepted(self):
        self.assertTrue(validate_worker_result(self.observation()))

    def test_missing_recovery_and_wrong_attempt_or_audit_state_are_rejected(self):
        for key, value in (("active_lease_preserved", False), ("owned_worker_processes_exited", False),
                           ("real_parser_and_original_bytes_verified", False), ("queue_drained", False),
                           ("replacement_heartbeat_progressed", False), ("attempts_after", 3),
                           ("successful_processing_audit_events", 2), ("processing_stop_audit_events", 1)):
            record = self.observation()
            record[key] = value
            with self.subTest(key=key), self.assertRaises(RuntimeError):
                validate_worker_result(record)

    def test_shortened_wait_timestamp_edits_or_premature_ready_is_rejected(self):
        for key, value in (("database_timestamps_edited", True), ("natural_lease_expiry", False),
                           ("lease_remaining_at_crash_seconds", 1), ("crash_to_ready_seconds", 2),
                           ("eligible_to_ready_seconds", -.1), ("live_lease_observation_polls", 0)):
            record = self.observation()
            record[key] = value
            with self.subTest(key=key), self.assertRaises(RuntimeError):
                validate_worker_result(record)

    def test_published_receipts_bind_current_source_without_promoting_scope(self):
        from scripts.nawa_pg_recovery import validate_recovery_result
        from scripts.verify_nawa_pg_identity import validate_observation
        worker = json.loads((ROOT / "evidence/nawa-worker-interruption-20261223.json").read_text())
        identity = json.loads((ROOT / "evidence/nawa-worker-identity-regression-20261223.json").read_text())
        restore = json.loads((ROOT / "evidence/nawa-worker-restore-regression-20261223.json").read_text())
        candidate = self.candidate()
        plan, parent = candidate[:2]
        deployment = json.loads((ROOT / "workloads/nawa/contract.json").read_text())
        self.assertEqual(worker["classification"], "actual_private_owned_postgres_worker_interruption")
        self.assertEqual(worker["source_file_blobs"], candidate[5])
        self.assertEqual(worker["test_revision"], plan["source"]["test_revision"])
        self.assertTrue(validate_worker_result(worker["worker"]))
        preflight = json.loads((ROOT / "evidence/nawa-runner-recheck-20261223.json").read_text())
        self.assertEqual(preflight["infrastructure_revision"], worker["infrastructure_revision"])
        self.assertFalse(preflight["passed"])
        self.assertFalse(preflight["deployment_authorized"])
        self.assertEqual(preflight["blockers"], ["docker_version_timeout"])
        self.assertEqual(preflight["command_timeout_seconds"], 10)
        self.assertTrue(preflight["checks"]["scratch_write_and_remove"])
        self.assertEqual(restore["source_file_blobs"], candidate[6])
        self.assertEqual(restore["test_revision"], parent["source"]["test_revision"])
        self.assertTrue(validate_recovery_result(restore["recovery"]))
        identity_blobs = {path: blob for path, blob in candidate[6].items()
                          if path != parent["source"]["added_test_path"]}
        self.assertEqual(identity["source_file_blobs"], identity_blobs)
        self.assertEqual(len(identity["cases"]), 6)
        for scenario in ("callback_first", "logout_first"):
            cases = [row for row in identity["cases"] if row["scenario"] == scenario]
            self.assertEqual(sorted(row["iteration"] for row in cases), [1, 2, 3])
            for row in cases:
                self.assertTrue(validate_observation(row, scenario))
        for record in (worker, identity, restore):
            self.assertEqual(record["infrastructure_revision"], worker["infrastructure_revision"])
            self.assertEqual(record["application_revision"], deployment["source"]["revision"])
            self.assertTrue(record["passed"] and all(record["checks"].values()))
            self.assertTrue(record["infrastructure_checkout_clean"])
            self.assertTrue(record["environment"]["platform_lock_versions_match"])
            for key in ("docker_used", "existing_database_url_accepted", "external_identity_provider_verified",
                        "tls_handshake_verified", "deployment_authorized"):
                self.assertIs(record[key], False)


if __name__ == "__main__":
    unittest.main()
