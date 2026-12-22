"""Regression tests for verified loaded-image binding and owned resource lifecycle."""
from copy import deepcopy
import json
import subprocess
import unittest

from scripts.verify_container import bind_loaded_image, create_owned_volume, cleanup_owned, require_container_manifest
from scripts.verify_image_provenance import SOURCE

REVISION = "a" * 40
IMAGE = "sha256:" + "1" * 64
MANIFEST = "sha256:" + "2" * 64
CONFIG = "sha256:" + "3" * 64
OWNED = "b" * 64
VOLUME = "securecloud-package-" + "c" * 12 + "-data"


class BindingTests(unittest.TestCase):
    def provenance(self):
        return {"classification": "local_unsigned_oci_provenance_check", "local_structure_and_content_match": True,
                "image_manifest_digest": MANIFEST, "image_config_digest": CONFIG,
                "build_inputs": {"profile": "sqlite"},
                "provenance": {"declared_revision": REVISION, "declared_source": SOURCE, "declared_dockerfile": "Dockerfile"}}

    def runner(self, descriptor=None, cleanup_failure=False):
        calls = []
        def run(*args, **kwargs):
            calls.append(args)
            if args[:2] == ("image", "inspect"):
                return json.dumps([{"Id": IMAGE}])
            if args[0] == "create":
                return OWNED
            if args[0] == "rm":
                if cleanup_failure:
                    raise RuntimeError("controlled cleanup failure")
                return OWNED
            return json.dumps(descriptor if descriptor is not None else
                              {"mediaType": "application/vnd.oci.image.manifest.v1+json", "digest": MANIFEST})
        return run, calls

    def test_tag_resolves_once_to_immutable_id_before_any_execution(self):
        run, calls = self.runner()
        result = bind_loaded_image("reviewed-tag", self.provenance(), REVISION, run)
        self.assertEqual(result["execution_image_id"], IMAGE)
        self.assertEqual(result["image_manifest_digest"], MANIFEST)
        self.assertEqual(result["image_config_digest"], CONFIG)
        self.assertFalse(result["builder_identity_authenticated"])
        create = next(c for c in calls if c[0] == "create")
        self.assertIn(IMAGE, create)
        self.assertNotIn("reviewed-tag", create)
        self.assertFalse(any(c[0] in {"run", "start"} for c in calls))
        self.assertEqual(calls[-1], ("rm", "--force", "--volumes", OWNED))

    def test_wrong_source_profile_or_revision_stops_before_docker(self):
        for section, key, value in [("provenance", "declared_revision", "f" * 40),
                                   ("provenance", "declared_source", "https://other.invalid/repo"),
                                   ("provenance", "declared_dockerfile", "Dockerfile.postgres"),
                                   ("build_inputs", "profile", "postgresql")]:
            p = self.provenance()
            p[section][key] = value
            run, calls = self.runner()
            with self.assertRaises(ValueError):
                bind_loaded_image("tag", p, REVISION, run)
            self.assertEqual(calls, [])

    def test_wrong_manifest_still_removes_only_owned_stopped_container(self):
        run, calls = self.runner({"mediaType": "application/vnd.oci.image.manifest.v1+json", "digest": CONFIG})
        with self.assertRaises(ValueError):
            bind_loaded_image("tag", self.provenance(), REVISION, run)
        self.assertEqual(calls[-1], ("rm", "--force", "--volumes", OWNED))
        self.assertFalse(any(c[0] in {"run", "start"} for c in calls))

    def test_binding_cleanup_failure_prevents_acceptance(self):
        run, _ = self.runner(cleanup_failure=True)
        with self.assertRaises(RuntimeError):
            bind_loaded_image("tag", self.provenance(), REVISION, run)

    def test_missing_or_wrong_descriptor_does_not_fall_back_to_tag(self):
        for descriptor in ({}, {"mediaType": "other", "digest": MANIFEST}):
            run, _ = self.runner(descriptor)
            with self.assertRaises(ValueError):
                require_container_manifest(OWNED, MANIFEST, run)


class CleanupTests(unittest.TestCase):
    def test_absent_volume_is_created_and_existing_volume_is_preserved(self):
        for existing in ([], [{"Name": VOLUME}]):
            calls = []
            def run(*args, **kwargs):
                calls.append(args)
                return json.dumps(existing) if args[1] == "inspect" else VOLUME
            if existing:
                with self.assertRaises(ValueError):
                    create_owned_volume(VOLUME, run)
                self.assertEqual(calls, [("volume", "inspect", VOLUME)])
            else:
                create_owned_volume(VOLUME, run)
                self.assertEqual(calls[-1], ("volume", "create", VOLUME))

    def test_cleanup_failure_is_reported_and_other_owned_resource_attempted(self):
        for failure in ("rm", "volume"):
            calls = []
            def run(*args):
                calls.append(args)
                if args[0] == failure:
                    raise RuntimeError("controlled cleanup failure")
                return "removed"
            self.assertFalse(cleanup_owned(OWNED, VOLUME, run))
            self.assertEqual(calls, [("rm", "--force", OWNED), ("volume", "rm", VOLUME)])

    def test_never_created_resources_are_not_removed(self):
        calls = []
        self.assertTrue(cleanup_owned(None, None, lambda *a: calls.append(a)))
        self.assertEqual(calls, [])

    def test_unvalidated_identifiers_cannot_trigger_cleanup(self):
        calls = []
        for container, volume in (("unowned", None), (None, "unrelated-volume")):
            with self.assertRaises(ValueError):
                cleanup_owned(container, volume, lambda *a: calls.append(a))
        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()
