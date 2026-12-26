"""Manifest drift acceptance, descriptor binding and rejection regressions."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.inspect_python_base import (CONFIG_TYPES, INDEX_TYPES, MANIFEST_TYPES,
    REPOSITORY, TAG, checked_bytes, decode, inspect, manifest_identity, pinned_bases, sha)


def encoded(value):
    return json.dumps(value, separators=(",", ":")).encode()


class PythonBaseTests(unittest.TestCase):
    def manifest(self, character="a"):
        return {"schemaVersion": 2, "mediaType": sorted(MANIFEST_TYPES)[0],
            "config": {"mediaType": sorted(CONFIG_TYPES)[0], "digest": "sha256:"+character*64},
            "layers": [{"digest": "sha256:"+"b"*64}]}

    def fixture(self, *, changed=False, mutate_index=None):
        previous = encoded(self.manifest())
        current = encoded(self.manifest("c") if changed else self.manifest())
        descriptor = {"mediaType": sorted(MANIFEST_TYPES)[0], "digest": sha(current), "size": len(current),
                      "platform": {"os": "linux", "architecture": "amd64"}}
        index = {"schemaVersion": 2, "mediaType": sorted(INDEX_TYPES)[0], "manifests": [descriptor]}
        if mutate_index: mutate_index(index)
        raw_index = encoded(index)
        content = {sha(raw_index): raw_index, sha(current): current, sha(previous): previous}
        calls = []
        def read(reference, raw):
            calls.append((reference, raw))
            if reference == TAG and not raw:
                return ("Name: " + TAG + "\nDigest: " + sha(raw_index) + "\n").encode()
            self.assertTrue(reference.startswith(REPOSITORY+"@"))
            return content[reference.split("@", 1)[1]] + b"\n"
        return sha(previous), sha(raw_index), read, calls

    def test_index_change_alone_is_not_a_platform_image_change(self):
        pinned, root, read, calls = self.fixture()
        record = inspect({"Dockerfile": pinned, "Dockerfile.postgres": pinned}, read)
        self.assertNotEqual(root, pinned)
        self.assertTrue(all(not row["platform_manifest_changed"] for row in record["profiles"].values()))
        self.assertFalse(record["package_updates_or_remediation_verified"])
        self.assertFalse(record["source_inputs_modified"])
        self.assertFalse(record["release_gate_changed"])
        self.assertFalse(record["deployment_authorized"])

    def test_changed_manifest_is_a_candidate_not_an_approved_update(self):
        pinned, _, read, _ = self.fixture(changed=True)
        record = inspect({"Dockerfile": pinned}, read)
        self.assertTrue(record["profiles"]["Dockerfile"]["platform_manifest_changed"])
        self.assertFalse(record["production_ready"])
        self.assertFalse(record["images_run"])
        self.assertFalse(record["image_layers_pulled"])

    def test_pinned_index_and_single_manifest_references_are_supported(self):
        _, root, read, _ = self.fixture()
        record = inspect({"Dockerfile": root}, read)
        self.assertFalse(record["profiles"]["Dockerfile"]["platform_manifest_changed"])

    def test_one_display_newline_requires_an_exact_digest_match(self):
        raw = encoded(self.manifest())
        self.assertEqual(checked_bytes(raw+b"\n", sha(raw)), raw)
        for changed in (raw+b" ", raw+b"\n\n", raw.replace(b"schemaVersion", b"wrongVersion")):
            with self.assertRaises(ValueError): checked_bytes(changed, sha(raw))

    def test_duplicate_missing_or_wrong_platforms_are_rejected(self):
        for change in (lambda x: x["manifests"].append(deepcopy(x["manifests"][0])),
                       lambda x: x["manifests"][0]["platform"].update(architecture="arm64"),
                       lambda x: x["manifests"][0]["platform"].update(variant="v3")):
            _, root, read, _ = self.fixture(mutate_index=change)
            with self.assertRaises(ValueError): manifest_identity(root, read)

    def test_descriptor_size_external_urls_and_digest_are_checked(self):
        for change in (lambda x: x["manifests"][0].update(size=1),
                       lambda x: x["manifests"][0].update(urls=["https://other.invalid"]),
                       lambda x: x["manifests"][0].update(digest="not-a-digest")):
            _, root, read, _ = self.fixture(mutate_index=change)
            with self.assertRaises(ValueError): manifest_identity(root, read)

    def test_duplicate_json_keys_and_nonfinite_numbers_are_rejected(self):
        for raw in (b'{"schemaVersion":2,"schemaVersion":1}', b'{"schemaVersion":2,"value":NaN}'):
            with self.assertRaises(ValueError): decode(raw)

    def test_multiple_or_absent_root_tag_digests_are_rejected(self):
        for raw in (b"no digest", ("Digest: sha256:"+"a"*64+"\nDigest: sha256:"+"b"*64+"\n").encode()):
            with self.assertRaises(ValueError): inspect({}, lambda ref, binary: raw)

    def test_only_single_pinned_python_from_lines_can_be_selected(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            base = "FROM python:3.12-slim@sha256:"+"a"*64+"\n"
            for name in ("Dockerfile", "Dockerfile.postgres"): (root/name).write_text(base)
            self.assertEqual(len(pinned_bases(root)), 2)
            for changed in (base+"FROM another:latest\n", "FROM python:3.12-slim\n", base.replace("python:", "other:")):
                (root/"Dockerfile").write_text(changed)
                with self.assertRaises(ValueError): pinned_bases(root)


if __name__ == "__main__":
    unittest.main()
