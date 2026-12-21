"""Scan a verified local OCI layout with pinned Trivy; never exposes a Docker socket."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
from uuid import uuid4

from scripts.verify_image_provenance import AssuranceError, require

TRIVY = "aquasec/trivy@sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36"


def assess_report(report, database, provenance, now=None):
    now = now or datetime.now(timezone.utc)
    require(report.get("SchemaVersion") == 2 and report.get("ArtifactType") == "container_image", "Unsupported scan schema or target")
    require(report.get("Trivy", {}).get("Version") == "0.77.0", "Scanner version mismatch")
    metadata = report.get("Metadata", {})
    require(metadata.get("ImageID") == provenance["image_config_digest"], "Scanned image differs from provenance")
    require(metadata.get("OS", {}).get("Family") == "debian", "Expected Debian OS inventory")
    updated = datetime.fromisoformat(database["UpdatedAt"].replace("Z", "+00:00"))
    age = (now - updated).total_seconds()
    require(-300 <= age <= 48 * 3600, "Vulnerability database is stale or future-dated")
    created = datetime.fromisoformat(report["CreatedAt"].replace("Z", "+00:00"))
    require(-300 <= (now - created).total_seconds() <= 3600, "Scan is stale or future-dated")
    results = report.get("Results", [])
    require(len(results) == 1 and results[0].get("Class") == "os-pkgs" and results[0].get("Type") == "debian", "Expected one complete OS package result")
    packages = results[0].get("Packages", [])
    require(isinstance(packages, list) and len(packages) > 0, "OS inventory is empty")
    findings = []
    for row in results[0].get("Vulnerabilities", []):
        require(all(isinstance(row.get(k), str) and row[k] for k in ("VulnerabilityID", "PkgName", "InstalledVersion", "Severity")), "Incomplete finding")
        require(row["Severity"] in {"CRITICAL", "HIGH", "MEDIUM", "LOW", "UNKNOWN"}, "Unknown severity schema")
        findings.append({"id": row["VulnerabilityID"], "package": row["PkgName"],
                         "installed_version": row["InstalledVersion"], "fixed_version": row.get("FixedVersion"),
                         "severity": row["Severity"], "status": row.get("Status"),
                         "severity_source": row.get("SeveritySource")})
    counts = {severity: sum(f["severity"] == severity for f in findings) for severity in ("CRITICAL", "HIGH", "MEDIUM", "LOW", "UNKNOWN")}
    blockers = counts["CRITICAL"] + counts["HIGH"] + counts["UNKNOWN"]
    return {"classification": "local_os_advisory_policy_check", "recorded_utc": now.isoformat(),
            "scanner_image": TRIVY, "scanner_version": "0.77.0", "network_during_scan": "none",
            "image_config_digest": metadata["ImageID"], "os": metadata["OS"],
            "database": database, "database_age_seconds": round(age, 3),
            "scan_created_at": report["CreatedAt"], "package_count": len(packages),
            "package_advisory_matches": len(findings), "unique_advisory_ids": len({f["id"] for f in findings}),
            "severity_counts": counts, "matches_with_fixed_version": sum(bool(f["fixed_version"]) for f in findings),
            "local_os_policy_passed": blockers == 0 and metadata["OS"].get("EOSL") is not True,
            "policy": "Block every HIGH/CRITICAL/UNKNOWN match, including findings without a fixed version; no exceptions or suppression file.",
            "end_of_life_status": metadata["OS"].get("EOSL", "not_reported"),
            "production_ready": False,
            "limitations": ["Known OS advisory snapshot only; not exploitability, malware, license or full Python/source-built runtime assessment.",
                            "Provenance metadata is local and unsigned; no authenticated remote builder or registry release is established.",
                            "End-of-life is unverified when not explicitly reported. Low/medium findings remain review work."],
            "findings": findings}


def docker(*arguments):
    result = subprocess.run(["docker", *arguments], text=True, capture_output=True, timeout=420)
    if result.returncode:
        raise AssuranceError("Scanner operation failed: " + result.stderr[-1500:])
    return result.stdout.strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--layout", type=Path, required=True)
    parser.add_argument("--work-directory", type=Path, required=True)
    parser.add_argument("--provenance-summary", type=Path, required=True)
    parser.add_argument("--output-directory", type=Path, required=True)
    args = parser.parse_args()
    layout = args.layout.resolve()
    require((layout / "index.json").is_file(), "Verified OCI layout is required")
    work = args.work_directory.resolve()
    cache, output = work / "cache", work / ("scan-" + uuid4().hex[:12])
    cache.mkdir(parents=True, exist_ok=True)
    output.mkdir(parents=True)
    require("Version: 0.77.0" in docker("run", "--rm", "--network", "none", TRIVY, "--version"), "Scanner executable version mismatch")
    cache_mount = "type=bind,src=" + str(cache) + ",dst=/cache"
    # Database retrieval has network; target-image content is never mounted here.
    docker("run", "--rm", "--mount", cache_mount, TRIVY, "image", "--download-db-only", "--cache-dir", "/cache", "--no-progress", "--timeout", "5m")
    docker("run", "--rm", "--network", "none", "--mount", cache_mount,
           "--mount", "type=bind,src=" + str(layout) + ",dst=/image,readonly",
           "--mount", "type=bind,src=" + str(output) + ",dst=/out", TRIVY,
           "image", "--input", "/image", "--scanners", "vuln", "--pkg-types", "os",
           "--format", "json", "--output", "/out/os-scan.json", "--cache-dir", "/cache",
           "--skip-db-update", "--offline-scan", "--ignorefile", "/dev/null", "--no-progress", "--timeout", "5m")
    raw = (output / "os-scan.json").read_bytes()
    record = assess_report(json.loads(raw), json.loads((cache / "db/metadata.json").read_text()),
                           json.loads(args.provenance_summary.read_text()))
    record["raw_report_sha256"] = hashlib.sha256(raw).hexdigest()
    findings = record.pop("findings")
    args.output_directory.mkdir(parents=True, exist_ok=True)
    for name, data in [("os-image-summary.json", record), ("os-image-findings.json", {"classification": "os_package_advisory_matches", "image_config_digest": record["image_config_digest"], "findings": findings})]:
        (args.output_directory / name).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(record))
    if not record["local_os_policy_passed"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
