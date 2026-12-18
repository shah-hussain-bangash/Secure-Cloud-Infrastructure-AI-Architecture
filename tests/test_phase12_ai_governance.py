"""Governed mock-provider boundary contracts; no external model or tools."""
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fastapi.testclient import TestClient
from securecloud.app import create_app, load_fixture
from securecloud.governed_ai import POLICY, PROVIDER, governed_summary, governance_evaluation, structured_stub


class GovernedAIContracts(unittest.TestCase):
    def setUp(self):
        self.fixture = load_fixture()
        self.event = self.fixture["events"][0]
        self.asset = self.fixture["assets"][0]

    def test_fixed_evaluation(self):
        result = governance_evaluation(self.fixture)
        self.assertEqual(result["summary"], {"total": 16, "passed": 16, "drafts": 3, "abstentions": 13})
        self.assertFalse(result["model_inference"])
        self.assertFalse(result["operational_action"])

    def test_admitted_draft(self):
        result = governed_summary(self.event, self.asset)
        self.assertEqual(result["evidence_refs"], [self.event["event_id"]])
        self.assertEqual(result["provider"], PROVIDER)
        self.assertEqual(result["governance"]["policy"], POLICY)
        self.assertEqual(result["governance"]["reason"], "exact_evidence_match")
        self.assertFalse(result["governance"]["operational_action"])

    def test_invalid_source_does_not_call_provider(self):
        calls = []
        result = governed_summary(None, self.asset, lambda packet: calls.append(packet))
        self.assertEqual(calls, [])
        self.assertEqual(result["governance"]["reason"], "source_not_admitted")

    def test_minimal_packet_excludes_notes(self):
        seen = []
        def inspect(packet):
            seen.append(asdict(packet))
            return structured_stub(packet)
        governed_summary({**self.event, "note": "Fictional analyst note"}, self.asset, inspect)
        self.assertEqual(set(seen[0]), {"event_id", "asset_id", "category", "observed_at"})

    def test_mismatched_facts_abstain(self):
        for key in ("event_id", "asset_id", "category", "observed_at"):
            with self.subTest(field=key):
                result = governed_summary(self.event, self.asset, lambda p: {
                    "outcome": "draft", "facts": {**asdict(p), key: "other"}
                })
                self.assertEqual(result["governance"]["reason"], "evidence_mismatch")
                self.assertEqual(result["evidence_refs"], [])
                self.assertEqual(result["summary"], "")

    def test_extra_response_fields_rejected(self):
        for response in (lambda p: {**structured_stub(p), "extra": "fictional"},
                         lambda p: {"outcome": "draft", "facts": {**asdict(p), "extra": "fictional"}}):
            result = governed_summary(self.event, self.asset, response)
            self.assertEqual(result["governance"]["reason"], "invalid_response_contract")

    def test_provider_failure_does_not_leak_error(self):
        def unavailable(_):
            raise RuntimeError("Fictional internal error")
        result = governed_summary(self.event, self.asset, unavailable)
        self.assertEqual(result["governance"]["reason"], "provider_failure")
        self.assertNotIn("Fictional internal error", str(result))

    def test_provider_abstention(self):
        result = governed_summary(self.event, self.asset, lambda _: {"outcome": "abstain", "facts": None})
        self.assertEqual(result["outcome"], "insufficient_evidence")
        self.assertEqual(result["governance"]["reason"], "provider_abstained")

    def test_api_rehearsal_and_draft_are_advisory(self):
        with TemporaryDirectory() as tmp:
            with TestClient(create_app(Path(tmp) / "demo.sqlite3")) as client:
                baseline = client.get("/api/report").json()
                result = client.get("/api/ai-governance").json()
                self.assertEqual(result, governance_evaluation(self.fixture))
                self.assertEqual(client.get("/api/report").json(), baseline)
                created = client.post("/api/cases", json={"event_id": "EVT-DEMO-01", "note": "Fictional case note"})
                self.assertEqual(created.status_code, 201)
                cid = created.json()["id"]
                draft = client.post(f"/api/cases/{cid}/drafts", json={})
                self.assertEqual(draft.status_code, 201)
                data = draft.json()
                self.assertEqual(data["state"], "PENDING_DEMO")
                self.assertEqual(data["body"]["governance"]["decision"], "advisory_draft")
                self.assertNotIn("Fictional case note", str(data["body"]))
                self.assertEqual(client.get("/api/cases").json()["cases"][0]["state"], "IN_REVIEW")
                self.assertEqual(client.get("/api/drafts").json()["drafts"][0]["body"], data["body"])

    def test_dashboard_scope_and_targets(self):
        with TemporaryDirectory() as tmp:
            with TestClient(create_app(Path(tmp) / "demo.sqlite3")) as client:
                html = client.get("/").text
                for identifier in ("ai-governance", "ai-summary", "ai-scope", "ai-scenarios"):
                    self.assertIn(f'id="{identifier}"', html)
                self.assertIn("No trained model, tools or external actions.", html)


if __name__ == "__main__":
    unittest.main()
