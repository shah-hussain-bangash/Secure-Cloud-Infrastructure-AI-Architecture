"""Generated tests for source identity, grouping and conservative vendor-state handling."""
import argparse
from copy import deepcopy
import json
import hashlib
from pathlib import Path
import unittest
from scripts.debian_vendor_triage import canonical_hash, parse_inventory, replay, vendor_status, validate_oci_scan, oci_inventory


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


class OciTriageTests(unittest.TestCase):
    def intake(self):
        from scripts.test_image_assurance import scan, NOW, IMAGE, REVISION
        from scripts.scan_os_image import assess_report
        from scripts.verify_image_provenance import SOURCE
        raw = scan()
        raw["Metadata"]["OS"]["Name"] = "13.8"
        raw["Results"][0]["Vulnerabilities"] = [{"VulnerabilityID": "CVE-2026-12345",
            "PkgName": "example", "InstalledVersion": "1", "Severity": "HIGH"}]
        encoded = json.dumps(raw).encode()
        provenance = {"classification": "local_unsigned_oci_provenance_check",
            "local_structure_and_content_match": True, "image_config_digest": IMAGE,
            "image_manifest_digest": "sha256:" + "4" * 64,
            "provenance": {"declared_revision": REVISION, "declared_source": SOURCE,
                           "declared_dockerfile": "Dockerfile.postgres"},
            "build_inputs": {"profile": "postgresql"}}
        summary = assess_report(raw, {"UpdatedAt": NOW.isoformat()}, provenance, NOW)
        summary["raw_report_sha256"] = hashlib.sha256(encoded).hexdigest()
        return encoded, summary, provenance, REVISION, NOW


    def oci_replay_fixture(self):
        inputs, snapshot = fixture()
        inputs["format_version"] = snapshot["format_version"] = 2
        del inputs["image_index_digest"]
        inputs.update({"image_manifest_digest": "sha256:" + "4" * 64,
                       "source_revision": "a" * 40, "runtime_profile": "postgresql"})
        snapshot["input_sha256"] = canonical_hash(inputs)
        return inputs, snapshot

    def test_oci_schema_replay_retains_distinct_config_and_manifest(self):
        inputs, snapshot = self.oci_replay_fixture()
        summary, groups = replay(inputs, snapshot)
        self.assertIsNone(summary["image_index_digest"])
        self.assertEqual(summary["image_manifest_digest"], inputs["image_manifest_digest"])
        self.assertEqual(summary["blocking_scanner_matches"], 2)
        self.assertEqual(len(groups), 1)

    def test_oci_manifest_must_not_be_relabelled_as_index(self):
        inputs, snapshot = self.oci_replay_fixture()
        inputs["image_index_digest"] = inputs["image_manifest_digest"]
        snapshot["input_sha256"] = canonical_hash(inputs)
        with self.assertRaises(ValueError):
            replay(inputs, snapshot)

    def test_valid_blocked_scan_retains_its_policy_result(self):
        raw, summary, provenance, revision, now = self.intake()
        value = validate_oci_scan(raw, summary, provenance, revision, "postgresql", now)
        self.assertEqual(value["Metadata"]["ImageID"], provenance["image_config_digest"])
        self.assertFalse(summary["local_os_policy_passed"])

    def test_raw_bytes_must_match_published_hash(self):
        raw, summary, provenance, revision, now = self.intake()
        with self.assertRaises(ValueError):
            validate_oci_scan(raw + b" ", summary, provenance, revision, "postgresql", now)

    def test_changed_summary_cannot_hide_blocking_matches(self):
        raw, summary, provenance, revision, now = self.intake()
        summary["severity_counts"]["HIGH"] = 0
        with self.assertRaises(ValueError):
            validate_oci_scan(raw, summary, provenance, revision, "postgresql", now)

    def test_wrong_source_revision_profile_config_or_unverified_inputs_rejected(self):
        raw, summary, original, revision, now = self.intake()
        cases = []
        for key, value in [("declared_revision", "f" * 40), ("declared_source", "https://other.invalid/repo"),
                           ("declared_dockerfile", "Dockerfile")]:
            changed = deepcopy(original)
            changed["provenance"][key] = value
            cases.append(changed)
        changed = deepcopy(original)
        changed["build_inputs"]["profile"] = "sqlite"
        cases.append(changed)
        changed = deepcopy(original)
        changed["image_config_digest"] = "sha256:" + "0" * 64
        cases.append(changed)
        changed = deepcopy(original)
        changed["local_structure_and_content_match"] = False
        cases.append(changed)
        for changed in cases:
            with self.subTest(changed=changed):
                with self.assertRaises(ValueError):
                    validate_oci_scan(raw, summary, changed, revision, "postgresql", now)

    def test_stale_scan_cannot_be_used_for_fresh_collection(self):
        from datetime import timedelta
        raw, summary, provenance, revision, now = self.intake()
        with self.assertRaises(ValueError):
            validate_oci_scan(raw, summary, provenance, revision, "postgresql", now + timedelta(days=3))

    def runner(self, image=None, process_error=False, exit_code="0", cleanup_error=False):
        calls = []
        expected = "sha256:" + "2" * 64
        identifier = "a" * 64
        def run(*args):
            calls.append(args)
            if args[0] == "create":
                return identifier
            if args[0] == "rm":
                if cleanup_error:
                    raise ValueError("controlled cleanup failure")
                return identifier
            if args[0] == "start":
                if process_error:
                    raise ValueError("controlled inventory failure")
                return "example:amd64\t1:2.0-1+b1\texample-source\t2.0-1"
            if "{{.State.ExitCode}}" in args:
                return exit_code
            return json.dumps({"mediaType": "application/vnd.oci.image.manifest.v1+json", "digest": image or expected})
        return run, calls, expected, identifier

    def test_owned_process_manifest_and_exact_source_inventory(self):
        run, calls, expected, identifier = self.runner()
        inventory = oci_inventory("controlled-image", expected, run)
        self.assertEqual(inventory["example"]["installed_source_version"], "2.0-1")
        create = calls[0]
        self.assertEqual(create[create.index("--network") + 1], "none")
        self.assertIn("--read-only", create)
        self.assertEqual(create[create.index("--entrypoint") + 1], "dpkg-query")
        self.assertNotIn("--mount", create)
        self.assertEqual(calls[-1], ("rm", "--force", "--volumes", identifier))

    def test_wrong_manifest_prevents_process_start_and_still_cleans_up(self):
        run, calls, expected, identifier = self.runner(image="sha256:" + "9" * 64)
        with self.assertRaisesRegex(ValueError, "manifest mismatch"):
            oci_inventory("controlled-image", expected, run)
        self.assertFalse(any(row[0] == "start" for row in calls))
        self.assertEqual(calls[-1], ("rm", "--force", "--volumes", identifier))


    def test_missing_or_wrong_manifest_descriptor_fails_before_start(self):
        for descriptor in (None, {"mediaType": "other", "digest": "sha256:" + "2" * 64}):
            run, calls, expected, identifier = self.runner()
            def changed(*args):
                if "{{json .ImageManifestDescriptor}}" in args:
                    calls.append(args)
                    return json.dumps(descriptor)
                return run(*args)
            with self.assertRaises(ValueError):
                oci_inventory("controlled-image", expected, changed)
            self.assertFalse(any(row[0] == "start" for row in calls))
            self.assertEqual(calls[-1], ("rm", "--force", "--volumes", identifier))

    def test_manifest_rechecked_after_inventory_exit(self):
        run, calls, expected, identifier = self.runner()
        seen = 0
        def changed(*args):
            nonlocal seen
            if "{{json .ImageManifestDescriptor}}" in args:
                seen += 1
                if seen == 2:
                    calls.append(args)
                    return json.dumps({"mediaType": "application/vnd.oci.image.manifest.v1+json",
                                       "digest": "sha256:" + "9" * 64})
            return run(*args)
        with self.assertRaisesRegex(ValueError, "identity changed"):
            oci_inventory("controlled-image", expected, changed)
        self.assertEqual(calls[-1], ("rm", "--force", "--volumes", identifier))

    def test_process_failure_still_cleans_up(self):
        run, calls, expected, identifier = self.runner(process_error=True)
        with self.assertRaises(ValueError):
            oci_inventory("controlled-image", expected, run)
        self.assertEqual(calls[-1], ("rm", "--force", "--volumes", identifier))

    def test_nonzero_inventory_exit_is_rejected(self):
        run, calls, expected, identifier = self.runner(exit_code="1")
        with self.assertRaisesRegex(ValueError, "process failed"):
            oci_inventory("controlled-image", expected, run)
        self.assertEqual(calls[-1], ("rm", "--force", "--volumes", identifier))

    def test_cleanup_failure_cannot_return_accepted_inventory(self):
        run, calls, expected, identifier = self.runner(cleanup_error=True)
        with self.assertRaisesRegex(ValueError, "cleanup failure"):
            oci_inventory("controlled-image", expected, run)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromModule(__import__(__name__, fromlist=["unused"])))
    record = {"classification": "generated_vendor_triage_tests", "tests": result.testsRun,
              "failures": len(result.failures), "errors": len(result.errors), "passed": result.wasSuccessful(),
              "production_ready": False}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8", newline="\n")
    if not result.wasSuccessful():
        raise SystemExit(1)


if __name__ == "__main__":
    main()
