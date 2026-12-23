"""Regress the source/lock mismatch found during the image-only dependency trial."""
import unittest
from scripts.verify_nawa_dependency_alignment import PATHS, OLD_HASHES, NEW_HASHES, validate_transition, verify_baked_locks


class AlignmentTests(unittest.TestCase):
    def fixtures(self):
        before = {PATHS[0]: '[project]\ndependencies = ["PyJWT[crypto]==2.13.0"]\n'}
        for path in PATHS[1:]:
            before[path] = "pyjwt==2.13.0 \\\n    --hash=sha256:" + OLD_HASHES[0] + " \\\n    --hash=sha256:" + OLD_HASHES[1] + "\nunrelated==1\n"
        after = {path: text.replace("2.13.0", "2.15.1").replace(OLD_HASHES[0], NEW_HASHES[0]).replace(OLD_HASHES[1], NEW_HASHES[1]) for path, text in before.items()}
        return before, after

    def test_exact_three_file_alignment(self):
        result = validate_transition(*self.fixtures(), list(PATHS))
        self.assertTrue(result["only_pyjwt_pin_and_artifact_hashes_changed"])

    def test_mismatched_declaration_lock_or_hash_rejected(self):
        for path in PATHS:
            before, after = self.fixtures()
            after[path] = before[path]
            with self.assertRaises(RuntimeError):
                validate_transition(before, after, list(PATHS))
        before, after = self.fixtures()
        after[PATHS[1]] = after[PATHS[1]].replace(NEW_HASHES[0], "a" * 64)
        with self.assertRaises(RuntimeError):
            validate_transition(before, after, list(PATHS))

    def test_unrelated_content_or_paths_rejected(self):
        for mutation in ("content", "path", "missing"):
            before, after = self.fixtures()
            paths = list(PATHS)
            if mutation == "content":
                after[PATHS[2]] = after[PATHS[2]].replace("unrelated==1", "unrelated==2")
            elif mutation == "path":
                paths.append("portal/backend/application.py")
            else:
                paths.pop()
            with self.assertRaises(RuntimeError):
                validate_transition(before, after, paths)

    def test_baked_lock_must_match_each_owning_source(self):
        alignment = validate_transition(*self.fixtures(), list(PATHS))
        before = {"runtime_lock_sha256": alignment["baseline_runtime_lock_sha256"]}
        after = {"runtime_lock_sha256": alignment["selected_runtime_lock_sha256"]}
        self.assertTrue(verify_baked_locks(alignment, before, after))
        for old, new in (({}, after), (before, {}), (after, before)):
            with self.assertRaises(RuntimeError):
                verify_baked_locks(alignment, old, new)


if __name__ == "__main__":
    unittest.main()
