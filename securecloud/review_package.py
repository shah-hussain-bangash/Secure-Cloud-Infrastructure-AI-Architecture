"""Bounded, content-bound selected-source review ZIP. Never reads the live database."""
from dataclasses import dataclass
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

MAX_FILES = 200
MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_SOURCE_BYTES = 8 * 1024 * 1024
ROOT_FILES = {"requirements.txt", "requirements-postgres.txt"}
ROOTS = {"securecloud", "scripts", "tests", "fixtures", "database", "docs", "evidence"}
SUFFIXES = {".py", ".js", ".html", ".css", ".json", ".md", ".csv", ".sql", ".webp"}
EXACT_ASSET_FILES = {"securecloud/static/images/workspace-city.jpg"}
CATALOG = "fixtures/review-package-catalog.json"


class PackageError(ValueError):
    pass


class SnapshotChanged(PackageError):
    pass


def _safe_path(value):
    if not isinstance(value, str) or not value or any(c in value for c in ("\\", ":", "\x00")):
        raise PackageError("The review catalog contains an invalid path")
    parts = value.split("/")
    path = PurePosixPath(value)
    if path.is_absolute() or any(not p or p.startswith(".") for p in parts):
        raise PackageError("The review catalog contains an invalid path")
    if value not in ROOT_FILES and value not in EXACT_ASSET_FILES and (parts[0] not in ROOTS or path.suffix not in SUFFIXES or len(parts) < 2):
        raise PackageError("The review catalog contains an unsupported file")
    return path


def _read_file(root, relative):
    path = root
    for part in _safe_path(relative).parts:
        path = path / part
        if path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction()):
            raise PackageError("Linked files are not included in review packages")
    if not path.resolve().is_relative_to(root) or not path.is_file():
        raise PackageError("A selected review file is unavailable")
    if path.stat().st_size > MAX_FILE_BYTES:
        raise PackageError("A selected review file exceeds the size limit")
    with path.open("rb") as stream:
        content = stream.read(MAX_FILE_BYTES + 1)
    if len(content) > MAX_FILE_BYTES:
        raise PackageError("A selected review file exceeds the size limit")
    return content


def snapshot(root):
    root = Path(root).resolve()
    try:
        catalog_content = _read_file(root, CATALOG)
        catalog = json.loads(catalog_content)
        paths = catalog["paths"]
        if type(catalog.get("format_version")) is not int or catalog.get("format_version") != 1 or not isinstance(paths, list) or not 1 <= len(paths) <= MAX_FILES:
            raise PackageError("Review catalog version or file count is invalid")
        for path in paths:
            _safe_path(path)
        if len(paths) != len(set(paths)):
            raise PackageError("The review catalog contains duplicate paths")
        files = {};total = 0
        for path in sorted(paths):
            content = catalog_content if path == CATALOG else _read_file(root, path);total += len(content)
            if total > MAX_SOURCE_BYTES:
                raise PackageError("Review selection exceeds the total size limit")
            files[path] = content
        records = [{"path": path, "size_bytes": len(content), "sha256": hashlib.sha256(content).hexdigest()}
                   for path, content in files.items()]
        encoded = json.dumps(records, sort_keys=True, separators=(",", ":")).encode()
        return files, records, hashlib.sha256(encoded).hexdigest(), total
    except (OSError, KeyError, TypeError, json.JSONDecodeError):
        raise PackageError("The selected review snapshot could not be prepared") from None


def describe_package(root):
    files, records, content_id, total = snapshot(root)
    return {"available": True, "content_id": content_id, "selected_files": len(files),
            "source_bytes": total, "independent_review": "not_assessed",
            "scope": "Selected source and recorded generated-data evidence; no active workspace records or provider configuration."}


@dataclass(frozen=True)
class ReviewPackage:
    data: bytes
    content_id: str
    selected_files: int


def build_package(root, expected_content_id):
    files, records, content_id, total = snapshot(root)
    if content_id != expected_content_id:
        raise SnapshotChanged("Selected source files changed. Refresh package status before downloading")
    checklist = {"independent_review": "not_assessed", "reviewer": None, "reviewed_at": None,
                 "content_id": content_id, "decisions": [{"gate": gate, "topic": topic, "outcome": "not_assessed", "findings": []}
                 for gate, topic in [("G0", "Business case"), ("G1", "Architecture and ownership"),
                                     ("G2", "Local reference replay"), ("G3", "Experience/accessibility"),
                                     ("G4", "Separately authorized evaluation"), ("G5", "Release decision")]]}
    start = """# SecureCloud AI selected-file review package

This ZIP is an offline-readable selection of source, generated fixtures and recorded evidence. It is not a full repository clone, an independent review or a production release. Dependencies are not bundled; test execution requires the documented environment and installed requirements.

Start with docs/82-Independent-Reviewer-Package.md and the current docs/78..81 guides. Read docs/architecture/current-acceptance-register.json and docs/architecture/technology-decisions.md. Recorded measurements are historical snapshots, not a fresh test run triggered by this download.

MANIFEST.json lists exact selected file sizes and SHA-256 checksums. Its content_id identifies the ordered selected-file records. It does not claim Git HEAD byte equivalence or bind a fresh independent test replay. REVIEW_CHECKLIST.json leaves every reviewer and outcome unassessed. Generated helper files and the manifest are not included in their own checksum list.

After extracting into a new directory with dependencies installed, run:

    python -m unittest discover -s tests -q
    node scripts/verify_navigation_search.js

Keep any local demo on loopback. AI/cloud providers remain disconnected by default; optional bearer verification uses operator-pinned local test identities. PostgreSQL runtime, external identity lifecycle, real provider evaluation, participant observations, manual/device accessibility, hosted CI and independent release acceptance remain pending.

No active database, local runtime configuration, private keys, browser sessions, downloaded dependencies or normal browser profiles are included. Other references in selected historical documents may require access to the full repository. Record findings against this package's content_id and keep the original checklist unchanged for provenance.
"""
    manifest = {"format_version": 1, "classification": "selected_synthetic_local_review",
                "content_id": content_id, "selected_files": len(files), "source_bytes": total,
                "source_note": "Each selected file was read once; hashes bind included bytes. No atomic repository snapshot or Git commit equivalence is inferred.",
                "independent_review": "not_assessed", "files": records}
    payload = {**files, "REVIEW_START_HERE.md": start.encode(),
               "REVIEW_CHECKLIST.json": json.dumps(checklist, indent=2).encode(),
               "MANIFEST.json": json.dumps(manifest, indent=2).encode()}
    stream = io.BytesIO()
    with ZipFile(stream, "w", compression=ZIP_DEFLATED) as archive:
        for name, content in sorted(payload.items()):
            info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0));info.compress_type = ZIP_DEFLATED
            info.create_system = 3;info.external_attr = 0o100644 << 16
            archive.writestr(info, content)
    return ReviewPackage(stream.getvalue(), content_id, len(files))

