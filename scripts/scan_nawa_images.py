"""Offline advisory intake for the exact private NAWA images in a public runtime receipt.

Never mount the Docker socket or publish image archives, paths, raw inventories or source.
This checks local artifact binding, not signed builder identity or deployment acceptance.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import gzip
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import tarfile
from uuid import uuid4

from scripts.scan_os_image import TRIVY
from scripts.verify_image_provenance import require

from scripts.nawa_runner import require_runner, scanner_owner_flags

ROOT = Path(__file__).resolve().parents[1]
SEVERITIES = ("CRITICAL", "HIGH", "MEDIUM", "LOW", "UNKNOWN")
ROLES = ("api", "web", "worker", "db")


def checksum(stream):
    value = hashlib.sha256()
    while chunk := stream.read(1024 * 1024):
        value.update(chunk)
    return "sha256:" + value.hexdigest()


def archive_binding(path, expected_id, expected_layers, expected_revision=None, expected_source=None):
    """Bind Docker classic config IDs or containerd index IDs to one amd64 image."""
    with tarfile.open(path) as archive:
        members = archive.getmembers()
        names = {m.name for m in members}
        require(len(members) <= 512 and len(names) == len(members), "Invalid image member inventory")
        def member(name, maximum):
            info = archive.getmember(name)
            require(info.isfile() and 0 <= info.size <= maximum, "Invalid image member type or size")
            return archive.extractfile(info)
        def blob(descriptor):
            digest = descriptor.get("digest", "")
            require(re.fullmatch(r"sha256:[a-f0-9]{64}", digest), "Unsupported export metadata digest")
            with member("blobs/sha256/" + digest[7:], 8 * 1024 * 1024) as stream:
                content = stream.read()
            require(len(content) == descriptor["size"] and
                    "sha256:" + hashlib.sha256(content).hexdigest() == digest, "Export metadata digest mismatch")
            return json.loads(content)
        with member("manifest.json", 1024 * 1024) as stream:
            manifests = json.load(stream)
        require(len(manifests) == 1, "Expected one exported image")
        manifest = manifests[0]
        with member(manifest["Config"], 8 * 1024 * 1024) as stream:
            content = stream.read()
        config_digest = "sha256:" + hashlib.sha256(content).hexdigest()
        config = json.loads(content)
        require(config.get("rootfs", {}).get("diff_ids") == expected_layers, "Exported root filesystem inventory mismatch")
        selected, attestations = [], []
        def visit(descriptor, depth=0):
            require(depth <= 4, "Export index nesting too deep")
            value = blob(descriptor)
            if descriptor.get("annotations", {}).get("vnd.docker.reference.type") == "attestation-manifest":
                attestations.append((descriptor, value))
            elif "manifests" in value:
                require(len(value["manifests"]) <= 64, "Too many export descriptors")
                for child in value["manifests"]:
                    platform_value = child.get("platform", {})
                    is_attestation = child.get("annotations", {}).get("vnd.docker.reference.type") == "attestation-manifest"
                    if (not platform_value or (platform_value.get("os") == "linux" and platform_value.get("architecture") == "amd64")
                            or (is_attestation and "blobs/sha256/" + child["digest"][7:] in names)):
                        visit(child, depth + 1)
            else:
                require(value.get("config", {}).get("digest") == config_digest, "Selected manifest/config mismatch")
                selected.append((descriptor, value))
        if "index.json" in names:
            with member("index.json", 1024 * 1024) as stream:
                roots = json.load(stream)["manifests"]
            require(len(roots) <= 16, "Too many export roots")
            if expected_id != config_digest:
                roots = [item for item in roots if item["digest"] == expected_id]
                require(len(roots) == 1, "Tested engine image ID absent from export")
            for descriptor in roots:
                visit(descriptor)
            require(len(selected) == 1, "Expected one bound Linux amd64 image")
        else:
            require(expected_id == config_digest, "Classic export config ID mismatch")
        require(len(manifest["Layers"]) == len(expected_layers) <= 64, "Image layer count mismatch")
        oci_layers = selected[0][1]["layers"] if selected else None
        if oci_layers is not None:
            require(len(oci_layers) == len(expected_layers), "OCI layer count mismatch")
        for index, (name, expected) in enumerate(zip(manifest["Layers"], expected_layers)):
            with member(name, 2 * 1024**3) as stream:
                if oci_layers is not None:
                    require(checksum(stream) == oci_layers[index]["digest"], "Compressed layer descriptor mismatch")
                    stream.seek(0)
                magic = stream.read(2)
                stream.seek(0)
                if magic == b"\x1f\x8b":
                    with gzip.GzipFile(fileobj=stream) as unpacked:
                        actual = checksum(unpacked)
                else:
                    actual = checksum(stream)
            require(actual == expected, "Exported image layer mismatch")
        image_manifest = selected[0][0]["digest"] if selected else None
        statements = []
        for descriptor, value in attestations:
            if descriptor["annotations"].get("vnd.docker.reference.digest") != image_manifest:
                continue
            blob(value["config"])
            for layer in value.get("layers", []):
                if layer.get("mediaType") != "application/vnd.in-toto+json":
                    continue
                statement = blob(layer)
                if statement.get("predicateType") != "https://slsa.dev/provenance/v1":
                    continue
                require(statement.get("_type") == "https://in-toto.io/Statement/v1" and
                        statement.get("subject") and all(item.get("digest") == {"sha256": image_manifest[7:]}
                            for item in statement["subject"]), "Provenance subject mismatch")
                predicate = statement["predicate"]
                metadata = predicate.get("runDetails", {}).get("metadata", {})
                vcs = metadata.get("buildkit_metadata", {}).get("vcs", {})
                revision = vcs.get("revision", "")
                statements.append({"predicate_type": statement["predicateType"],
                    "subject_manifest_matches": True,
                    "declared_revision": revision if re.fullmatch("[a-f0-9]{40}", revision) else "missing_or_dirty",
                    "expected_revision_matches": revision == expected_revision if expected_revision else None,
                    "expected_source_matches": vcs.get("source", "").removesuffix(".git") == expected_source.removesuffix(".git") if expected_source else None,
                    "resolved_dependencies_complete": metadata.get("buildkit_completeness", {}).get("resolvedDependencies") is True})
        provenance_matches = bool(expected_revision and len(statements) == 1 and
                                  statements[0]["expected_revision_matches"] and statements[0]["expected_source_matches"])
        return {"tested_engine_image_id": expected_id, "image_manifest_digest": image_manifest,
                "image_config_digest": config_digest, "verified_layer_count": len(expected_layers),
                "config_and_layer_bytes_match_tested_image": True,
                "export_attestation_manifest_count": len(attestations), "unsigned_provenance_statements": statements,
                "local_unsigned_provenance_source_matches": provenance_matches,
                "builder_identity_authenticated": False, "signature_verification": "not_performed"}


def fresh(value, now, seconds):
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    require(parsed.tzinfo is not None and -300 <= (now - parsed).total_seconds() <= seconds,
            "Stale or future-dated advisory input")


def assess(report, database, expected_id, role, now=None):
    now = now or datetime.now(timezone.utc)
    require(role in ROLES, "Unexpected workload role")
    require(report.get("SchemaVersion") == 2 and report.get("ArtifactType") == "container_image", "Wrong scan schema")
    require(report.get("Trivy", {}).get("Version") == "0.77.0", "Wrong scanner")
    require(report.get("Metadata", {}).get("ImageID") == expected_id, "Wrong scanned image")
    fresh(database["UpdatedAt"], now, 48 * 3600)
    fresh(report["CreatedAt"], now, 3600)
    results = report.get("Results", [])
    os_results = [item for item in results if item.get("Class") == "os-pkgs"]
    family = "debian" if role in ("api", "worker") else "alpine"
    require(report["Metadata"].get("OS", {}).get("Family") == family, "Unexpected workload OS")
    require(len(os_results) == 1 and os_results[0].get("Type") == family and os_results[0].get("Packages"),
            "Incomplete OS package inventory")
    libraries = [item for item in results if item.get("Class") == "lang-pkgs"]
    if role in ("api", "worker"):
        require(any(item.get("Type") == "python-pkg" and item.get("Packages") for item in libraries),
                "Missing installed Python package inventory")
    findings = []
    inventories = []
    for item in results:
        require(item.get("Class") in ("os-pkgs", "lang-pkgs"), "Unexpected result class")
        inventories.append({"class": item["Class"], "type": item["Type"], "packages": len(item.get("Packages", []))})
        for row in item.get("Vulnerabilities", []):
            require(all(isinstance(row.get(key), str) and row[key] for key in
                        ("VulnerabilityID", "PkgName", "InstalledVersion", "Severity")), "Incomplete advisory row")
            require(row["Severity"] in SEVERITIES, "Unknown severity schema")
            findings.append({"class": item["Class"], "type": item["Type"], "id": row["VulnerabilityID"],
                "package": row["PkgName"], "installed_version": row["InstalledVersion"],
                "fixed_version": row.get("FixedVersion"), "severity": row["Severity"],
                "status": row.get("Status"), "severity_source": row.get("SeveritySource")})
    counts = Counter(row["severity"] for row in findings)
    blockers = sum(counts[value] for value in ("CRITICAL", "HIGH", "UNKNOWN"))
    return {"image_config_digest": expected_id, "os": report["Metadata"]["OS"],
            "scan_created_at": report["CreatedAt"], "inventories": inventories,
            "severity_counts": {value: counts[value] for value in SEVERITIES},
            "blocking_matches": blockers, "advisory_matches": len(findings),
            "matches_with_fixed_version": sum(bool(row["fixed_version"]) for row in findings),
            "local_advisory_policy_passed": blockers == 0 and report["Metadata"]["OS"].get("EOSL") is not True,
            "production_ready": False, "findings": findings}



def public_record(record):
    """Retain all blocking matches once with explicit role membership; never suppress scan policy."""
    value = json.loads(json.dumps(record))
    require(value.get("scan_execution_passed") is True and set(value["images"]) == set(ROLES),
            "Only completed four-image reviews can be published")
    grouped = {}
    for role in ROLES:
        item = value["images"][role]
        rows = item.pop("findings")
        counts = Counter(row["severity"] for row in rows)
        require({severity: counts[severity] for severity in SEVERITIES} == item["severity_counts"]
                and len(rows) == item["advisory_matches"], "Publication inventory/count mismatch")
        require(sum(counts[severity] for severity in ("HIGH", "CRITICAL", "UNKNOWN")) == item["blocking_matches"],
                "Publication blocker mismatch")
        require(item["local_advisory_policy_passed"] == (item["blocking_matches"] == 0 and item["os"].get("EOSL") is not True),
                "Publication image policy mismatch")
        for row in rows:
            if row["severity"] in ("HIGH", "CRITICAL", "UNKNOWN"):
                key = json.dumps(row, sort_keys=True)
                grouped.setdefault(key, {**row, "roles": []})["roles"].append(role)
    require(value["local_advisory_policy_passed"] == all(item["local_advisory_policy_passed"] for item in value["images"].values()),
            "Publication aggregate policy mismatch")
    value["blocking_findings"] = list(grouped.values())
    value["publication"] = {"blocking_matches_per_role_complete": True, "deduplicated_across_roles": True,
        "lower_severity_detail": "All MEDIUM/LOW counts retained; full raw detail stays private, bound by each raw_scan_sha256."}
    return value



def scan_targets(receipt, include_baseline=False, include_app_baselines=False, include_database_baseline=False):
    require(not (include_baseline or include_app_baselines or include_database_baseline) or bool(receipt.get("candidate")),
            "Comparison requires a candidate receipt")
    keys = list(ROLES)
    if include_baseline:
        keys.append("baseline_web")
    if include_app_baselines:
        keys.extend(("baseline_api", "baseline_worker"))
    if include_database_baseline:
        keys.append("baseline_db")
    result = []
    for key in keys:
        baseline = key.startswith("baseline_")
        role = key.removeprefix("baseline_") if baseline else key
        if key == "baseline_web":
            identifier = receipt["candidate"]["baseline_web_image_id"]
        elif baseline:
            identifier = receipt["candidate"]["baseline_images"][role]["image_id"]
        else:
            identifier = receipt["images"][role]["image_id"]
        require(re.fullmatch(r"sha256:[a-f0-9]{64}", identifier), "Invalid comparison image identity")
        revision = receipt["source_revision"] if role == "api" else receipt["infrastructure_revision"]
        if key in ("worker", "baseline_web") and receipt.get("candidate"):
            revision = receipt["candidate"]["baseline_runtime_revision"]
        source = ("https://github.com/shah-hussain-bangash/nawa-document-intelligence" if role == "api"
                  else "https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture")
        mapping = (receipt.get("candidate", {}).get("baseline_image_build_sources") if baseline
                   else receipt.get("image_build_sources"))
        declared = bool(mapping and mapping.get(role))
        if declared:
            revision, source = mapping[role]["revision"], mapping[role]["repository"]
            require(source in ("https://github.com/shah-hussain-bangash/nawa-document-intelligence",
                               "https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture"),
                    "Unexpected declared image source")
        require(re.fullmatch(r"[a-f0-9]{40}", revision), "Invalid expected source revision")
        tracked = role != "db" or declared
        result.append((key, role, identifier, revision if tracked else None, source if tracked else None))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", type=Path, default=ROOT / "evidence/nawa-actual-overlay-recovery-20261222.json")
    parser.add_argument("--compare-baseline-web", action="store_true", help="Also scan the candidate receipt baseline web against the same DB")
    parser.add_argument("--compare-baseline-apps", action="store_true", help="Also scan baseline API and worker against the same DB")
    parser.add_argument("--compare-baseline-db", action="store_true", help="Compare the original PostgreSQL image against the same advisory DB")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--publish-existing", type=Path, help="Publish deduplicated blocking findings from a completed saved review; no Docker execution")
    parser.add_argument("--database-cache", type=Path, help="Reuse only a fresh existing advisory DB; copy into owned scratch")
    args = parser.parse_args()
    require(not args.output.exists(), "Use a new report path")
    if args.publish_existing:
        value = public_record(json.loads(args.publish_existing.read_text(encoding="utf-8")))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        rows = value.pop("blocking_findings")
        blockers = args.output.with_name(args.output.stem + "-blockers.jsonl")
        require(not blockers.exists(), "Use a new blocking-findings path")
        content = "".join(json.dumps(row, separators=(",", ":")) + "\n" for row in rows)
        blockers.write_text(content, encoding="utf-8", newline="\n")
        value["blocking_findings_file"] = {"name": blockers.name, "rows": len(rows), "sha256": hashlib.sha256(content.encode()).hexdigest()}
        args.output.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8", newline="\n")
        print(json.dumps({"unique_blocking_rows": len(rows), "local_advisory_policy_passed": value["local_advisory_policy_passed"]}))
        return
    runner_preflight = require_runner(ROOT / ".local")
    receipt = json.loads(args.receipt.read_text(encoding="utf-8"))
    require(receipt.get("passed") is True and receipt.get("hosting_overlays_exercised") is True,
            "Successful actual workload receipt required")
    require(set(receipt["images"]) == set(ROLES) and all(receipt["checks"].values()), "Incomplete runtime receipt")
    for role in ROLES:
        require(re.fullmatch(r"sha256:[a-f0-9]{64}", receipt["images"][role]["image_id"]), "Invalid image identity")
    work = ROOT / ".local" / ("nawa-assurance-" + uuid4().hex)
    work.mkdir(parents=True, mode=0o700)
    if os.name == "nt":
        owner = subprocess.check_output(["whoami"], text=True).strip()
        result = subprocess.run(["icacls", str(work), "/inheritance:r", "/grant:r", owner + ":(OI)(CI)F"],
                                capture_output=True, text=True)
        require(result.returncode == 0, "Private scratch ACL failed")
    project = "nawa-assurance-" + uuid4().hex[:12]
    sequence = 0
    def command(*arguments, timeout=600):
        nonlocal sequence
        sequence += 1
        completed = subprocess.run(["docker", *map(str, arguments)], capture_output=True, text=True,
                                   encoding="utf-8", errors="replace", timeout=timeout)
        (work / ("operation-" + str(sequence) + ".log")).write_text(completed.stdout + "\n" + completed.stderr, encoding="utf-8")
        require(completed.returncode == 0, "Private scanner operation failed " + str(sequence))
        return completed.stdout.strip()
    def run(*arguments, mounts=(), offline=True):
        name = project + "-" + str(sequence)
        flags = ["run", "--rm", "--name", name, "--label", "securecloud.nawa-assurance=" + project,
                 "--read-only", "--cap-drop", "ALL", "--security-opt", "no-new-privileges:true",
                 "--cpus", "2", "--memory", "2g", "--pids-limit", "256",
                 "--tmpfs", "/tmp:rw,noexec,nosuid,size=1g,mode=1777"]
        flags += scanner_owner_flags()
        if offline:
            flags += ["--network", "none"]
        for mount in mounts:
            flags += ["--mount", mount]
        return command(*flags, TRIVY, *arguments)
    def mount(source, destination, readonly=False):
        return "type=bind,src=" + str(source) + ",dst=" + destination + (",readonly" if readonly else "")
    record = {"classification": "actual_nawa_image_advisory_review", "runner_preflight": runner_preflight, "recorded_utc": datetime.now(timezone.utc).isoformat(),
              "infrastructure_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "runtime_infrastructure_revision": receipt["infrastructure_revision"], "source_revision": receipt["source_revision"],
              "runtime_receipt_canonical_json_sha256": hashlib.sha256(json.dumps(receipt, sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
              "scanner_image": TRIVY, "images": {}, "scan_execution_passed": False,
              "registry_promotion_verified": False, "production_ready": False, "deployment_authorized": False,
              "host_python": platform.python_version(), "host_os": platform.platform()}
    cache = work / "cache"
    cache.mkdir()
    archive = work / "target.tar"
    try:
        require(shutil.disk_usage(work).free >= 3 * 1024**3, "Need 3 GiB free for bounded sequential scans")
        # Networked download has no target image/archive mount.
        require("Version: 0.77.0" in run("--version"), "Scanner executable version mismatch")
        print(json.dumps({"phase": "database_download_no_image_mounted"}), flush=True)
        if args.database_cache:
            source_cache = args.database_cache.resolve() / "db"
            fresh(json.loads((source_cache / "metadata.json").read_text())["UpdatedAt"], datetime.now(timezone.utc), 48 * 3600)
            (cache / "db").mkdir()
            for name in ("metadata.json", "trivy.db"):
                shutil.copyfile(source_cache / name, cache / "db" / name)
        else:
            run("image", "--download-db-only", "--cache-dir", "/cache", "--no-progress", "--timeout", "5m",
                mounts=[mount(cache, "/cache")], offline=False)
        database = json.loads((cache / "db/metadata.json").read_text())
        record["database"] = database
        with (cache / "db/trivy.db").open("rb") as stream:
            db_digest = checksum(stream)
        record["database_sha256"] = db_digest
        for role, workload_role, identifier, revision, source in scan_targets(receipt, args.compare_baseline_web, args.compare_baseline_apps, args.compare_baseline_db):
            print(json.dumps({"phase": "offline_exact_image_scan", "role": role}), flush=True)
            before = json.loads(command("image", "inspect", identifier))[0]
            require(before["Id"] == identifier and before["Os"] == "linux" and before["Architecture"] == "amd64",
                    "Tested local image unavailable or mismatched")
            require(shutil.disk_usage(work).free >= before["Size"] + 2 * 1024**3, "Insufficient free space for next owned archive")
            command("image", "save", "--output", archive, identifier)
            binding = archive_binding(archive, identifier, before["RootFS"]["Layers"], revision, source)
            with archive.open("rb") as stream:
                binding["private_archive_sha256"] = checksum(stream)
            output = work / role
            output.mkdir()
            run("image", "--input", "/target.tar", "--scanners", "vuln", "--pkg-types", "os,library",
                "--list-all-pkgs", "--format", "json", "--output", "/out/scan.json", "--cache-dir", "/cache",
                "--skip-db-update", "--skip-java-db-update", "--offline-scan", "--ignorefile", "/dev/null",
                "--no-progress", "--timeout", "5m",
                mounts=[mount(cache, "/cache"), mount(archive, "/target.tar", True), mount(output, "/out")])
            raw = (output / "scan.json").read_bytes()
            assessment = assess(json.loads(raw), database, binding["image_config_digest"], workload_role)
            assessment["artifact_binding"] = binding
            assessment["raw_scan_sha256"] = hashlib.sha256(raw).hexdigest()
            after = json.loads(command("image", "inspect", identifier))[0]
            require(after["Id"] == before["Id"] and after["RootFS"] == before["RootFS"], "Local image changed")
            if role.startswith("baseline_"):
                assessment.pop("findings")
                if role == "baseline_web":
                    record["baseline_web_comparison"] = assessment
                elif role == "baseline_db":
                    record["baseline_database_comparison"] = assessment
                else:
                    record.setdefault("baseline_app_comparisons", {})[workload_role] = assessment
            else:
                record["images"][role] = assessment
            archive.unlink()
        with (cache / "db/trivy.db").open("rb") as stream:
            require(checksum(stream) == db_digest, "Database changed during offline scans")
        require(json.loads((cache / "db/metadata.json").read_text()) == database, "Database metadata changed")
        record["scan_execution_passed"] = True
        if args.compare_baseline_apps:
            record["app_comparison"] = {"same_unchanged_database": True, "roles": {
                role: {"baseline_blocking_matches": record["baseline_app_comparisons"][role]["blocking_matches"],
                       "candidate_blocking_matches": record["images"][role]["blocking_matches"],
                       "baseline_critical": record["baseline_app_comparisons"][role]["severity_counts"]["CRITICAL"],
                       "candidate_critical": record["images"][role]["severity_counts"]["CRITICAL"]}
                for role in ("api", "worker")}}
        if args.compare_baseline_db:
            record["database_comparison"] = {"same_unchanged_database": True,
                "baseline_blocking_matches": record["baseline_database_comparison"]["blocking_matches"],
                "candidate_blocking_matches": record["images"]["db"]["blocking_matches"]}
        if args.compare_baseline_web:
            record["web_comparison"] = {"same_unchanged_database": True,
                "baseline_blocking_matches": record["baseline_web_comparison"]["blocking_matches"],
                "candidate_blocking_matches": record["images"]["web"]["blocking_matches"],
                "blocking_match_delta": record["images"]["web"]["blocking_matches"] - record["baseline_web_comparison"]["blocking_matches"]}
    finally:
        archive.unlink(missing_ok=True)
        owned = command("ps", "-aq", "--filter", "label=securecloud.nawa-assurance=" + project).split()
        for identifier in owned:
            command("rm", "-f", identifier)
        record["owned_scanner_containers_removed"] = not command("ps", "-aq", "--filter", "label=securecloud.nawa-assurance=" + project)
        record["private_image_archive_removed"] = not archive.exists()
        record["local_advisory_policy_passed"] = (record["scan_execution_passed"]
            and all(item["local_advisory_policy_passed"] for item in record["images"].values()))
        record["limitations"] = [
            "Offline advisory snapshot of detected OS and installed library packages; bundled JavaScript, unrecognized packages and source-built binaries may be absent.",
            "Image ID/config/layer binding is local artifact verification, not signed build provenance or authenticated builder identity.",
            "No ignore-unfixed filter, severity suppression or exception; every HIGH/CRITICAL/UNKNOWN match blocks local policy.",
            "No exploitability testing, malware/license review, registry publication, cloud deployment or model-quality acceptance.",
            "Raw inventories/logs and the advisory cache stay in ACL-restricted ignored scratch; private image archives are removed."]
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8", newline="\n")
        print(json.dumps({key: value for key, value in record.items() if key != "images"}), flush=True)
        print(json.dumps({"images": {role: {key: value for key, value in item.items() if key != "findings"}
                                    for role, item in record["images"].items()}}), flush=True)
    require(record["scan_execution_passed"] and record["owned_scanner_containers_removed"]
            and record["private_image_archive_removed"], "Image advisory execution incomplete")
    if not record["local_advisory_policy_passed"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
