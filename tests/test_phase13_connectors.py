"""Offline generated cloud connector contracts; no cloud service interaction."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fastapi.testclient import TestClient
from securecloud.app import create_app
from securecloud.cloud import load_cloud_fixture
from securecloud.cloud_connectors import load_connector_fixture, normalize, connector_report

ROOT = Path(__file__).resolve().parent.parent


class CloudConnectorContracts(unittest.TestCase):
    def setUp(self):
        self.fixture = load_connector_fixture(ROOT / "fixtures" / "cloud-connector-demo.json")
        self.planning = load_cloud_fixture(ROOT / "fixtures" / "cloud-demo.json")
        self.azure = self.fixture["batches"][0]

    def run_batch(self, raw, provider="Azure"):
        return normalize(raw, provider, self.fixture["reference_at"], self.planning)

    def test_generated_contract_scenarios(self):
        r = connector_report(self.fixture, self.planning)
        self.assertEqual(r["summary"], {"provider_count": 3, "admitted_batches": 3, "records": 6, "scenarios": 14, "passed": 14})
        self.assertEqual(r["live_connections"], 0)
        self.assertEqual(r["operational_actions"], 0)

    def test_normalized_inventory_matches_planning(self):
        r = connector_report(self.fixture, self.planning)["inventory"]
        self.assertEqual({(row["id"], row["provider"], row["kind"], row["owner"]) for row in r},
                         {(row["id"], row["provider"], row["kind"], row["owner"]) for row in self.planning["resources"]})
        self.assertTrue(all(row["classification"] == "synthetic" for row in r))

    def test_missing_and_stale_examples_exclude_inventory(self):
        for batch, expected in [(None, "unavailable_example"),
                                ({**self.azure, "observed_at": "2026-12-18T07:59:59Z"}, "stale_example")]:
            result = self.run_batch(batch)
            self.assertEqual(result["status"], expected)
            self.assertFalse(result["records"])

    def test_freshness_boundary_and_time_validation(self):
        self.assertEqual(self.run_batch({**self.azure, "observed_at": "2026-12-18T08:00:00Z"})["status"], "admitted_example")
        for value in ("2026-12-18T09:00:01Z", "invalid", "2026-12-18T08:40:00"):
            self.assertEqual(self.run_batch({**self.azure, "observed_at": value})["status"], "rejected_example")

    def test_scope_and_classification(self):
        for field, value in [("scope", "OTHER-DEMO"), ("classification", "external")]:
            result = self.run_batch({**self.azure, field: value})
            self.assertEqual(result["status"], "rejected_example")
            self.assertFalse(result["records"])

    def test_provider_match_required(self):
        self.assertEqual(self.run_batch(self.azure, "AWS")["reason"], "provider_mismatch")
        self.assertEqual(self.run_batch(self.azure, "unsupported")["reason"], "unsupported_provider")

    def test_duplicate_and_partial_batches_not_admitted(self):
        batch = deepcopy(self.azure)
        batch["records"].append(batch["records"][0])
        self.assertEqual(self.run_batch(batch)["reason"], "duplicate_record")
        result = self.run_batch({**self.azure, "records": self.azure["records"][:1]})
        self.assertEqual(result["reason"], "incomplete_fixture")
        self.assertFalse(result["records"])

    def test_invalid_row_rejects_whole_batch(self):
        for field, value in [("demo_owner", " "), ("demo_service", 1), ("extra", "fictional")]:
            batch = deepcopy(self.azure)
            batch["records"][1][field] = value
            result = self.run_batch(batch)
            self.assertEqual(result["status"], "rejected_example")
            self.assertEqual(result["records"], [])

    def test_reference_reconciliation(self):
        batch = deepcopy(self.azure)
        batch["records"][0]["demo_owner"] = "Different fictional owner"
        self.assertEqual(self.run_batch(batch)["reason"], "unmatched_planning_reference")

    def test_report_api_is_read_only_and_dashboard_is_labeled(self):
        with TemporaryDirectory() as tmp:
            with TestClient(create_app(Path(tmp) / "demo.sqlite3")) as client:
                before = client.get("/api/report").json()
                response = client.get("/api/cloud-connectors")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json(), connector_report(self.fixture, self.planning))
                self.assertEqual(client.get("/api/report").json(), before)
                page = client.get("/").text
                for identifier in ("connectors", "connector-summary", "connector-scenarios", "connector-inventory"):
                    self.assertIn(f'id="{identifier}"', page)
                self.assertIn("No cloud accounts, SDK calls, live health or compliance verdicts.", page)


if __name__ == "__main__":
    unittest.main()
