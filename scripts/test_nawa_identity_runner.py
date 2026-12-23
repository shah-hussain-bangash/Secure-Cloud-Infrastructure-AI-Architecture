"""Selection, isolation and evidence checks; no private application code or Docker."""
from copy import deepcopy
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from scripts.verify_nawa_identity import validate_selection, child_environment, summarize_junit


class IdentityRunnerTests(unittest.TestCase):
    def fixture(self):
        plan = {"format_version": 1, "classification": "private_oidc_fixture_acceptance_contract",
                "source": {"repository": "owner/private", "application_revision": "a" * 40,
                           "test_revision": "b" * 40, "added_test_path": "portal/tests/integration/test_identity.py",
                           "test_git_blob_sha": "c" * 40},
                "selectors": ["tests/integration/test_identity.py"], "expected_tests": 1,
                "database": "disposable_sqlite", "provider": "in_process_httpx_fixture", "deployment_authorized": False,
                "python_minor": "3.12", "network_identity_verified": False, "tls_handshake_verified": False}
        deployment = {"source": {"repository": "owner/private", "revision": "a" * 40,
                                "files": [{"path": "portal/application.py", "git_blob_sha": "d" * 40}]}}
        blobs = {"portal/application.py": "d" * 40, plan["source"]["added_test_path"]: "c" * 40}
        return plan, deployment, "b" * 40, "a" * 40, ["A\t" + plan["source"]["added_test_path"]], blobs, ""

    def test_exact_test_only_candidate_with_unchanged_application_is_accepted(self):
        self.assertTrue(validate_selection(*self.fixture()))

    def test_wrong_revision_parent_dirty_or_runtime_changes_are_rejected(self):
        for kind in ("revision", "parent", "dirty", "runtime", "blob"):
            values = list(deepcopy(self.fixture()))
            if kind == "revision": values[2] = "e" * 40
            elif kind == "parent": values[3] = "e" * 40
            elif kind == "dirty": values[6] = " M private-file"
            elif kind == "runtime": values[4].append("M\tportal/application.py")
            else: values[5]["portal/application.py"] = "e" * 40
            with self.subTest(kind=kind), self.assertRaises(RuntimeError):
                validate_selection(*values)

    def test_added_path_selector_and_scope_must_be_reviewed(self):
        for kind in ("path", "selector", "scope", "count", "revision_pin"):
            values = list(deepcopy(self.fixture()))
            if kind == "path": values[0]["source"]["added_test_path"] = "portal/../outside.py"
            elif kind == "selector": values[0]["selectors"] = ["--collect-only"]
            elif kind == "scope": values[0]["deployment_authorized"] = True
            elif kind == "count": values[0]["expected_tests"] = 0
            else: values[1]["source"]["revision"] = "e" * 40
            with self.subTest(kind=kind), self.assertRaises(RuntimeError):
                validate_selection(*values)

    def test_child_environment_does_not_inherit_provider_or_deployment_credentials(self):
        original = {"PATH": "fixture-path", "AWS_SECRET_ACCESS_KEY": "synthetic", "AZURE_CLIENT_SECRET": "synthetic",
                    "MODEL_API_KEY": "synthetic", "DATABASE_URL": "not-a-test-database", "PYTHONPATH": "external"}
        with TemporaryDirectory() as directory:
            env = child_environment(directory, original)
            for name in ("AWS_SECRET_ACCESS_KEY", "AZURE_CLIENT_SECRET", "MODEL_API_KEY", "PYTHONPATH"):
                self.assertNotIn(name, env)
            self.assertTrue(env["DATABASE_URL"].startswith("sqlite:///"))
            self.assertEqual(env["USERPROFILE"], str(Path(directory) / "home"))
            self.assertEqual(env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"], "1")
            self.assertEqual(original["DATABASE_URL"], "not-a-test-database")

    def test_junit_requires_exact_count_no_failures_errors_or_skips(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "result.xml"
            path.write_text('<testsuites><testsuite><testcase name="allowed" time="0.1"/></testsuite></testsuites>')
            self.assertEqual(summarize_junit(path, 1), [{"name": "allowed", "seconds": .1}])
            with self.assertRaises(RuntimeError):
                summarize_junit(path, 2)
            for kind in ("failure", "error", "skipped"):
                path.write_text('<testsuites><testsuite><testcase name="denied"><' + kind + '/></testcase></testsuite></testsuites>')
                with self.assertRaises(RuntimeError):
                    summarize_junit(path, 1)


    def test_published_receipt_matches_test_contract_without_promoting_scope(self):
        import json
        root = Path(__file__).resolve().parents[1]
        plan = json.loads((root / "workloads/nawa/identity-acceptance.json").read_text())
        deployment = json.loads((root / "workloads/nawa/contract.json").read_text())
        record = json.loads((root / "evidence/nawa-native-identity-20261223.json").read_text())
        self.assertTrue(record["passed"] and all(record["checks"].values()))
        self.assertEqual(record["application_revision"], deployment["source"]["revision"])
        self.assertEqual(record["test_revision"], plan["source"]["test_revision"])
        self.assertEqual(len(record["tests"]), plan["expected_tests"])
        expected = {item["path"]: item["git_blob_sha"] for item in deployment["source"]["files"]}
        expected[plan["source"]["added_test_path"]] = plan["source"]["test_git_blob_sha"]
        self.assertEqual(record["source_file_blobs"], expected)
        for field in ("docker_used", "private_source_copied_to_infrastructure", "external_identity_provider_verified",
                      "tls_handshake_verified", "postgresql_concurrency_verified", "deployment_authorized"):
            self.assertFalse(record[field])
        self.assertTrue(record["environment"]["platform_lock_versions_match"])
        self.assertEqual(record["environment"]["pyjwt"], "2.15.1")


if __name__ == "__main__":
    unittest.main()
