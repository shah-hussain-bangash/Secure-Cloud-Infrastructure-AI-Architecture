"""Read official Python manifest drift; never update, pull, run or approve an image."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from scripts.azure_preflight import bounded_cli_stdout
from scripts.verify_image_provenance import ROOT, require

REPOSITORY = "docker.io/library/python"
TAG = REPOSITORY + ":3.12-slim"
DIGEST = r"sha256:[a-f0-9]{64}"
MAX_BYTES = 2*1024*1024
INDEX_TYPES = {"application/vnd.oci.image.index.v1+json", "application/vnd.docker.distribution.manifest.list.v2+json"}
MANIFEST_TYPES = {"application/vnd.oci.image.manifest.v1+json", "application/vnd.docker.distribution.manifest.v2+json"}
CONFIG_TYPES = {"application/vnd.oci.image.config.v1+json", "application/vnd.docker.container.image.v1+json"}


def sha(raw):
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def decode(raw):
    require(isinstance(raw, bytes) and len(raw) <= MAX_BYTES, "Oversized manifest metadata")
    def unique(pairs):
        value = {}
        for key, item in pairs:
            require(key not in value, "Duplicate manifest key")
            value[key] = item
        return value
    def invalid(value):
        raise ValueError("Non-finite manifest value")
    data = json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)
    require(isinstance(data, dict) and data.get("schemaVersion") == 2, "Unsupported manifest schema")
    return data


def checked_bytes(raw, expected):
    require(re.fullmatch(DIGEST, expected) is not None, "Invalid descriptor digest")
    # Buildx can append a display newline. Accept it only if removing one LF
    # exactly recovers the registry's content-addressed bytes; no JSON re-encoding.
    if sha(raw) != expected and raw.endswith(b"\n"):
        raw = raw[:-1]
    require(len(raw) <= MAX_BYTES and sha(raw) == expected, "Manifest digest mismatch")
    return raw


def pinned_bases(root=ROOT):
    result = {}
    for name in ("Dockerfile", "Dockerfile.postgres"):
        content = (root / name).read_text(encoding="utf-8")
        rows = re.findall(r"^FROM python:3\.12-slim@(sha256:[a-f0-9]{64})$", content, re.M)
        require(len(rows) == 1 and len(re.findall(r"^\s*FROM\s", content, re.M | re.I)) == 1,
                "Expected exactly one pinned official Python base")
        result[name] = rows[0]
    return result


def manifest_identity(root_digest, read):
    raw = checked_bytes(read(REPOSITORY + "@" + root_digest, True), root_digest)
    document = decode(raw)
    digest, platform_source = root_digest, "single_manifest_platform_not_verified"
    if document.get("mediaType") in INDEX_TYPES:
        rows = document.get("manifests")
        require(isinstance(rows, list) and 0 < len(rows) <= 64, "Unsupported manifest list")
        selected = [row for row in rows if row.get("platform", {}).get("os") == "linux"
                    and row["platform"].get("architecture") == "amd64"
                    and row["platform"].get("variant") in (None, "")
                    and row["platform"].get("os.features") in (None, [])]
        require(len(selected) == 1, "Ambiguous or absent linux/amd64 manifest")
        descriptor = selected[0]
        require(descriptor.get("mediaType") in MANIFEST_TYPES and not descriptor.get("urls"),
                "Unsupported platform descriptor")
        digest = descriptor.get("digest", "")
        require(re.fullmatch(DIGEST, digest) is not None, "Invalid platform digest")
        size = descriptor.get("size")
        require(type(size) is int and 0 < size <= MAX_BYTES, "Invalid platform descriptor size")
        raw = checked_bytes(read(REPOSITORY + "@" + digest, True), digest)
        require(len(raw) == size, "Platform descriptor size mismatch")
        document = decode(raw)
        platform_source = "registry_index_declares_linux_amd64"
    require(document.get("mediaType") in MANIFEST_TYPES, "Unsupported image manifest")
    config = document.get("config", {})
    require(config.get("mediaType") in CONFIG_TYPES and re.fullmatch(DIGEST, config.get("digest", ""))
            and isinstance(document.get("layers"), list) and 0 < len(document["layers"]) <= 64,
            "Expected runnable image metadata")
    return {"root_digest": root_digest, "manifest_digest": digest,
            "config_digest": config["digest"], "platform_evidence": platform_source}


def inspect(bases, read):
    text = read(TAG, False).decode("utf-8")
    choices = re.findall(r"^Digest:\s*(sha256:[a-f0-9]{64})\s*$", text, re.M)
    require(len(choices) == 1, "One root tag digest required")
    candidate = manifest_identity(choices[0], read)
    cache = {choices[0]: candidate}
    profiles = {}
    for name, digest in bases.items():
        if digest not in cache:
            cache[digest] = manifest_identity(digest, read)
        pinned = cache[digest]
        profiles[name] = {"pinned": pinned, "platform_manifest_changed":
                          pinned["manifest_digest"] != candidate["manifest_digest"]}
    return {"classification": "official_python_base_manifest_observation",
        "recorded_utc": datetime.now(timezone.utc).isoformat(), "tag": TAG,
        "candidate": candidate, "profiles": profiles, "registry_metadata_observed": True,
        "image_layers_pulled": False, "images_run": False, "source_inputs_modified": False,
        "package_updates_or_remediation_verified": False, "signature_verified": False,
        "release_gate_changed": False, "deployment_authorized": False, "production_ready": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    require(os.name == "posix" and not args.output.exists(), "POSIX runner and new output required")
    (ROOT / ".local").mkdir(exist_ok=True)
    with TemporaryDirectory(prefix="python-base-metadata-", dir=ROOT / ".local") as directory:
        def read(reference, raw):
            require(reference == TAG or re.fullmatch(re.escape(REPOSITORY) + "@" + DIGEST, reference),
                    "Registry reference outside the fixed official repository")
            command = ["docker", "buildx", "imagetools", "inspect", *(["--raw"] if raw else []), reference]
            process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                stdin=subprocess.DEVNULL, env={**os.environ, "DOCKER_CONFIG": directory},
                start_new_session=True, bufsize=0)
            return bounded_cli_stdout(process, timeout=60, response_limit=MAX_BYTES+1)
        record = inspect(pinned_bases(), read)
    record["source_revision"] = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                                       text=True, timeout=10).strip()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as output:
        json.dump(record, output, indent=2)
    print(json.dumps(record))


if __name__ == "__main__":
    main()
