"""Reference mismatches must remain visible and strict runs must fail closed."""
from importlib.metadata import PackageNotFoundError
import unittest
from unittest.mock import patch
from scripts.environment_check import audit_environment
from scripts.quality_gate import run_quality_gate


class EnvironmentCheckTests(unittest.TestCase):
    def test_matching_direct_versions(self):
        result = audit_environment("PyJWT[crypto]==2.15.1\n# comment", "3.12.9", lambda _: "2.15.1")
        self.assertTrue(result["reference_environment_matches"])
        self.assertEqual(result["packages"][0]["name"], "PyJWT")

    def test_python_and_package_mismatches(self):
        for python, installed in (("3.14.8", "1.0"), ("3.12.1", "2.0")):
            with self.subTest(python=python, installed=installed):
                self.assertFalse(audit_environment("example==1.0", python, lambda _: installed)["reference_environment_matches"])

    def test_missing_package(self):
        def missing(_):
            raise PackageNotFoundError("example")
        result = audit_environment("example==1.0", "3.12.1", missing)
        self.assertIsNone(result["packages"][0]["actual"])
        self.assertFalse(result["reference_environment_matches"])

    def test_empty_and_unsupported_requirements_fail_closed(self):
        for requirement in ("", "example>=1.0", "-r other.txt", "https://example.invalid/package"):
            self.assertFalse(audit_environment(requirement, "3.12.1", lambda _: "1.0")["reference_environment_matches"])

    def test_strict_mismatch_never_discovers_tests(self):
        with patch("scripts.quality_gate.audit_environment", return_value={"reference_environment_matches": False}), patch("unittest.defaultTestLoader.discover") as discover:
            result = run_quality_gate(require_reference_environment=True)
        discover.assert_not_called()
        self.assertEqual(result["tests"]["run"], 0)
        self.assertFalse(result["decision"]["local_reference_accepted"])
