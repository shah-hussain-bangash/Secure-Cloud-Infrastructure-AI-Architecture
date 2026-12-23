import copy
import unittest
from scripts.build_nawa_database_helper import safe_member
from scripts.verify_nawa_database_patch import package_versions, validate_patch, PACKAGES, owned_volume
from scripts.verify_nawa_source_build import reuse_images
from scripts.scan_nawa_images import scan_targets


class DatabasePatchTests(unittest.TestCase):
    def fixture(self):
        before = {"gosu_sha256": "b1892636c281590f34bc63c1118f058cd9de66c4ea463772e3909672d8b302ac",
                  "postgres_version": "postgres (PostgreSQL) 17.12", "local_manifest": "engine and entrypoint",
                  "gosu_version": "1.20 (go1.24.6 on linux/amd64; gc)",
                  "packages": {**PACKAGES, "unchanged": "1"}}
        after = copy.deepcopy(before)
        after.update(gosu_sha256="a" * 64, gosu_version="1.20 (go1.27.5 on linux/amd64; gc)")
        build = {"source_revision": "29b939aa5bd4dc588af765b8248f6e39150d2565",
                 "go_version": "go1.27.5", "gosu_version": "1.20", "repeat_build_equal": True,
                 "upstream_source_clean": True, "module_checksums_verified": True, "cgo_enabled": False,
                 "target": "linux/amd64", "artifact_sha256": "a" * 64}
        return before, after, build

    def test_bounded_same_engine_candidate(self):
        self.assertTrue(validate_patch(*self.fixture())["only_selected_packages_and_gosu_changed"])

    def test_unreviewed_engine_helper_or_package_change_rejected(self):
        for field in ("engine", "entrypoint", "other", "missing", "artifact", "toolchain", "source", "fix"):
            before, after, build = self.fixture()
            if field == "engine": after["postgres_version"] = "postgres (PostgreSQL) 18.1"
            elif field == "entrypoint": after["local_manifest"] = "changed"
            elif field == "other": after["packages"]["unchanged"] = "2"
            elif field == "missing": after["packages"].pop("unchanged")
            elif field == "artifact": after["gosu_sha256"] = "b" * 64
            elif field == "toolchain": build["go_version"] = "other"
            elif field == "source": build["source_revision"] = "b" * 40
            else: after["packages"]["busybox"] = "old"
            with self.subTest(field=field), self.assertRaises(RuntimeError):
                validate_patch(before, after, build)

    def test_apk_inventory_parses_hyphenated_names_and_rejects_duplicates(self):
        self.assertEqual(package_versions("busybox-binsh-1.38.0-r12\nlibx11-1.8-r0"),
                         {"busybox-binsh": "1.38.0-r12", "libx11": "1.8-r0"})
        for text in ("", "invalid", "busybox-1\nbusybox-2"):
            with self.assertRaises(RuntimeError):
                package_versions(text)

    def test_sdk_paths_stay_inside_expected_go_directory(self):
        self.assertEqual(safe_member("go/bin/go.exe"), "go/bin/go.exe")
        for name in ("../go", "/go/bin", "go/../escape", "C:/go/bin", "other/bin"):
            with self.assertRaises(RuntimeError):
                safe_member(name)


    def test_restore_cannot_delete_a_foreign_or_bind_volume(self):
        mounts = [{"Destination": "/var/lib/postgresql/data", "Type": "volume", "Name": "owned"}]
        metadata = {"Name": "owned", "Labels": {"com.docker.compose.project": "lab"}}
        self.assertEqual(owned_volume(mounts, metadata, "lab"), "owned")
        for mount, meta in (([], metadata), ([{**mounts[0], "Type": "bind"}], metadata),
                            (mounts, {**metadata, "Name": "foreign"}), (mounts, {**metadata, "Labels": {}})):
            with self.assertRaises(RuntimeError):
                owned_volume(mount, meta, "lab")

    def test_database_candidate_keeps_application_images_and_tracks_each_source(self):
        images = {role: {"image_id": "sha256:" + str(i) * 64} for i, role in enumerate(("api", "web", "worker", "db"), 1)}
        public = "https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture"
        receipt = {"passed": True, "hosting_overlays_exercised": True, "source_revision": "a" * 40,
                   "infrastructure_revision": "b" * 40, "checks": {"complete": True}, "images": images}
        selected = reuse_images(receipt, "a" * 40, db_candidate="sha256:" + "5" * 64)
        for role in ("api", "web", "worker"):
            self.assertEqual(selected[role], images[role])
        receipt.update(images=selected, image_build_sources={"db": {"revision": "c" * 40, "repository": public}},
                       candidate={"baseline_images": images, "baseline_image_build_sources": {"db": None}})
        # Other role mappings are explicit because a partial map must not invent declarations.
        receipt["image_build_sources"].update({role: {"revision": "b" * 40, "repository": public} for role in ("api", "web", "worker")})
        receipt["candidate"]["baseline_runtime_revision"] = "b" * 40
        rows = {row[0]: row for row in scan_targets(receipt, include_database_baseline=True)}
        self.assertEqual(rows["db"][3:], ("c" * 40, public))
        self.assertEqual(rows["baseline_db"][2:], (images["db"]["image_id"], None, None))

    def test_published_hosted_receipts_bind_source_binary_and_complete_advisory_counts(self):
        import json
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        record = json.loads((root / "evidence/nawa-database-candidate-hosted-20261223.json").read_text())
        linux = json.loads((root / "evidence/nawa-gosu-linux-build-20261223.json").read_text())
        windows = json.loads((root / "evidence/nawa-gosu-windows-build-20261223.json").read_text())
        inputs = json.loads((root / "workloads/nawa/database-build-inputs.json").read_text())
        self.assertTrue(record["passed"] and all(record["checks"].values()))
        self.assertFalse(record["actual_private_nawa_workload_exercised"] or record["production_ready"] or record["deployment_authorized"])
        self.assertEqual(record["infrastructure_revision"], linux["infrastructure_revision"])
        for build in (linux, windows):
            self.assertEqual(build["artifact_sha256"], record["candidate"]["gosu_sha256"])
            self.assertEqual(build["source_revision"], inputs["gosu"]["revision"])
            self.assertEqual(build["go_version"], inputs["go"]["version"])
            self.assertTrue(build["repeat_build_equal"] and build["upstream_source_clean"] and build["module_checksums_verified"])
        self.assertTrue(record["recovery"]["source_database_volume_removed"] and record["recovery"]["empty_target_verified"])
        self.assertTrue(record["recovery"]["all_table_and_sequence_state_equal"])
        for item in record["images"].values():
            rows = item["blocking_findings"]
            self.assertEqual(len(rows), item["blocking_matches"])
            for severity in ("HIGH", "CRITICAL", "UNKNOWN"):
                self.assertEqual(sum(row["severity"] == severity for row in rows), item["severity_counts"][severity])
            self.assertTrue(item["artifact_binding"]["config_and_layer_bytes_match_tested_image"])
        self.assertEqual(record["images"]["candidate"]["blocking_matches"], 0)
        self.assertFalse(record["images"]["candidate"]["production_ready"])


if __name__ == "__main__":
    unittest.main()
