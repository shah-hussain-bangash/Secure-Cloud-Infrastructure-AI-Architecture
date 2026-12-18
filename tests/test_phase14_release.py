"""Integrated reference-release checks using disposable synthetic records."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from fastapi.testclient import TestClient
from securecloud.app import create_app
from scripts.verify_release import API_PATHS, SAMPLES, run_workflow, verify_release


class IntegratedReleaseTests(unittest.TestCase):
    def test_full_workflow(self):
        with TemporaryDirectory() as tmp:
            with TestClient(create_app(Path(tmp) / "release.sqlite3")) as client:
                checks = run_workflow(client)
                self.assertEqual(len(checks), 12)
                self.assertTrue(all(checks.values()))

    def test_all_local_api_contracts(self):
        with TemporaryDirectory() as tmp:
            with TestClient(create_app(Path(tmp) / "release.sqlite3")) as client:
                self.assertEqual(len(API_PATHS), 12)
                for path in API_PATHS:
                    with self.subTest(path=path):
                        self.assertEqual(client.get(path).status_code, 200)

    def test_full_release_rehearsal(self):
        result = verify_release()
        self.assertFalse(result["production_ready"])
        self.assertEqual(len(result["checks"]), 16)
        self.assertTrue(all(result["checks"].values()))
        self.assertEqual(result["performance"]["sample_count"], SAMPLES * len(API_PATHS))
        self.assertEqual(sum(v["passed"] for v in result["scenario_counts"].values()), 58)
        self.assertTrue(result["recovery"]["payloads_equal"])
        self.assertFalse(result["migration"]["postgresql_runtime_verified"])


if __name__ == "__main__":
    unittest.main()
