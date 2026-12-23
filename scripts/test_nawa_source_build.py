"""Source selection and runtime identity checks; no private source or business logic."""
import unittest
from scripts.verify_nawa_source_build import selection, check_images, choose_subnet, overlay_lineage, reuse_images, image_metadata, image_build_sources, verify_python_patch


class SourceBuildTests(unittest.TestCase):
    def setUp(self):
        self.contract = {"source": {"revision": "a" * 40,
                                   "files": [{"path": "private-file", "git_blob_sha": "b" * 40}]}}
        self.blobs = {"private-file": "b" * 40}

    def test_exact_clean_source_pin(self):
        self.assertTrue(selection(self.contract, "a" * 40, self.blobs, ""))

    def test_dirty_or_wrong_revision_is_rejected(self):
        for revision, dirty in (("c" * 40, ""), ("a" * 40, " M private-file")):
            with self.assertRaises(RuntimeError):
                selection(self.contract, revision, self.blobs, dirty)

    def test_missing_or_changed_file_pin_is_rejected(self):
        for blobs in ({}, {"private-file": "c" * 40}):
            with self.assertRaises(RuntimeError):
                selection(self.contract, "a" * 40, blobs, "")

    def test_subnet_avoids_existing_networks_and_routes(self):
        self.assertEqual(choose_subnet(["10.253.240.0/24", "0.0.0.0/0"]), "10.253.241.0/28")

    def test_no_available_private_subnet_fails_closed(self):
        with self.assertRaises(RuntimeError):
            choose_subnet(["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"])

    def test_overlay_contains_exact_upstream_layers_and_new_layer(self):
        self.assertTrue(overlay_lineage(["base", "app"], ["base", "app", "adapter"]))

    def test_unrelated_truncated_or_unchanged_overlay_is_rejected(self):
        for layers in (["other", "app", "adapter"], ["base"], ["base", "app"]):
            with self.assertRaises(RuntimeError):
                overlay_lineage(["base", "app"], layers)
        with self.assertRaises(RuntimeError):
            overlay_lineage([], ["adapter"])

    def test_default_docker_config_user_is_metadata_not_application_approval(self):
        result = image_metadata({"Id": "sha256:" + "a" * 64, "Config": {}, "Os": "linux", "Architecture": "amd64"})
        self.assertEqual(result["configured_user"], "")
        expected, services = self.images()
        services["web"]["uid"] = 0
        with self.assertRaises(RuntimeError):
            check_images(expected, services)

    def reuse_receipt(self):
        return {"passed": True, "hosting_overlays_exercised": True, "source_revision": "a" * 40,
                "checks": {"verified": True}, "images": {role: {"image_id": "sha256:" + str(i) * 64}
                    for i, role in enumerate(("api", "web", "worker", "db"), 1)}}

    def test_candidate_selection_changes_only_web_without_mutating_receipt(self):
        receipt = self.reuse_receipt()
        selected = reuse_images(receipt, "a" * 40, "sha256:" + "5" * 64)
        self.assertEqual(selected["web"]["image_id"], "sha256:" + "5" * 64)
        for role in ("api", "worker", "db"):
            self.assertEqual(selected[role], receipt["images"][role])
        self.assertNotEqual(selected["web"], receipt["images"]["web"])

    def test_candidate_rejects_mutable_id_wrong_source_or_failed_receipt(self):
        for field in ("image", "source", "failed", "checks"):
            receipt = self.reuse_receipt()
            reference = "sha256:" + "5" * 64
            if field == "image":
                reference = "candidate:latest"
            elif field == "source":
                receipt["source_revision"] = "b" * 40
            elif field == "failed":
                receipt["passed"] = False
            else:
                receipt["checks"] = {}
            with self.assertRaises(RuntimeError):
                reuse_images(receipt, "a" * 40, reference)

    def images(self):
        expected = {"api": "one", "worker": "one", "web": "two", "db": "three"}
        services = {role: {"image_id": value} for role, value in expected.items()}
        for role, uid in (("api", 10001), ("worker", 10001), ("web", 101)):
            services[role]["uid"] = uid
        return expected, services

    def test_actual_api_worker_shared_image_and_nonroot_roles(self):
        self.assertTrue(check_images(*self.images()))

    def test_wrong_image_root_identity_or_missing_service_is_rejected(self):
        for mutation in ("image", "root", "worker_uid", "missing"):
            expected, services = self.images()
            if mutation == "image":
                services["api"]["image_id"] = "unreviewed"
            elif mutation == "root":
                services["web"]["uid"] = 0
            elif mutation == "worker_uid":
                services["worker"]["uid"] = 10002
            else:
                del services["worker"]
            with self.assertRaises(RuntimeError):
                check_images(expected, services)


    def test_paired_python_candidates_preserve_web_db_and_declare_build_sources(self):
        receipt=self.reuse_receipt()
        receipt["infrastructure_revision"]="b"*40
        receipt["candidate"]={"baseline_runtime_revision":"c"*40}
        selected=reuse_images(receipt,"a"*40,None,"sha256:"+"5"*64,"sha256:"+"6"*64)
        self.assertEqual(selected["web"],receipt["images"]["web"])
        self.assertEqual(selected["db"],receipt["images"]["db"])
        self.assertEqual(image_build_sources(receipt)["worker"]["revision"],"c"*40)
        for kwargs in ({}, {"api_candidate":"sha256:"+"5"*64}):
            with self.assertRaises(RuntimeError):
                reuse_images(receipt,"a"*40,**kwargs)

    def patch_audits(self):
        before={"application_manifest_sha256":"a"*64,"application_file_count":4,
                "distributions":{"pyjwt":"2.13.0","unrelated":"1"},"valid_token_roundtrip":False}
        after={"application_manifest_sha256":"a"*64,"application_file_count":4,
               "distributions":{"pyjwt":"2.15.1","unrelated":"1"},"valid_token_roundtrip":True}
        return before,after

    def test_only_the_approved_distribution_may_change(self):
        self.assertTrue(verify_python_patch(*self.patch_audits())["other_distribution_versions_unchanged"])
        for field in ("application","other","version","functional"):
            before,after=self.patch_audits()
            if field=="application": after["application_manifest_sha256"]="b"*64
            elif field=="other": after["distributions"]["unrelated"]="2"
            elif field=="version": after["distributions"]["pyjwt"]="other"
            else: after["valid_token_roundtrip"]=False
            with self.assertRaises(RuntimeError):
                verify_python_patch(before,after)


if __name__ == "__main__":
    unittest.main()
