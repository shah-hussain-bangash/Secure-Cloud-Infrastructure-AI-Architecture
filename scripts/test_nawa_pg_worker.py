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


if __name__ == "__main__":
    unittest.main()
