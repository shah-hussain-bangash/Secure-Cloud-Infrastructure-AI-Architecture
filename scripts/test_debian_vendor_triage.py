"""Generated tests for source identity, grouping and conservative vendor-state handling."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import unittest
from scripts.debian_vendor_triage import canonical_hash, parse_inventory, replay, vendor_status


def fixture():
    findings = [{"binary_package": binary, "installed_binary_version": "1:2.0-1",
                 "source_package": "example-source", "installed_source_version": "2.0-1",
                 "advisory_id": "CVE-2026-12345", "severity": "HIGH"} for binary in ("example-a", "example-b")]
    inputs = {"format_version": 1, "release": "trixie", "findings": findings,
              "image_config_digest": "sha256:" + "1"*64, "image_index_digest": "sha256:" + "2"*64}
    snapshot = {"format_version": 1, "release": "trixie", "input_sha256": canonical_hash(inputs),
        "receipt": {"retrieved_utc": "2026-12-21T12:00:00+00:00"},
        "entries": [{"source_package": "example-source", "advisory_id": "CVE-2026-12345",
                     "issue_present": True, "release_present": True, "status": "open"}]}
    return inputs, snapshot


class TriageTests(unittest.TestCase):
    def test_source_version_is_not_binary_epoch(self):
        row = parse_inventory("example-a:amd64\t1:2.0-1+b1\texample-source\t2.0-1")["example-a"]
        self.assertEqual(row["installed_source_version"], "2.0-1")
        self.assertEqual(row["installed_binary_version"], "1:2.0-1+b1")

    def test_ambiguous_multiarch_rejected(self):
        with self.assertRaises(ValueError):
            parse_inventory("example:amd64\t1\texample\t1\nexample:arm64\t1\texample\t1")

    def test_missing_source_mapping_rejected(self):
        with self.assertRaises(ValueError):
            parse_inventory("example\t1\t\t1")

    def test_grouping_retains_both_blocking_matches(self):
        summary, groups = replay(*fixture())
        self.assertEqual((summary["scanner_match_count"], summary["source_advisory_groups"], summary["blocking_scanner_matches"]), (2, 1, 2))
        self.assertEqual(len(groups[0]["scanner_matches"]), 2)
        self.assertFalse(summary["scanner_gate_changed"])
        self.assertFalse(summary["production_ready"])

    def test_no_dsa_does_not_clear_open_state(self):
        value = {"issue_present": True, "release_present": True, "status": "open", "has_nodsa_annotation": True, "nodsa_reason": "ignored"}
        self.assertEqual(vendor_status(value), "vendor_open")

    def test_resolved_requires_version_review(self):
        value = {"issue_present": True, "release_present": True, "status": "resolved", "fixed_version": "0"}
        self.assertEqual(vendor_status(value), "vendor_resolved_requires_version_review")

    def test_missing_and_unknown_states_stay_unassessed(self):
        for value, expected in [
            ({"issue_present": False}, "vendor_issue_unmatched"),
            ({"issue_present": True, "release_present": False}, "vendor_release_unassessed"),
            ({"issue_present": True, "release_present": True, "status": "new-schema"}, "vendor_schema_unassessed"),
            ({"issue_present": True, "release_present": True, "status": "undetermined"}, "vendor_undetermined")]:
            self.assertEqual(vendor_status(value), expected)

    def test_changed_scan_cannot_reuse_vendor_slice(self):
        inputs, snapshot = fixture()
        inputs["findings"][0]["severity"] = "LOW"
        with self.assertRaises(ValueError):
            replay(inputs, snapshot)

    def test_incomplete_slice_rejected(self):
        inputs, snapshot = fixture()
        snapshot["entries"] = []
        with self.assertRaises(ValueError):
            replay(inputs, snapshot)

    def test_duplicate_vendor_entry_rejected(self):
        inputs, snapshot = fixture()
        snapshot["entries"].append(deepcopy(snapshot["entries"][0]))
        with self.assertRaises(ValueError):
            replay(inputs, snapshot)

    def test_duplicate_scanner_match_rejected(self):
        inputs, snapshot = fixture()
        inputs["findings"].append(deepcopy(inputs["findings"][0]))
        snapshot["input_sha256"] = canonical_hash(inputs)
        with self.assertRaises(ValueError):
            replay(inputs, snapshot)

    def test_wrong_release_rejected(self):
        inputs, snapshot = fixture()
        snapshot["release"] = "bookworm"
        with self.assertRaises(ValueError):
            replay(inputs, snapshot)

    def test_non_boolean_presence_rejected(self):
        inputs, snapshot = fixture()
        snapshot["entries"][0]["issue_present"] = "false"
        with self.assertRaises(ValueError):
            replay(inputs, snapshot)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromTestCase(TriageTests))
    record = {"classification": "generated_vendor_triage_tests", "tests": result.testsRun,
              "failures": len(result.failures), "errors": len(result.errors), "passed": result.wasSuccessful(),
              "production_ready": False}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8", newline="\n")
    if not result.wasSuccessful():
        raise SystemExit(1)


if __name__ == "__main__":
    main()
