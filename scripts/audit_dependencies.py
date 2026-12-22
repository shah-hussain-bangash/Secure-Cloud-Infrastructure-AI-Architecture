"""Snapshot PyPI advisories and a CycloneDX inventory for the complete runtime lock.

Requires pip-audit 2.10.1 in a separate tooling environment. Never applies fixes.
"""
import argparse
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
LOCK = ROOT / "packaging/requirements-linux-amd64-py312.lock"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-directory", type=Path, required=True)
    parser.add_argument("--profile", choices=("sqlite", "postgresql"), default="sqlite")
    args = parser.parse_args()
    lock_path = LOCK if args.profile == "sqlite" else ROOT / "packaging/requirements-postgres-linux-amd64-py312.lock"
    manifest_path = "packaging/wheels-linux-amd64-py312.json" if args.profile == "sqlite" else "packaging/wheels-postgres-linux-amd64-py312.json"
    tool_version = version("pip-audit")
    if tool_version != "2.10.1":
        raise SystemExit("Use the recorded pip-audit 2.10.1 tool version")
    args.output_directory.mkdir(parents=True, exist_ok=True)
    common = [sys.executable, "-m", "pip_audit", "--disable-pip", "--no-deps",
              "--require-hashes", "--vulnerability-service", "pypi", "-r", str(lock_path)]
    audit_path = args.output_directory / "dependency-advisories.json"
    bom_path = args.output_directory / "runtime-python.cdx.json"
    audit = subprocess.run(common + ["-f", "json", "-o", str(audit_path)], timeout=180)
    if audit.returncode not in (0, 1) or not audit_path.is_file():
        raise SystemExit("Advisory scan did not produce usable results")
    data = json.loads(audit_path.read_text())
    expected = json.loads((ROOT / manifest_path).read_text())["distributions"]
    observed = {(p.get("name"), p.get("version")) for p in data.get("dependencies", [])}
    complete = observed == {(p["name"], p["version"]) for p in expected} and all("skip_reason" not in p for p in data.get("dependencies", []))
    findings = sum(len(p.get("vulns", [])) for p in data.get("dependencies", []))
    bom = subprocess.run(common + ["-f", "cyclonedx-json", "-o", str(bom_path)], timeout=180)
    if not bom_path.is_file():
        raise SystemExit("SBOM generation did not produce output")
    record = {"classification": "runtime_python_advisory_snapshot", "recorded_utc": datetime.now(timezone.utc).isoformat(),
              "profile": args.profile, "tool": "pip-audit", "tool_version": tool_version, "advisory_service": "PyPI",
              "lock_sha256": hashlib.sha256(lock_path.read_bytes()).hexdigest(), "distribution_count": len(observed),
              "all_locked_distributions_assessed": complete, "known_vulnerability_records": findings,
              "audit_exit_code": audit.returncode, "sbom_exit_code": bom.returncode,
              "limitations": ["Snapshot of known advisories only; no absence-of-vulnerability guarantee.",
                              "Selected profile wheels only; excludes OS packages, base-image tooling, audit tooling, malware and license review. The SQLite profile excludes the optional driver.",
                              "Audit tooling is installed separately and version-pinned, not covered by the runtime wheel lock."],
              "production_ready": False}
    (args.output_directory / "dependency-audit-summary.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(record))
    if not complete or findings or audit.returncode or bom.returncode:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
