"""Read-only package-candidate lab in a verified, owned disposable OCI container."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess

from scripts.debian_vendor_triage import BLOCKING, PACKAGE, canonical_hash, replay, require
from scripts.verify_image_provenance import SOURCE

ROOT = Path(__file__).resolve().parents[1]


def selected_packages(inputs, snapshot, provenance, revision, profile):
    replay(inputs, snapshot)
    require(inputs.get("format_version") == 2, "OCI schema v2 required")
    require(inputs["source_revision"] == revision and inputs["runtime_profile"] == profile, "Candidate input source/profile mismatch")
    require(provenance.get("classification") == "local_unsigned_oci_provenance_check"
            and provenance["provenance"]["declared_source"].removesuffix(".git") == SOURCE.removesuffix(".git")
            and provenance["provenance"]["declared_dockerfile"] == ("Dockerfile" if profile == "sqlite" else "Dockerfile.postgres")
            and provenance["provenance"]["declared_revision"] == revision
            and provenance["build_inputs"]["profile"] == profile
            and provenance.get("local_structure_and_content_match") is True, "Verified source/profile required")
    require(inputs["image_manifest_digest"] == provenance["image_manifest_digest"]
            and inputs["image_config_digest"] == provenance["image_config_digest"], "Candidate image binding mismatch")
    packages = {}
    for finding in inputs["findings"]:
        if finding["severity"] not in BLOCKING:
            continue
        name, version = finding["binary_package"], finding["installed_binary_version"]
        require(PACKAGE.fullmatch(name) and isinstance(version, str) and 1 <= len(version) <= 128, "Invalid candidate package input")
        require(name not in packages or packages[name] == version, "Conflicting installed package versions")
        packages[name] = version
    require(1 <= len(packages) <= 128, "Empty or oversized blocking package selection")
    return packages


def docker(*args, input_text=None):
    result = subprocess.run(["docker", *args], input=input_text, capture_output=True, text=True, timeout=180)
    require(result.returncode == 0, "Owned candidate operation failed: " + args[0] + ":" + result.stderr[-1500:])
    return result.stdout.strip()


def candidate_container(image, expected_manifest, packages, payload, run=docker):
    require(bool(re.fullmatch(r"sha256:[0-9a-f]{64}", expected_manifest)), "Invalid expected manifest")
    identifier = None
    def matched():
        descriptor = json.loads(run("container", "inspect", "--format", "{{json .ImageManifestDescriptor}}", identifier))
        return isinstance(descriptor, dict) and descriptor.get("digest") == expected_manifest and descriptor.get("mediaType") == "application/vnd.oci.image.manifest.v1+json"
    try:
        identifier = run("create", "--interactive", "--network", "bridge", "--read-only", "--user", "10001:10001",
            "--tmpfs", "/tmp:rw,noexec,nosuid,size=512m,mode=1777", "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges:true", "--pids-limit", "64", "--memory", "768m",
            "--cpus", "0.5", "--entrypoint", "python", image, "-c", payload)
        require(bool(re.fullmatch(r"[a-f0-9]{64}", identifier)), "Unexpected candidate container identity")
        require(matched(), "Candidate container manifest mismatch")
        output = run("start", "--attach", "--interactive", identifier, input_text=json.dumps(packages))
        require(run("container", "inspect", "--format", "{{.State.ExitCode}}", identifier) == "0", "Candidate process failed")
        require(matched(), "Candidate container manifest changed")
        record = json.loads(output)
        require(record.get("classification") == "disposable_signed_apt_candidate_observation"
                and record.get("authenticated_update_completed") is True
                and record.get("installed_status_unchanged") is True
                and record.get("packages_installed") is False
                and record.get("release_gate_changed") is False, "Candidate probe did not establish read-only acceptance")
        require(record.get("selected_binary_packages") == len(packages)
                and {r["binary_package"]: r["installed_version"] for r in record["candidate_packages"]} == packages,
                "Candidate report package selection mismatch")
        return record
    finally:
        if identifier is not None and re.fullmatch(r"[a-f0-9]{64}", identifier):
            run("rm", "--force", "--volumes", identifier)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("inputs", "snapshot", "provenance-summary", "output"):
        parser.add_argument("--" + flag, type=Path, required=True)
    parser.add_argument("--image", required=True)
    parser.add_argument("--expected-revision", required=True)
    parser.add_argument("--profile", choices=("sqlite", "postgresql"), required=True)
    args = parser.parse_args()
    require(not args.output.exists(), "Use a new candidate report path")
    def read(path):
        require(path.stat().st_size <= 2 * 1024 * 1024, "Oversized candidate metadata")
        return json.loads(path.read_text())
    inputs, snapshot, provenance = read(args.inputs), read(args.snapshot), read(args.provenance_summary)
    packages = selected_packages(inputs, snapshot, provenance, args.expected_revision, args.profile)
    payload = (ROOT / "scripts/apt_candidate_probe.py").read_text()
    record = candidate_container(args.image, provenance["image_manifest_digest"], packages, payload)
    record.update({"source_revision": args.expected_revision, "runtime_profile": args.profile,
        "image_manifest_digest": provenance["image_manifest_digest"], "image_config_digest": provenance["image_config_digest"],
        "scan_inputs_sha256": canonical_hash(inputs), "vendor_slice_sha256": canonical_hash(snapshot),
        "owned_candidate_container_removed": True, "package_availability_is_not_vulnerability_remediation": True,
        "operator_recorded_utc": datetime.now(timezone.utc).isoformat(),
        "probe_sha256": hashlib.sha256(payload.encode()).hexdigest(),
        "wrapper_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x") as file:
        json.dump(record, file, indent=2)
    print(json.dumps(record))


if __name__ == "__main__":
    main()
