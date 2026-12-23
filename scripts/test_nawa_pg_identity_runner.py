"""Owned-path, source-contract and database observation checks; no private source."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from scripts.verify_nawa_pg_identity import owned_path, validate_candidate, validate_observation

ROOT = Path(__file__).resolve().parents[1]


class PostgresIdentityRunnerTests(unittest.TestCase):
    def candidate(self):
        plan = json.loads((ROOT / "workloads/nawa/postgres-identity-acceptance.json").read_text())
        base = json.loads((ROOT / "workloads/nawa/identity-acceptance.json").read_text())
        deployment = json.loads((ROOT / "workloads/nawa/contract.json").read_text())
        blobs = {row["path"]: row["git_blob_sha"] for row in deployment["source"]["files"]}
        blobs[base["source"]["added_test_path"]] = base["source"]["test_git_blob_sha"]
        blobs[plan["source"]["added_test_path"]] = plan["source"]["test_git_blob_sha"]
        return [plan, base, deployment, plan["source"]["test_revision"], plan["source"]["lifecycle_revision"],
                ["A\t" + plan["source"]["added_test_path"]], blobs, ""]

    def test_only_pinned_test_addition_with_unchanged_application_is_accepted(self):
        self.assertTrue(validate_candidate(*self.candidate()))

    def test_wrong_revision_ancestry_dirty_checkout_or_changed_source_is_rejected(self):
        for kind in ("revision", "ancestor", "dirty", "runtime", "blob", "missing", "extra"):
            values = deepcopy(self.candidate())
            if kind == "revision": values[3] = "f" * 40
            elif kind == "ancestor": values[4] = "f" * 40
            elif kind == "dirty": values[7] = " M portal/changed.py"
            elif kind == "runtime": values[5].append("M\tportal/changed.py")
            elif kind == "blob": values[6][values[0]["source"]["added_test_path"]] = "f" * 40
            elif kind == "missing": values[6].pop(next(iter(values[6])))
            else: values[6]["portal/extra.py"] = "f" * 40
            with self.subTest(kind=kind), self.assertRaises(RuntimeError):
                validate_candidate(*values)

    def test_scope_changes_are_rejected(self):
        for key, value in (("deployment_authorized", True), ("loopback_only", False),
                           ("repeats_per_order", 2), ("postgres_major", 17),
                           ("provider", "live_issuer"), ("scenarios", ["callback_first"])):
            values = deepcopy(self.candidate())
            values[0][key] = value
            with self.subTest(key=key), self.assertRaises(RuntimeError):
                validate_candidate(*values)

    def test_cleanup_target_must_be_a_resolved_child(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            self.assertEqual(owned_path(root, root / "cluster"), (root / "cluster").resolve())
            for target in (root, root.parent, root / ".." / "other"):
                with self.subTest(target=str(target)), self.assertRaises(RuntimeError):
                    owned_path(root, target)

    def observation(self, scenario="callback_first"):
        statuses = (303, 204) if scenario == "callback_first" else (204, 403)
        return dict(scenario=scenario, first_http_status=statuses[0], second_http_status=statuses[1],
                    postgres_lock_wait_observed=True, postgres_wait_event="transactionid",
                    matching_session_rows_after_logout=0, unaffected_sessions_verified=True,
                    fresh_session_verified=True, runtime_role_ddl_and_admin_flags_absent=True,
                    runtime_timeouts_verified=True)

    def test_both_orderings_require_server_lock_wait_and_correct_final_state(self):
        for scenario in ("callback_first", "logout_first"):
            self.assertTrue(validate_observation(self.observation(scenario), scenario))
        for key, value in (("first_http_status", 500), ("second_http_status", 200),
                           ("postgres_lock_wait_observed", False), ("postgres_wait_event", ""),
                           ("matching_session_rows_after_logout", 1), ("unaffected_sessions_verified", False),
                           ("fresh_session_verified", False), ("runtime_role_ddl_and_admin_flags_absent", False),
                           ("runtime_timeouts_verified", False)):
            observation = self.observation()
            observation[key] = value
            with self.subTest(key=key), self.assertRaises(RuntimeError):
                validate_observation(observation, "callback_first")

    def test_published_receipt_binds_source_repeats_scope_and_cleanup(self):
        record = json.loads((ROOT / "evidence/nawa-postgres-identity-20261223.json").read_text())
        plan, base, deployment, *unused = self.candidate()
        self.assertTrue(record["passed"] and all(record["checks"].values()))
        self.assertTrue(record["infrastructure_checkout_clean"])
        self.assertEqual(record["application_revision"], deployment["source"]["revision"])
        self.assertEqual(record["test_revision"], plan["source"]["test_revision"])
        self.assertEqual(record["source_file_blobs"], self.candidate()[6])
        self.assertEqual(len(record["cases"]), 6)
        for scenario in plan["scenarios"]:
            cases = [row for row in record["cases"] if row["scenario"] == scenario]
            self.assertEqual(sorted(row["iteration"] for row in cases), [1, 2, 3])
            for row in cases:
                self.assertTrue(validate_observation(row, scenario))
                self.assertEqual(len(row["junit_sha256"]), 64)
        for key in ("docker_used", "existing_database_url_accepted", "external_identity_provider_verified",
                    "tls_handshake_verified", "deployment_authorized"):
            self.assertIs(record[key], False)
        self.assertTrue(record["environment"]["platform_lock_versions_match"])
        self.assertTrue(record["postgres_version"].startswith("postgres (PostgreSQL) 18."))
        self.assertEqual(record["limits"]["listen_address"], "127.0.0.1")


if __name__ == "__main__":
    unittest.main()
