"""Offline fail-closed PostgreSQL image entrypoint contract."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts.postgres_runtime import create_app


class PostgresImageContractTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "database-url"
        self.path.write_text("postgresql://generated@127.0.0.1/generated")
        self.environment = {
            "SECURECLOUD_AUTH_MODE": "bearer",
            "SECURECLOUD_WORKSPACE_ID": "generated-image",
            "SECURECLOUD_ALLOW_EXTERNAL_CONNECTIONS": "true",
            "SECURECLOUD_DATABASE_URL_FILE": str(self.path),
        }
        self.factory = patch("scripts.postgres_runtime.application_factory")
        self.application = self.factory.start()
        self.addCleanup(self.factory.stop)

    def invoke(self, overrides=None):
        with patch.dict(os.environ, {**self.environment, **(overrides or {})}, clear=True):
            return create_app()

    def test_authentication_cannot_fall_back_to_demo(self):
        for value in ("", "demo", "unknown"):
            with self.subTest(mode=value), self.assertRaisesRegex(ValueError, "requires bearer"):
                self.invoke({"SECURECLOUD_AUTH_MODE": value})
        self.application.assert_not_called()

    def test_workspace_binding_is_required(self):
        with self.assertRaisesRegex(ValueError, "workspace binding"):
            self.invoke({"SECURECLOUD_WORKSPACE_ID": ""})
        self.application.assert_not_called()

    def test_external_connections_need_exact_opt_in(self):
        for value in ("", "True", "false"):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "opt-in"):
                self.invoke({"SECURECLOUD_ALLOW_EXTERNAL_CONNECTIONS": value})
        self.application.assert_not_called()

    def test_inline_url_and_missing_file_are_rejected(self):
        for overrides in ({"SECURECLOUD_DATABASE_URL": "postgresql://generated@localhost/generated"},
                          {"SECURECLOUD_DATABASE_URL_FILE": ""}):
            with self.subTest(overrides=overrides), self.assertRaisesRegex(ValueError, "mounted database URL file"):
                self.invoke(overrides)
        self.application.assert_not_called()

    def test_invalid_missing_and_oversized_files_are_sanitized(self):
        for value in ("", "sqlite:///PRIVATE", "postgresql://[PRIVATE", "x" * 8193):
            self.path.write_text(value)
            with self.subTest(length=len(value)), self.assertRaisesRegex(ValueError, "^PostgreSQL database URL file is unavailable or invalid$"):
                self.invoke()
        self.path.unlink()
        with self.assertRaisesRegex(ValueError, "^PostgreSQL database URL file is unavailable or invalid$"):
            self.invoke()
        self.application.assert_not_called()

    def test_valid_configuration_passes_explicit_contract(self):
        with patch("scripts.postgres_runtime.AccessSettings.from_environment", return_value=object()) as settings:
            self.assertIs(self.invoke(), self.application.return_value)
        self.application.assert_called_once_with(
            access_settings=settings.return_value,
            database_url="postgresql://generated@127.0.0.1/generated",
            allow_external_connections=True)


if __name__ == "__main__":
    unittest.main()
