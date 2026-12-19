"""Local workspace claim and durable single-deployment storage boundary."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
import os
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
from securecloud.persistence import Database
from securecloud.recovery import rehearse_recovery


class WorkspaceBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        cls.public = cls.key.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo).decode()

    def settings(self, workspace="workspace-a"):
        return AccessSettings("bearer", self.public, "urn:local-workspace-test", "local-workspace-api", workspace)

    def setUp(self):
        temp = TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "workspace.sqlite"
        self.client = TestClient(create_app(self.path, access_settings=self.settings()))
        self.addCleanup(self.client.close)

    def headers(self, workspace="workspace-a", roles=None, subject="analyst-a"):
        now = datetime.now(timezone.utc)
        claims = {"sub": subject, "roles": roles or ["analyst"], "iss": "urn:local-workspace-test",
                  "aud": "local-workspace-api", "iat": now, "exp": now + timedelta(minutes=5)}
        if workspace is not None:
            claims["workspace_id"] = workspace
        return {"Authorization": "Bearer " + jwt.encode(claims, self.key, algorithm="RS256")}

    def create_case(self):
        result = self.client.post("/api/cases", headers=self.headers(), json={"event_id": "EVT-DEMO-02", "note": "Generated workspace test"})
        self.assertEqual(result.status_code, 201)
        return result.json()["id"]

    def test_matching_workspace_can_read_and_write(self):
        self.create_case()
        self.assertEqual(self.client.get("/api/cases", headers=self.headers()).status_code, 200)

    def test_other_workspace_cannot_read_or_write_with_valid_signature(self):
        before = self.path.read_bytes()
        headers = self.headers("workspace-b")
        self.assertEqual(self.client.get("/api/inventory", headers=headers).status_code, 401)
        result = self.client.post("/api/cases", headers=headers, json={"event_id": "EVT-DEMO-02", "note": "Generated"})
        self.assertEqual(result.status_code, 401)
        self.assertNotIn("workspace-a", result.text); self.assertNotIn("workspace-b", result.text)
        self.assertEqual(before, self.path.read_bytes())

    def test_missing_and_malformed_workspace_claims_are_rejected(self):
        for workspace in (None, "", "Workspace-a", 1, ["workspace-a"], {"id": "workspace-a"}):
            with self.subTest(workspace=workspace):
                self.assertEqual(self.client.get("/api/cases", headers=self.headers(workspace)).status_code, 401)

    def test_admin_cannot_cross_workspace_boundary(self):
        self.assertEqual(self.client.post("/api/recovery/rehearse", headers=self.headers("workspace-b", ["admin"])).status_code, 401)

    def test_workspace_does_not_bypass_independent_review(self):
        case = self.create_case()
        result = self.client.post(f"/api/cases/{case}/demo-review", headers=self.headers(roles=["analyst", "reviewer"]), json={"decision": "approved", "rationale": "Generated"})
        self.assertEqual(result.status_code, 403)

    def test_restart_with_same_binding_retains_data(self):
        self.create_case()
        baseline = self.client.get("/api/cases", headers=self.headers()).json()
        with TestClient(create_app(self.path, access_settings=self.settings())) as reopened:
            self.assertEqual(reopened.get("/api/cases", headers=self.headers()).json(), baseline)

    def test_other_binding_cannot_reopen_database(self):
        before = self.path.read_bytes()
        with self.assertRaisesRegex(ValueError, "does not match"):
            create_app(self.path, access_settings=self.settings("workspace-b"))
        self.assertEqual(before, self.path.read_bytes())

    def test_disabling_binding_or_authentication_cannot_reopen_database(self):
        for settings in (self.settings(""), AccessSettings()):
            with self.subTest(mode=settings.mode), self.assertRaisesRegex(ValueError, "does not match"):
                create_app(self.path, access_settings=settings)

    def test_initialized_unbound_database_is_not_adopted(self):
        other = self.path.parent / "unbound.sqlite"
        create_app(other, access_settings=AccessSettings())
        before = other.read_bytes()
        with self.assertRaisesRegex(ValueError, "does not match"):
            create_app(other, access_settings=self.settings())
        self.assertEqual(before, other.read_bytes())

    def test_legacy_unbound_database_needs_explicit_migration(self):
        other = self.path.parent / "legacy.sqlite"
        with closing(sqlite3.connect(other)) as db:
            db.execute("CREATE TABLE legacy(value TEXT)"); db.commit()
        before = other.read_bytes()
        with self.assertRaisesRegex(ValueError, "fresh SQLite"):
            create_app(other, access_settings=self.settings())
        self.assertEqual(before, other.read_bytes())

    def test_public_status_exposes_only_binding_boolean(self):
        public = self.client.get("/api/auth/config")
        self.assertTrue(public.json()["workspace_binding_enforced"])
        self.assertNotIn("workspace-a", public.text)
        status = self.client.get("/api/implementation-status", headers=self.headers()).json()
        self.assertTrue(status["workspace_binding_enforced"])

    def test_recovery_preserves_binding_without_exposing_identifier(self):
        self.create_case(); before = self.path.read_bytes()
        result = self.client.post("/api/recovery/rehearse", headers=self.headers(roles=["admin"]))
        self.assertEqual(result.status_code, 200)
        report = result.json()
        self.assertTrue(report["passed"])
        self.assertEqual(next(row["rows"] for row in report["tables"] if row["table"] == "demo_workspace_binding"), 1)
        self.assertNotIn("workspace-a", result.text)
        self.assertEqual(before, self.path.read_bytes())

    def test_configuration_rejects_bad_identifiers_and_demo_binding(self):
        for value in ("with space", "../other", "x" * 65, 1, None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.settings(value)
        with self.assertRaisesRegex(ValueError, "requires bearer"):
            AccessSettings(workspace_id="workspace-a")
        with patch.dict(os.environ, {"SECURECLOUD_AUTH_MODE": "demo", "SECURECLOUD_WORKSPACE_ID": "workspace-a"}, clear=True):
            with self.assertRaisesRegex(ValueError, "requires bearer"):
                AccessSettings.from_environment()

    def test_postgres_binding_is_rejected_without_driver_connection(self):
        database = Database(self.path, "postgresql://fictional.invalid/reference", allow_external=True)
        with patch.object(database, "connect") as connect:
            with self.assertRaisesRegex(ValueError, "SQLite only"):
                database.enforce_workspace("workspace-a")
        connect.assert_not_called()

    def test_competing_first_starts_cannot_claim_one_database(self):
        other = self.path.parent / "race.sqlite"
        def bind(workspace):
            try:
                Database(other).enforce_workspace(workspace)
                return "accepted"
            except ValueError:
                return "rejected"
        # Empty means an explicitly unbound deployment, which must also reserve its mode.
        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(bind, ["", "workspace-a"]))
        self.assertEqual(sorted(results), ["accepted", "rejected"])
        with closing(sqlite3.connect(other)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM demo_workspace_binding").fetchone()[0], 1)
