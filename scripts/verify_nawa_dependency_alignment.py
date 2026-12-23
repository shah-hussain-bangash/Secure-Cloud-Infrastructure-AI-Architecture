"""Verify a narrowly scoped owning-source dependency transition without publishing source."""
import hashlib
from pathlib import Path
import re
import subprocess
import tomllib

BASELINE = "ed97ec91c1a4149f67137cad6dc1e8f6ae8b7d10"
PATHS = ("portal/pyproject.toml", "portal/requirements.lock", "portal/requirements-dev.lock")
OLD_HASHES = (
    "41571c89ca91598c79e8ef18a2d07367d4810fbbd6f637794879baf1b7703423",
    "66adcc2aff09b3f1bbd95fc1e1577df8ac8723c978552fd43304c8a290ac5728",
)
NEW_HASHES = (
    "42d59d631f7768a1028a64c7ff581a9bf7519804daf91fc5b6c56e30eec5e193",
    "4f259e80cdfb6b3fc18a7de51fd1ef9ec79652f25019bae68975ca2468a34df8",
)


def need(condition, message):
    if not condition:
        raise RuntimeError(message)


def validate_transition(before, after, changed):
    need(set(changed) == set(PATHS) and len(changed) == len(PATHS), "unexpected_source_change_paths")
    for path in PATHS:
        old, new = before[path], after[path]
        if path.endswith(".toml"):
            expected = old.replace("PyJWT[crypto]==2.13.0", "PyJWT[crypto]==2.15.1")
            need(old.count("PyJWT[crypto]==2.13.0") == 1, "ambiguous_source_pin")
            dependencies = tomllib.loads(new)["project"]["dependencies"]
            need(dependencies.count("PyJWT[crypto]==2.15.1") == 1, "source_declaration_not_aligned")
        else:
            need(old.count("pyjwt==2.13.0") == 1, "ambiguous_lock_pin")
            expected = old.replace("pyjwt==2.13.0", "pyjwt==2.15.1")
            for original, replacement in zip(OLD_HASHES, NEW_HASHES):
                need(old.count(original) == 1, "ambiguous_lock_hash")
                expected = expected.replace(original, replacement)
            need(new.count("pyjwt==2.15.1") == 1 and "pyjwt==2.13.0" not in new, "lock_not_aligned")
        need(new == expected, "unapproved_dependency_or_source_change")
    digest = lambda text: hashlib.sha256(text.encode()).hexdigest()
    return {"baseline_source_revision": BASELINE, "changed_paths": list(PATHS),
            "only_pyjwt_pin_and_artifact_hashes_changed": True,
            "baseline_runtime_lock_sha256": digest(before["portal/requirements.lock"]),
            "selected_runtime_lock_sha256": digest(after["portal/requirements.lock"]),
            "version": "2.15.1"}


def verify_checkout(source, selected):
    def git(*arguments):
        return subprocess.check_output(["git", "-C", str(source), *arguments], text=True, encoding="utf-8")
    need(re.fullmatch("[a-f0-9]{40}", selected) is not None and selected != BASELINE, "invalid_selected_source")
    need(git("rev-parse", "HEAD").strip() == selected, "wrong_source_checkout")
    need(not git("status", "--porcelain", "--untracked-files=normal").strip(), "dirty_source_checkout")
    need(git("rev-parse", selected + "^").strip() == BASELINE, "unexpected_source_parent")
    changed = git("diff", "--name-only", BASELINE, selected).splitlines()
    before = {path: git("show", BASELINE + ":" + path) for path in PATHS}
    after = {path: (Path(source) / path).read_text(encoding="utf-8") for path in PATHS}
    return validate_transition(before, after, changed)


def verify_baked_locks(alignment, before, after):
    need(before.get("runtime_lock_sha256") == alignment["baseline_runtime_lock_sha256"],
         "baseline_image_lock_not_source_bound")
    need(after.get("runtime_lock_sha256") == alignment["selected_runtime_lock_sha256"],
         "candidate_image_lock_not_source_bound")
    return True
