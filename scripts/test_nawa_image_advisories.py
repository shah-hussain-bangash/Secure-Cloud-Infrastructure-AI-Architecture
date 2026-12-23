"""Generated artifact/advisory rejection tests; no private images or vulnerability reproduction."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory
import unittest

from scripts.scan_nawa_images import archive_binding, assess, public_record, scan_targets
from scripts.verify_image_provenance import AssuranceError

NOW = datetime(2026, 12, 22, 10, tzinfo=timezone.utc)
IMAGE = "sha256:" + "a" * 64


def report():
    return {"SchemaVersion": 2, "ArtifactType": "container_image", "CreatedAt": NOW.isoformat(),
            "Trivy": {"Version": "0.77.0"}, "Metadata": {"ImageID": IMAGE, "OS": {"Family": "debian", "Name": "13"}},
            "Results": [{"Class": "os-pkgs", "Type": "debian", "Packages": [{"Name": "fixture"}]},
                        {"Class": "lang-pkgs", "Type": "python-pkg", "Packages": [{"Name": "fixture-python"}]}]}


class NawaAdvisoryTests(unittest.TestCase):
    def assess(self, value, database=None):
        return assess(value, database or {"UpdatedAt": NOW.isoformat()}, IMAGE, "api", NOW)

    def test_clean_detected_inventory_does_not_grant_production_approval(self):
        value = self.assess(report())
        self.assertTrue(value["local_advisory_policy_passed"])
        self.assertFalse(value["production_ready"])

    def test_wrong_image_scanner_schema_or_os_rejected(self):
        for field in ("image", "scanner", "schema", "os"):
            value = report()
            if field == "image":
                value["Metadata"]["ImageID"] = "sha256:" + "b" * 64
            elif field == "scanner":
                value["Trivy"]["Version"] = "other"
            elif field == "schema":
                value["ArtifactType"] = "filesystem"
            else:
                value["Metadata"]["OS"]["Family"] = "alpine"
            with self.assertRaises(AssuranceError):
                self.assess(value)

    def test_missing_os_or_python_inventory_rejected(self):
        for index in (0, 1):
            value = report()
            value["Results"][index]["Packages"] = []
            with self.assertRaises(AssuranceError):
                self.assess(value)

    def test_stale_future_or_naive_inputs_rejected(self):
        for stamp in ("2026-12-19T10:00:00+00:00", "2026-12-23T10:00:00+00:00", "2026-12-22T10:00:00"):
            with self.assertRaises(AssuranceError):
                self.assess(report(), {"UpdatedAt": stamp})
            value = report()
            value["CreatedAt"] = stamp
            with self.assertRaises(AssuranceError):
                self.assess(value)

    def test_unfixed_high_critical_unknown_block_across_package_classes(self):
        for index in (0, 1):
            for severity in ("HIGH", "CRITICAL", "UNKNOWN"):
                value = report()
                value["Results"][index]["Vulnerabilities"] = [{"VulnerabilityID": "GENERATED-TEST",
                    "PkgName": "fixture", "InstalledVersion": "1", "Severity": severity, "Target": "private-path",
                    "Description": "not exported", "DataSource": {"URL": "not exported"}}]
                result = self.assess(value)
                self.assertFalse(result["local_advisory_policy_passed"])
                self.assertEqual(result["blocking_matches"], 1)
                self.assertNotIn("private-path", json.dumps(result))
                self.assertNotIn("not exported", json.dumps(result))

    def test_unknown_or_incomplete_findings_fail_closed(self):
        for row in ({"Severity": "HIGH"}, {"VulnerabilityID": "GENERATED-TEST", "PkgName": "fixture",
                                         "InstalledVersion": "1", "Severity": "new-schema"}):
            value = report()
            value["Results"][0]["Vulnerabilities"] = [row]
            with self.assertRaises(AssuranceError):
                self.assess(value)

    def test_alpine_and_eol_gate(self):
        value = report()
        value["Metadata"]["OS"] = {"Family": "alpine", "Name": "3", "EOSL": True}
        value["Results"] = [{"Class": "os-pkgs", "Type": "alpine", "Packages": [{"Name": "fixture"}]}]
        result = assess(value, {"UpdatedAt": NOW.isoformat()}, IMAGE, "web", NOW)
        self.assertFalse(result["local_advisory_policy_passed"])

    def archive(self, path, changed_config=False, changed_layer=False):
        layer = b"generated regular layer"
        digest = "sha256:" + hashlib.sha256(layer).hexdigest()
        config = json.dumps({"rootfs": {"diff_ids": [digest]}}).encode()
        identity = "sha256:" + hashlib.sha256(config).hexdigest()
        files = {"manifest.json": json.dumps([{"Config": "config.json", "Layers": ["layer.tar"]}]).encode(),
                 "config.json": config + (b" " if changed_config else b""),
                 "layer.tar": layer + (b"changed" if changed_layer else b"")}
        with tarfile.open(path, "w") as archive:
            for name, content in files.items():
                item = tarfile.TarInfo(name)
                item.size = len(content)
                archive.addfile(item, io.BytesIO(content))
        return identity, [digest]

    def test_export_config_and_layer_binding_without_builder_trust(self):
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / "generated.tar"
            identity, layers = self.archive(path)
            result = archive_binding(path, identity, layers)
            self.assertTrue(result["config_and_layer_bytes_match_tested_image"])
            self.assertFalse(result["builder_identity_authenticated"])

    def test_changed_config_layer_or_expected_inventory_rejected(self):
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / "generated.tar"
            for config, layer in ((True, False), (False, True)):
                identity, layers = self.archive(path, config, layer)
                with self.assertRaises(AssuranceError):
                    archive_binding(path, identity, layers)
            identity, layers = self.archive(path)
            with self.assertRaises(AssuranceError):
                archive_binding(path, identity, ["sha256:" + "0" * 64])


    def test_containerd_index_binds_selected_manifest_config_and_layers(self):
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / "generated.tar"
            identity, layers = self.archive(path)
            with tarfile.open(path) as archive:
                files = {item.name: archive.extractfile(item).read() for item in archive.getmembers()}
            def descriptor(value, media):
                content = json.dumps(value).encode()
                digest = "sha256:" + hashlib.sha256(content).hexdigest()
                files["blobs/sha256/" + digest[7:]] = content
                return {"digest": digest, "size": len(content), "mediaType": media}
            manifest = descriptor({"config": {"digest": identity}, "layers": [{"digest": layers[0]}]},
                                  "application/vnd.oci.image.manifest.v1+json")
            manifest["platform"] = {"os": "linux", "architecture": "amd64"}
            index = descriptor({"manifests": [manifest]}, "application/vnd.oci.image.index.v1+json")
            files["index.json"] = json.dumps({"manifests": [index]}).encode()
            with tarfile.open(path, "w") as archive:
                for name, content in files.items():
                    item = tarfile.TarInfo(name)
                    item.size = len(content)
                    archive.addfile(item, io.BytesIO(content))
            result = archive_binding(path, index["digest"], layers)
            self.assertEqual(result["image_config_digest"], identity)
            self.assertEqual(result["image_manifest_digest"], manifest["digest"])
            self.assertEqual(result["tested_engine_image_id"], index["digest"])
            with self.assertRaises(AssuranceError):
                archive_binding(path, "sha256:" + "0" * 64, layers)


    def publication(self):
        value = report()
        value["Results"][0]["Vulnerabilities"] = [
            {"VulnerabilityID": "GENERATED-HIGH", "PkgName": "fixture", "InstalledVersion": "1", "Severity": "HIGH"},
            {"VulnerabilityID": "GENERATED-LOW", "PkgName": "fixture", "InstalledVersion": "1", "Severity": "LOW"}]
        image = self.assess(value)
        return {"scan_execution_passed": True, "local_advisory_policy_passed": False, "images": {role: deepcopy(image) for role in ("api", "web", "worker", "db")}}

    def test_publication_preserves_all_blocking_role_matches_and_counts(self):
        original = self.publication()
        result = public_record(original)
        self.assertEqual(len(result["blocking_findings"]), 1)
        self.assertEqual(result["blocking_findings"][0]["roles"], ["api", "web", "worker", "db"])
        self.assertEqual(result["images"]["api"]["severity_counts"]["LOW"], 1)
        self.assertIn("findings", original["images"]["api"])
        self.assertNotIn("findings", result["images"]["api"])

    def test_incomplete_review_or_changed_publication_counts_are_rejected(self):
        for field in ("incomplete", "counts", "blockers", "policy"):
            value = self.publication()
            if field == "incomplete":
                value["scan_execution_passed"] = False
            elif field == "counts":
                value["images"]["api"]["severity_counts"]["LOW"] = 0
            elif field == "blockers":
                value["images"]["api"]["blocking_matches"] = 0
            else:
                value["local_advisory_policy_passed"] = True
            with self.assertRaises(AssuranceError):
                public_record(value)


    def test_committed_evidence_checksum_runtime_ids_and_all_blocking_roles(self):
        root = Path(__file__).resolve().parents[1]
        record = json.loads((root / "evidence/nawa-image-advisories-20261222.json").read_text())
        runtime = json.loads((root / "evidence/nawa-actual-overlay-recovery-20261222.json").read_text())
        content = (root / "evidence" / record["blocking_findings_file"]["name"]).read_bytes()
        self.assertEqual(hashlib.sha256(content).hexdigest(), record["blocking_findings_file"]["sha256"])
        rows = [json.loads(row) for row in content.splitlines()]
        self.assertEqual(len(rows), record["blocking_findings_file"]["rows"])
        self.assertEqual(record["source_revision"], runtime["source_revision"])
        for role, item in record["images"].items():
            self.assertEqual(item["artifact_binding"]["tested_engine_image_id"], runtime["images"][role]["image_id"])
            matches = [row for row in rows if role in row["roles"]]
            self.assertEqual(len(matches), item["blocking_matches"])
            for severity in ("HIGH", "CRITICAL", "UNKNOWN"):
                self.assertEqual(sum(row["severity"] == severity for row in matches), item["severity_counts"][severity])
        self.assertTrue(record["scan_execution_passed"])
        self.assertFalse(record["local_advisory_policy_passed"])
        self.assertFalse(record["production_ready"])


    def test_comparison_preserves_reused_worker_revision_and_exact_web_ids(self):
        receipt = {"source_revision": "a" * 40, "infrastructure_revision": "b" * 40,
                   "images": {role: {"image_id": "sha256:" + str(i) * 64}
                              for i, role in enumerate(("api", "web", "worker", "db"), 1)},
                   "candidate": {"baseline_runtime_revision": "c" * 40,
                                 "baseline_web_image_id": "sha256:" + "5" * 64}}
        rows = {row[0]: row for row in scan_targets(receipt, True)}
        self.assertEqual(set(rows), {"api", "web", "worker", "db", "baseline_web"})
        self.assertEqual(rows["api"][3], "a" * 40)
        self.assertEqual(rows["web"][3], "b" * 40)
        self.assertEqual(rows["worker"][3], "c" * 40)
        self.assertEqual(rows["baseline_web"][1:4], ("web", "sha256:" + "5" * 64, "c" * 40))
        self.assertIsNone(rows["db"][3])

    def test_baseline_comparison_rejects_a_non_candidate_receipt(self):
        with self.assertRaises(AssuranceError):
            scan_targets({}, True)


    def test_web_refresh_evidence_preserves_unchanged_roles_and_red_global_gate(self):
        root = Path(__file__).resolve().parents[1] / "evidence"
        runtime = json.loads((root / "nawa-web-refresh-runtime-20261223.json").read_text())
        scan = json.loads((root / "nawa-web-refresh-advisories-20261223.json").read_text())
        original = json.loads((root / "nawa-actual-overlay-recovery-20261222.json").read_text())
        self.assertTrue(runtime["passed"])
        self.assertEqual(hashlib.sha256(json.dumps(runtime,sort_keys=True,separators=(",", ":")).encode()).hexdigest(),scan["runtime_receipt_canonical_json_sha256"])
        self.assertTrue(runtime["checks"]["web_payload_and_proxy_configuration_unchanged"])
        for role in ("api", "worker", "db"):
            self.assertEqual(runtime["images"][role]["image_id"], original["images"][role]["image_id"])
        self.assertTrue(scan["web_comparison"]["same_unchanged_database"])
        self.assertEqual(scan["web_comparison"]["baseline_blocking_matches"], scan["baseline_web_comparison"]["blocking_matches"])
        self.assertEqual(scan["web_comparison"]["candidate_blocking_matches"], 0)
        self.assertTrue(scan["images"]["web"]["local_advisory_policy_passed"])
        self.assertFalse(scan["local_advisory_policy_passed"])
        content=(root / scan["blocking_findings_file"]["name"]).read_bytes()
        self.assertEqual(hashlib.sha256(content).hexdigest(),scan["blocking_findings_file"]["sha256"])
        rows=[json.loads(row) for row in content.splitlines()]
        for role,item in scan["images"].items():
            self.assertEqual(sum(role in row["roles"] for row in rows),item["blocking_matches"])


    def test_app_comparison_uses_each_original_and_candidate_build_source(self):
        public="https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture"
        private="https://github.com/shah-hussain-bangash/nawa-document-intelligence"
        receipt={"source_revision":"a"*40,"infrastructure_revision":"b"*40,
                 "images":{role:{"image_id":"sha256:"+str(i)*64} for i,role in enumerate(("api","web","worker","db"),1)},
                 "image_build_sources":{"api":{"revision":"b"*40,"repository":public},"worker":{"revision":"b"*40,"repository":public},
                    "web":{"revision":"c"*40,"repository":public},"db":None},
                 "candidate":{"baseline_runtime_revision":"c"*40,
                    "baseline_images":{"api":{"image_id":"sha256:"+"5"*64},"worker":{"image_id":"sha256:"+"6"*64}},
                    "baseline_image_build_sources":{"api":{"revision":"a"*40,"repository":private},
                                                   "worker":{"revision":"d"*40,"repository":public}}}}
        rows={row[0]:row for row in scan_targets(receipt,False,True)}
        self.assertEqual(len(rows),6)
        self.assertEqual(rows["api"][3:5],("b"*40,public))
        self.assertEqual(rows["baseline_api"][3:5],("a"*40,private))
        self.assertEqual(rows["worker"][3],"b"*40)
        self.assertEqual(rows["baseline_worker"][3],"d"*40)
        self.assertEqual(rows["web"][3],"c"*40)


    def test_python_patch_receipt_and_all_remaining_blocker_bindings(self):
        root=Path(__file__).resolve().parents[1]/"evidence"
        runtime=json.loads((root/"nawa-python-patch-runtime-20261223.json").read_text())
        scan=json.loads((root/"nawa-python-patch-advisories-20261223.json").read_text())
        previous=json.loads((root/"nawa-web-refresh-runtime-20261223.json").read_text())
        self.assertEqual(hashlib.sha256(json.dumps(runtime,sort_keys=True,separators=(",",":")).encode()).hexdigest(),
                         scan["runtime_receipt_canonical_json_sha256"])
        self.assertTrue(runtime["passed"])
        for role in ("web","db"):
            self.assertEqual(runtime["images"][role]["image_id"],previous["images"][role]["image_id"])
        for role in ("api","worker"):
            patch=runtime["candidate"]["python_patch"][role]
            self.assertTrue(patch["other_distribution_versions_unchanged"])
            self.assertTrue(patch["pip_dependency_check_passed"])
            self.assertEqual(patch["changed_distribution"]["to"],"2.15.1")
            comparison=scan["app_comparison"]["roles"][role]
            self.assertLess(comparison["candidate_blocking_matches"],comparison["baseline_blocking_matches"])
        self.assertTrue(scan["app_comparison"]["same_unchanged_database"])
        self.assertFalse(scan["operator_release_metadata"]["owning_source_pin_alignment_completed"])
        self.assertFalse(scan["local_advisory_policy_passed"])
        content=(root/scan["blocking_findings_file"]["name"]).read_bytes()
        self.assertEqual(hashlib.sha256(content).hexdigest(),scan["blocking_findings_file"]["sha256"])
        rows=[json.loads(row) for row in content.splitlines()]
        for role,item in scan["images"].items():
            self.assertEqual(sum(role in row["roles"] for row in rows),item["blocking_matches"])


    def test_native_source_alignment_receipt_and_complete_blocker_binding(self):
        root = Path(__file__).resolve().parents[1]
        runtime = json.loads((root / "evidence/nawa-native-alignment-runtime-20261223.json").read_text())
        scan = json.loads((root / "evidence/nawa-native-alignment-advisories-20261223.json").read_text())
        contract = json.loads((root / "workloads/nawa/contract.json").read_text())
        digest = hashlib.sha256(json.dumps(runtime, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        self.assertEqual(digest, scan["runtime_receipt_canonical_json_sha256"])
        self.assertEqual(runtime["source_revision"], contract["source"]["revision"])
        self.assertEqual(runtime["source_file_blobs"], {f["path"]: f["git_blob_sha"] for f in contract["source"]["files"]})
        self.assertTrue(runtime["passed"] and all(runtime["checks"].values()))
        self.assertTrue(runtime["source_dependency_alignment"]["only_pyjwt_pin_and_artifact_hashes_changed"])
        self.assertEqual(runtime["image_build_sources"]["api"]["revision"], runtime["source_revision"])
        self.assertEqual(runtime["image_build_sources"]["worker"]["revision"], runtime["infrastructure_revision"])
        for role in ("web", "db"):
            self.assertEqual(runtime["images"][role]["image_id"], runtime["candidate"]["baseline_images"][role]["image_id"])
        for role in ("api", "worker"):
            self.assertTrue(runtime["candidate"]["python_patch"][role]["pip_dependency_check_passed"])
            self.assertTrue(runtime["candidate"]["python_patch"][role]["other_distribution_versions_unchanged"])
        self.assertTrue(scan["scan_execution_passed"] and scan["app_comparison"]["same_unchanged_database"])
        self.assertFalse(scan["local_advisory_policy_passed"] or scan["production_ready"])
        content = (root / "evidence" / scan["blocking_findings_file"]["name"]).read_bytes()
        self.assertEqual(hashlib.sha256(content).hexdigest(), scan["blocking_findings_file"]["sha256"])
        rows = [json.loads(line) for line in content.splitlines()]
        for role, item in scan["images"].items():
            self.assertEqual(sum(role in row["roles"] for row in rows), item["blocking_matches"])
            for severity in ("HIGH", "CRITICAL", "UNKNOWN"):
                self.assertEqual(sum(role in row["roles"] and row["severity"] == severity for row in rows), item["severity_counts"][severity])


if __name__ == "__main__":
    unittest.main()
