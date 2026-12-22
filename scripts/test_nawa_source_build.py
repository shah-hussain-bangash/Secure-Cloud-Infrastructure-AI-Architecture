"""Source selection and runtime identity checks; no private source or business logic."""
import unittest
from scripts.verify_nawa_source_build import selection, check_images, choose_subnet, overlay_lineage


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


if __name__ == "__main__":
    unittest.main()
