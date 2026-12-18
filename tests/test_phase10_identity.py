"""Synthetic policy contract verification, not authorization penetration tests."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fastapi.testclient import TestClient
from securecloud.app import create_app
from securecloud.identity import ACTIONS, ROLE_PERMISSIONS, TENANT, identity_report, rehearse


class IdentityRehearsalTests(unittest.TestCase):
    def test_roles_have_disjoint_review_and_creation_permissions(self):
        self.assertEqual(set(ROLE_PERMISSIONS),
                         {"administrator", "analyst", "reviewer", "auditor"})
        self.assertNotIn("review_case", ROLE_PERMISSIONS["analyst"])
        self.assertNotIn("create_case", ROLE_PERMISSIONS["reviewer"])
        self.assertEqual(ROLE_PERMISSIONS["auditor"], {"read_audit", "export_aggregate"})
        self.assertEqual(ROLE_PERMISSIONS["administrator"], {"maintain_role_catalog"})

    def test_fixed_scenario_contract(self):
        report = identity_report()
        self.assertEqual(report["summary"], {"total": 18, "passed": 18, "allow": 8, "deny": 10})
        for decision in report["decisions"]:
            with self.subTest(scenario=decision["scenario"]):
                self.assertEqual(decision["decision"], decision["expected"])
                self.assertEqual(decision["reason"], decision["expected_reason"])
                self.assertFalse(decision["enforcement"])

    def test_default_deny(self):
        for action in ACTIONS:
            with self.subTest(action=action):
                self.assertEqual(rehearse("DEMO-MISSING", action, TENANT)["decision"], "deny_example")
        self.assertEqual(rehearse("DEMO-ADMIN", "unregistered_action", TENANT)["reason"], "unknown_action")

    def test_scope_isolation_examples(self):
        for actor in ("DEMO-ANALYST", "DEMO-REVIEWER", "DEMO-AUDITOR", "DEMO-ADMIN"):
            self.assertEqual(rehearse(actor, "read_evidence", "CAMPUS-DEMO-B")["reason"], "scope_mismatch")
        self.assertEqual(rehearse("DEMO-OTHER-TENANT", "read_evidence", TENANT)["reason"], "scope_mismatch")

    def test_inactive_principal_denied(self):
        self.assertEqual(rehearse("DEMO-INACTIVE", "create_case", TENANT)["reason"], "inactive_principal")

    def test_review_author_constraints(self):
        for action in ("review_case", "review_draft"):
            with self.subTest(action=action):
                self.assertEqual(rehearse("DEMO-REVIEWER", action, TENANT, "DEMO-REVIEWER")["reason"], "separation_of_duties")
                self.assertEqual(rehearse("DEMO-REVIEWER", action, TENANT, "DEMO-OTHER-TENANT")["reason"], "unverified_author")
                self.assertEqual(rehearse("DEMO-REVIEWER", action, TENANT, "DEMO-ANALYST")["reason"], "policy_match")

    def test_report_is_deterministic_and_non_enforcing(self):
        with TemporaryDirectory() as tmp:
            with TestClient(create_app(Path(tmp) / "demo.sqlite3")) as client:
                before = client.get("/api/report").json()
                response = client.get("/api/identity")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json(), identity_report())
                self.assertEqual(response.json(), client.get("/api/identity").json())
                self.assertFalse(response.json()["enforcement"])
                self.assertEqual(response.json()["classification"], "synthetic")
                self.assertEqual(client.get("/api/report").json(), before)
                self.assertEqual(client.get("/api/health").json()["identity"], "not implemented")

    def test_portal_exposes_scope_not_login(self):
        with TemporaryDirectory() as tmp:
            with TestClient(create_app(Path(tmp) / "demo.sqlite3")) as client:
                page = client.get("/").text
                self.assertIn('href="#identity"', page)
                for name in ("identity", "identity-summary", "identity-roles", "identity-decisions", "identity-scope"):
                    self.assertIn(f'id="{name}"', page)
                self.assertIn("does not authenticate users or restrict access", page)


if __name__ == "__main__":
    unittest.main()
