"""Join scanner matches to a reduced Debian vendor snapshot without granting exceptions."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess

from scripts.fetch_debian_tracker import URL, MAX_BYTES

BLOCKING = {"HIGH", "CRITICAL", "UNKNOWN"}
PACKAGE = re.compile(r"[a-z0-9][a-z0-9+.-]{0,127}")
ISSUE = re.compile(r"(?:CVE-[0-9]{4}-[0-9]{4,}|TEMP-[0-9]+-[A-Z0-9]+)")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def parse_inventory(text):
    packages = {}
    for line in text.splitlines():
        fields = line.split("\t")
        require(len(fields) == 4 and all(fields), "Expected complete dpkg source/binary identity")
        binary, version, source, source_version = fields
        binary = binary.split(":")[0]
        require(PACKAGE.fullmatch(binary) and PACKAGE.fullmatch(source), "Unexpected package identity")
        require(binary not in packages, "Ambiguous multiarch inventory")
        packages[binary] = {"binary_package": binary, "installed_binary_version": version,
                            "source_package": source, "installed_source_version": source_version}
    require(packages, "Empty installed package inventory")
    return packages


def vendor_status(entry):
    if not entry.get("issue_present"):
        return "vendor_issue_unmatched"
    if not entry.get("release_present"):
        return "vendor_release_unassessed"
    status = entry.get("status")
    if status == "open":
        return "vendor_open"
    if status == "undetermined":
        return "vendor_undetermined"
    if status == "resolved":
        return "vendor_resolved_requires_version_review"
    return "vendor_schema_unassessed"


def replay(inputs, snapshot):
    require(inputs.get("format_version") == snapshot.get("format_version") == 1, "Unsupported triage schema")
    require(inputs.get("release") == snapshot.get("release") == "trixie", "Only explicit trixie evidence is supported")
    require(snapshot.get("input_sha256") == canonical_hash(inputs), "Vendor slice belongs to different scan inputs")
    require(isinstance(inputs.get("findings"), list) and 1 <= len(inputs["findings"]) <= 4096, "Empty or oversized scanner match set")
    require(isinstance(snapshot.get("entries"), list) and 1 <= len(snapshot["entries"]) <= 4096, "Empty or oversized vendor slice")
    lookup = {}
    for row in snapshot["entries"]:
        key = (row["source_package"], row["advisory_id"])
        require(PACKAGE.fullmatch(key[0]) and ISSUE.fullmatch(key[1]), "Unexpected vendor identity")
        require(type(row.get("issue_present")) is bool and type(row.get("release_present")) is bool, "Invalid vendor presence marker")
        require(key not in lookup, "Duplicate vendor entry")
        lookup[key] = row
    grouped = {}
    seen = set()
    for finding in inputs["findings"]:
        key = (finding["source_package"], finding["advisory_id"])
        require(PACKAGE.fullmatch(key[0]) and ISSUE.fullmatch(key[1]) and PACKAGE.fullmatch(finding["binary_package"]), "Unexpected scanner identity")
        identity = (finding["binary_package"], finding["advisory_id"])
        require(identity not in seen, "Duplicate scanner match")
        seen.add(identity)
        require(key in lookup, "Vendor slice is incomplete")
        require(finding["severity"] in {"CRITICAL", "HIGH", "MEDIUM", "LOW", "UNKNOWN"}, "Unsupported scanner severity")
        row = grouped.setdefault(key, {"source_package": key[0], "advisory_id": key[1],
            "vendor_url": "https://security-tracker.debian.org/tracker/" + key[1],
            "vendor_status": lookup[key], "triage_state": vendor_status(lookup[key]),
            "scanner_matches": [], "risk_owner": None, "exception_approved": False,
            "scanner_gate_changed": False})
        row["scanner_matches"].append({k: finding[k] for k in (
            "binary_package", "installed_binary_version", "installed_source_version", "severity")})
    require(set(lookup) == set(grouped), "Unexpected vendor slice entries")
    groups = sorted(grouped.values(), key=lambda row: (row["source_package"], row["advisory_id"]))
    blocking = [g for g in groups if any(f["severity"] in BLOCKING for f in g["scanner_matches"])]
    summary = {"classification": "offline_vendor_status_snapshot_replay",
        "replayed_utc": datetime.now(timezone.utc).isoformat(), "vendor_retrieved_utc": snapshot["receipt"]["retrieved_utc"],
        "release": "trixie", "image_config_digest": inputs["image_config_digest"],
        "image_index_digest": inputs["image_index_digest"], "scanner_match_count": len(seen),
        "source_advisory_groups": len(groups), "blocking_scanner_matches": sum(f["severity"] in BLOCKING for f in inputs["findings"]),
        "blocking_source_advisory_groups": len(blocking), "blocking_source_package_count": len({g["source_package"] for g in blocking}),
        "triage_group_counts": dict(sorted(Counter(g["triage_state"] for g in groups).items())),
        "vendor_slice_sha256": canonical_hash(snapshot), "input_sha256": canonical_hash(inputs),
        "scanner_gate_changed": False, "exceptions_approved": 0, "production_ready": False,
        "scope": "Vendor metadata review only. Grouping does not remove package matches, compare Debian versions, determine exploitability or accept risk."}
    return summary, groups


def collect(args):
    raw_bytes = args.raw_scan.read_bytes()
    summary = json.loads(args.scan_summary.read_text())
    require(hashlib.sha256(raw_bytes).hexdigest() == summary["raw_report_sha256"], "Raw scan is not the published scan")
    scan = json.loads(raw_bytes)
    require(scan["Metadata"]["ImageID"] == summary["image_config_digest"], "Scan image mismatch")
    require(scan["Metadata"]["OS"]["Family"] == "debian" and scan["Metadata"]["OS"]["Name"].startswith("13."), "Expected Debian 13")
    binding = json.loads(args.binding.read_text())
    require(binding["image_config_digest"] == summary["image_config_digest"], "Artifact binding mismatch")
    def docker(*arguments):
        result = subprocess.run(["docker", *arguments], capture_output=True, text=True, timeout=60)
        require(result.returncode == 0, "Local image identity/inventory operation failed")
        return result.stdout.strip()
    expected_image = binding["image_index_digest"]
    require(docker("image", "inspect", "--format", "{{.Id}}", args.image) == expected_image, "Local image tag changed")
    inventory = parse_inventory(docker("run", "--rm", "--network", "none", args.image, "dpkg-query", "-W",
        "-f=${binary:Package}\\t${Version}\\t${source:Package}\\t${source:Version}\\n"))
    require(docker("image", "inspect", "--format", "{{.Id}}", args.image) == expected_image, "Local image tag changed during query")
    receipt = json.loads(args.receipt.read_text())
    vendor_bytes = args.vendor_json.read_bytes()
    require(receipt.get("url") == URL and len(vendor_bytes) <= MAX_BYTES, "Invalid vendor snapshot origin or size")
    require(hashlib.sha256(vendor_bytes).hexdigest() == receipt["sha256"] and len(vendor_bytes) == receipt["bytes"], "Vendor snapshot bytes differ")
    age = (datetime.now(timezone.utc) - datetime.fromisoformat(receipt["retrieved_utc"])).total_seconds()
    require(-300 <= age <= 48 * 3600, "Vendor acquisition receipt is stale or future-dated")
    vendor = json.loads(vendor_bytes)
    findings = []
    for row in scan["Results"][0]["Vulnerabilities"]:
        require(ISSUE.fullmatch(row["VulnerabilityID"]), "Unsupported advisory identity")
        require(row["PkgName"] in inventory, "Source package mapping unavailable")
        package = inventory[row["PkgName"]]
        require(package["installed_binary_version"] == row["InstalledVersion"], "Installed package differs from scan")
        findings.append({**package, "advisory_id": row["VulnerabilityID"], "severity": row["Severity"]})
    inputs = {"format_version": 1, "release": "trixie", "image_index_digest": expected_image,
              "image_config_digest": summary["image_config_digest"], "scan_sha256": summary["raw_report_sha256"],
              "inventory_method": "networkless dpkg-query on index-pinned local image",
              "findings": sorted(findings, key=lambda row: (row["source_package"], row["advisory_id"], row["binary_package"]))}
    entries = []
    for source, issue in sorted({(f["source_package"], f["advisory_id"]) for f in findings}):
        item = vendor.get(source, {}).get(issue)
        release = (item or {}).get("releases", {}).get("trixie")
        entry = {"source_package": source, "advisory_id": issue,
                 "issue_present": item is not None, "release_present": release is not None}
        if release is not None:
            entry.update({k: release.get(k) for k in ("status", "urgency", "fixed_version", "nodsa_reason", "next_point_update")})
            entry["has_nodsa_annotation"] = "nodsa" in release
            entry["repository_versions"] = release.get("repositories", {})
        entries.append(entry)
    snapshot = {"format_version": 1, "release": "trixie", "receipt": receipt,
                "input_sha256": canonical_hash(inputs), "entries": entries}
    args.output_directory.mkdir(parents=True, exist_ok=True)
    for name, data in (("scan-source-inputs.json", inputs), ("vendor-slice.json", snapshot)):
        (args.output_directory / name).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")
    return inputs, snapshot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    acquire = sub.add_parser("collect")
    for flag in ("raw-scan", "scan-summary", "binding", "vendor-json", "receipt"):
        acquire.add_argument("--" + flag, type=Path, required=True)
    acquire.add_argument("--image", required=True)
    acquire.add_argument("--output-directory", type=Path, required=True)
    offline = sub.add_parser("replay")
    offline.add_argument("--inputs", type=Path, required=True)
    offline.add_argument("--snapshot", type=Path, required=True)
    offline.add_argument("--output-directory", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "collect":
        inputs, snapshot = collect(args)
    else:
        inputs, snapshot = json.loads(args.inputs.read_text()), json.loads(args.snapshot.read_text())
    summary, groups = replay(inputs, snapshot)
    args.output_directory.mkdir(parents=True, exist_ok=True)
    for name, data in (("triage-summary.json", summary), ("triage-groups.json", {"classification": summary["classification"], "groups": groups})):
        (args.output_directory / name).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
