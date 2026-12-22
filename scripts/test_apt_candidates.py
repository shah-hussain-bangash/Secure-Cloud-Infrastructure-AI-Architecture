"""Candidate metadata/plan and owned-container regression tests; no package installation."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from scripts.apt_candidate_probe import candidate_record, simulation_rows, options
from scripts.review_apt_candidates import candidate_container, selected_packages
from scripts.debian_vendor_triage import canonical_hash
from scripts.test_debian_vendor_triage import fixture
from scripts.verify_image_provenance import SOURCE

REV = "a" * 40
CONFIG = "sha256:" + "1" * 64
MANIFEST = "sha256:" + "2" * 64


class CandidateTests(unittest.TestCase):
    def test_newer_candidate_uses_comparator_and_official_origin(self):
        calls = []
        def compare(a, b):
            calls.append((a, b))
            return "newer"
        row = candidate_record("example", "9.9-9", "  Installed: 9.9-9\n  Candidate: 1:1.0-1\n",
            " example | 1:1.0-1 | https://deb.debian.org/debian trixie/main amd64 Packages\n", compare)
        self.assertEqual(calls, [("1:1.0-1", "9.9-9")])
        self.assertEqual(row["ordering"], "newer")
        self.assertTrue(row["candidate_in_configured_indexes"])

    def test_missing_or_mismatched_policy_cannot_look_current(self):
        for text in ("Candidate: 1\n", "Installed: 2\nCandidate: 2\n", "Installed: 1\nCandidate: 1\nCandidate: 2\n"):
            with self.assertRaises(ValueError):
                candidate_record("example", "1", text, "")

    def test_no_candidate_is_unavailable_without_version_comparison(self):
        def compare(*args):
            raise AssertionError("No version should be compared")
        row = candidate_record("example", "1", "Installed: 1\nCandidate: (none)\n", "", compare)
        self.assertEqual(row["ordering"], "unavailable")
        self.assertFalse(row["candidate_in_configured_indexes"])

    def test_newer_candidate_requires_index_origin(self):
        with self.assertRaisesRegex(ValueError, "not_in_indexes"):
            candidate_record("example", "1", "Installed: 1\nCandidate: 2\n", "", lambda *a: "newer")

    def test_unknown_or_wrong_origin_rejected(self):
        for text in ("example | 2 | https://other.invalid trixie/main amd64 Packages",
                     "example | 2 | https://deb.debian.org/debian sid/main amd64 Packages"):
            with self.assertRaises(ValueError):
                candidate_record("example", "1", "Installed: 1\nCandidate: 2\n", text, lambda *a: "newer")

    def test_simulation_rejects_removal_and_unparseable_install_rows(self):
        for text in ("Remv example [1]\n", "Inst incomplete"):
            with self.assertRaises(ValueError):
                simulation_rows(text)
        rows = simulation_rows("Inst example [1] (2 Debian:stable [amd64])\nConf example (2 Debian:stable [amd64])")
        self.assertEqual(rows, [{"package": "example", "installed_version": "1", "planned_version": "2"}])

    def binding(self):
        inputs, snapshot = fixture()
        inputs["format_version"] = snapshot["format_version"] = 2
        del inputs["image_index_digest"]
        inputs.update({"source_revision": REV, "runtime_profile": "postgresql",
                       "image_manifest_digest": MANIFEST, "image_config_digest": CONFIG})
        snapshot["input_sha256"] = canonical_hash(inputs)
        provenance = {"classification": "local_unsigned_oci_provenance_check",
                      "provenance": {"declared_revision": REV, "declared_source": SOURCE, "declared_dockerfile": "Dockerfile.postgres"}, "build_inputs": {"profile": "postgresql"},
                      "local_structure_and_content_match": True, "image_manifest_digest": MANIFEST,
                      "image_config_digest": CONFIG}
        return inputs, snapshot, provenance

    def test_selection_is_blocking_and_bound_to_source_profile_and_image(self):
        inputs, snapshot, provenance = self.binding()
        inputs["findings"][1]["severity"] = "LOW"
        snapshot["input_sha256"] = canonical_hash(inputs)
        self.assertEqual(selected_packages(inputs, snapshot, provenance, REV, "postgresql"), {"example-a": "1:2.0-1"})
        for key in ("image_config_digest", "image_manifest_digest"):
            changed = deepcopy(provenance)
            changed[key] = "sha256:" + "9" * 64
            with self.assertRaises(ValueError):
                selected_packages(inputs, snapshot, changed, REV, "postgresql")
        with self.assertRaises(ValueError):
            selected_packages(inputs, snapshot, provenance, "b" * 40, "postgresql")
        with self.assertRaises(ValueError):
            selected_packages(inputs, snapshot, provenance, REV, "sqlite")

    def test_conflicting_installed_versions_are_rejected(self):
        inputs, snapshot, provenance = self.binding()
        row = deepcopy(inputs["findings"][0])
        row.update({"advisory_id": "CVE-2026-54321", "installed_binary_version": "different"})
        inputs["findings"].append(row)
        entry = deepcopy(snapshot["entries"][0])
        entry["advisory_id"] = row["advisory_id"]
        snapshot["entries"].append(entry)
        snapshot["input_sha256"] = canonical_hash(inputs)
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            selected_packages(inputs, snapshot, provenance, REV, "postgresql")

    def fake(self, manifest=MANIFEST, bad_report=False, failed_start=False, failed_cleanup=False):
        calls = []
        identifier = "a" * 64
        report = {"classification": "disposable_signed_apt_candidate_observation", "authenticated_update_completed": True,
            "installed_status_unchanged": not bad_report, "packages_installed": False, "release_gate_changed": False,
            "selected_binary_packages": 1, "candidate_packages": [{"binary_package": "example", "installed_version": "1"}]}
        def run(*args, input_text=None):
            calls.append((args, input_text))
            if args[0] == "create":
                return identifier
            if args[0] == "rm":
                if failed_cleanup:
                    raise ValueError("cleanup failed")
                return identifier
            if args[0] == "start":
                if failed_start:
                    raise ValueError("probe failed")
                return json.dumps(report)
            if "{{.State.ExitCode}}" in args:
                return "0"
            return json.dumps({"mediaType": "application/vnd.oci.image.manifest.v1+json", "digest": manifest})
        return run, calls, identifier

    def test_owned_candidate_container_restricts_writes_and_cleans_up(self):
        run, calls, identifier = self.fake()
        report = candidate_container("controlled-image", MANIFEST, {"example": "1"}, "controlled payload", run)
        self.assertTrue(report["installed_status_unchanged"])
        args = calls[0][0]
        self.assertIn("--read-only", args)
        self.assertEqual(args[args.index("--user") + 1], "10001:10001")
        self.assertNotIn("--mount", args)
        self.assertEqual(json.loads(next(value for a, value in calls if a[0] == "start")), {"example": "1"})
        self.assertEqual(calls[-1][0], ("rm", "--force", "--volumes", identifier))

    def test_wrong_manifest_stops_before_networked_probe(self):
        run, calls, identifier = self.fake(manifest="sha256:" + "9" * 64)
        with self.assertRaises(ValueError):
            candidate_container("controlled-image", MANIFEST, {"example": "1"}, "payload", run)
        self.assertFalse(any(a[0] == "start" for a, _ in calls))
        self.assertEqual(calls[-1][0], ("rm", "--force", "--volumes", identifier))

    def test_failed_probe_or_changed_status_cannot_produce_acceptance(self):
        for settings in ({"failed_start": True}, {"bad_report": True}):
            run, calls, identifier = self.fake(**settings)
            with self.assertRaises(ValueError):
                candidate_container("controlled-image", MANIFEST, {"example": "1"}, "payload", run)
            self.assertEqual(calls[-1][0], ("rm", "--force", "--volumes", identifier))

    def test_cleanup_failure_prevents_acceptance(self):
        run, calls, _ = self.fake(failed_cleanup=True)
        with self.assertRaises(ValueError):
            candidate_container("controlled-image", MANIFEST, {"example": "1"}, "payload", run)


if __name__ == "__main__":
    unittest.main()
