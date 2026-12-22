"""Focused rejection tests for local image policy and unsigned provenance checks."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest

from scripts.verify_image_provenance import OCIReader, AssuranceError, SOURCE, PROFILES, profile_inputs, verify_statement
from scripts.scan_os_image import assess_report

REVISION = "1" * 40
IMAGE = "sha256:" + "2" * 64
BASE = "sha256:" + "3" * 64
NOW = datetime(2026, 12, 21, 12, tzinfo=timezone.utc)


def statement():
    return {"_type": "https://in-toto.io/Statement/v1", "predicateType": "https://slsa.dev/provenance/v1",
            "subject": [{"digest": {"sha256": IMAGE[7:]}}],
            "predicate": {"buildDefinition": {"buildType": "https://github.com/moby/buildkit/blob/master/docs/attestations/slsa-definitions.md",
                "resolvedDependencies": [{"uri": "pkg:docker/python@3.12-slim", "digest": {"sha256": BASE[7:]}}]},
                "runDetails": {"metadata": {"buildkit_metadata": {"vcs": {"revision": REVISION, "source": SOURCE}}}}}}


def scan():
    return {"SchemaVersion": 2, "ArtifactType": "container_image", "Trivy": {"Version": "0.77.0"},
            "CreatedAt": NOW.isoformat(), "Metadata": {"ImageID": IMAGE, "OS": {"Family": "debian", "Name": "13"}},
            "Results": [{"Class": "os-pkgs", "Type": "debian", "Packages": [{"Name": "example"}], "Vulnerabilities": []}]}


class AssuranceTests(unittest.TestCase):
    def assess(self, report, database=None):
        return assess_report(report, database or {"UpdatedAt": NOW.isoformat()}, {"image_config_digest": IMAGE}, NOW)

    def test_expected_unsigned_statement(self):
        result = verify_statement(statement(), IMAGE, REVISION, BASE)
        self.assertFalse(result["builder_identity_authenticated"])
        self.assertEqual(result["signature_verification"], "not_performed")

    def test_canonical_source_without_git_suffix(self):
        value = statement()
        value["predicate"]["runDetails"]["metadata"]["buildkit_metadata"]["vcs"]["source"] = SOURCE.removesuffix(".git")
        self.assertEqual(verify_statement(value, IMAGE, REVISION, BASE)["declared_revision"], REVISION)

    def test_subject_mismatch(self):
        with self.assertRaises(AssuranceError):
            verify_statement(statement(), "sha256:" + "4" * 64, REVISION, BASE)

    def test_revision_mismatch(self):
        with self.assertRaises(AssuranceError):
            verify_statement(statement(), IMAGE, "5" * 40, BASE)

    def test_dirty_revision(self):
        value = statement()
        value["predicate"]["runDetails"]["metadata"]["buildkit_metadata"]["vcs"]["revision"] += "-dirty"
        with self.assertRaises(AssuranceError):
            verify_statement(value, IMAGE, REVISION, BASE)

    def test_base_mismatch(self):
        with self.assertRaises(AssuranceError):
            verify_statement(statement(), IMAGE, REVISION, "sha256:" + "6" * 64)

    def test_missing_os_packages(self):
        value = scan()
        value["Results"][0]["Packages"] = []
        with self.assertRaises(AssuranceError):
            self.assess(value)

    def test_wrong_scan_image(self):
        value = scan()
        value["Metadata"]["ImageID"] = "sha256:" + "0" * 64
        with self.assertRaises(AssuranceError):
            self.assess(value)

    def test_stale_database(self):
        with self.assertRaises(AssuranceError):
            self.assess(scan(), {"UpdatedAt": "2026-12-18T12:00:00+00:00"})

    def test_stale_scan(self):
        value = scan()
        value["CreatedAt"] = "2026-12-20T12:00:00+00:00"
        with self.assertRaises(AssuranceError):
            self.assess(value)

    def test_clean_local_policy_is_not_production_approval(self):
        result = self.assess(scan())
        self.assertTrue(result["local_os_policy_passed"])
        self.assertFalse(result["production_ready"])

    def test_high_and_unknown_without_fixes_still_block(self):
        for severity in ("HIGH", "CRITICAL", "UNKNOWN"):
            value = scan()
            value["Results"][0]["Vulnerabilities"] = [{"VulnerabilityID": "GENERATED-TEST", "PkgName": "example",
                "InstalledVersion": "1", "Severity": severity}]
            self.assertFalse(self.assess(value)["local_os_policy_passed"])


    def profile_root(self, root, sqlite_base=BASE, postgres_base="sha256:" + "7" * 64):
        for profile, paths in PROFILES.items():
            for name in paths:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("generated metadata")
            (root / paths[0]).write_text("FROM python:3.12-slim@" +
                (sqlite_base if profile == "sqlite" else postgres_base) + "\n")

    def test_profile_selection_uses_its_own_base(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.profile_root(root)
            default = profile_inputs("sqlite", root)
            postgres = profile_inputs("postgresql", root)
            self.assertEqual(default["expected_base"], BASE)
            self.assertEqual(postgres["expected_base"], "sha256:" + "7" * 64)
            self.assertNotEqual(default["input_sha256"], postgres["input_sha256"])
            with self.assertRaises(AssuranceError):
                verify_statement(statement(), IMAGE, REVISION, postgres["expected_base"])

    def test_profile_input_change_changes_binding(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.profile_root(root)
            before = profile_inputs("postgresql", root)
            (root / PROFILES["postgresql"][2]).write_text("changed generated lock")
            after = profile_inputs("postgresql", root)
            self.assertNotEqual(before["input_sha256"], after["input_sha256"])
            self.assertEqual(before["expected_base"], after["expected_base"])

    def test_profile_missing_or_unpinned_inputs_fail_closed(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.profile_root(root)
            dockerfile = root / "Dockerfile.postgres"
            for content in ("FROM python:3.12-slim@" + BASE + "\n  from python:latest\n", "FROM python:latest\n", "FROM python:3.12-slim@" + BASE + "\nFROM python:3.12-slim@" + BASE + "\n"):
                dockerfile.write_text(content)
                with self.assertRaises(AssuranceError):
                    profile_inputs("postgresql", root)
            self.profile_root(root)
            (root / PROFILES["postgresql"][3]).unlink()
            with self.assertRaises(AssuranceError):
                profile_inputs("postgresql", root)


    def test_same_base_cannot_substitute_another_dockerfile_profile(self):
        value = statement()
        definition = value["predicate"]["buildDefinition"]
        definition["externalParameters"] = {"configSource": {"path": "Dockerfile"}}
        with self.assertRaises(AssuranceError):
            verify_statement(value, IMAGE, REVISION, BASE, expected_dockerfile="Dockerfile.postgres")
        definition["externalParameters"]["configSource"]["path"] = "Dockerfile.postgres"
        result = verify_statement(value, IMAGE, REVISION, BASE, expected_dockerfile="Dockerfile.postgres")
        self.assertEqual(result["declared_dockerfile"], "Dockerfile.postgres")
        del definition["externalParameters"]
        with self.assertRaises(AssuranceError):
            verify_statement(value, IMAGE, REVISION, BASE, expected_dockerfile="Dockerfile.postgres")

    def test_unknown_profile_rejected(self):
        with self.assertRaises(AssuranceError):
            profile_inputs("../Dockerfile")

    def test_changed_blob_bytes_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            archive = Path(temporary) / "generated.tar"
            with tarfile.open(archive, "w") as tar:
                member = tarfile.TarInfo("blobs/sha256/" + "0" * 64)
                member.size = 3
                tar.addfile(member, io.BytesIO(b"abc"))
            reader = OCIReader(archive)
            try:
                with self.assertRaises(AssuranceError):
                    reader.blob({"digest": "sha256:" + "0" * 64, "size": 3}, metadata=False)
            finally:
                reader.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromTestCase(AssuranceTests))
    record = {"classification": "generated_assurance_rule_tests", "tests": result.testsRun,
              "failures": len(result.failures), "errors": len(result.errors), "passed": result.wasSuccessful(),
              "production_ready": False}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8", newline="\n")
    if not result.wasSuccessful():
        raise SystemExit(1)


if __name__ == "__main__":
    main()
