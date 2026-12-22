"""Disposable-container APT metadata probe; installs nothing and preserves dpkg state."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic

KEYRING = "/usr/share/keyrings/debian-archive-keyring.gpg"
SOURCES = (
    "deb [arch=amd64 signed-by=" + KEYRING + "] https://deb.debian.org/debian trixie main\n"
    "deb [arch=amd64 signed-by=" + KEYRING + "] https://deb.debian.org/debian trixie-updates main\n"
    "deb [arch=amd64 signed-by=" + KEYRING + "] https://security.debian.org/debian-security trixie-security main\n")
ENV = {"PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C", "DEBIAN_FRONTEND": "noninteractive"}


def need(value, code):
    if not value:
        raise ValueError(code)


def options(root):
    values = {
        "Dir::Etc::parts": "-", "Dir::Etc::main": "/dev/null",
        "Dir::Etc::sourcelist": str(root / "sources.list"), "Dir::Etc::sourceparts": "-",
        "Dir::Etc::preferences": "/dev/null", "Dir::Etc::preferencesparts": "-",
        "Dir::State": str(root), "Dir::State::status": "/var/lib/dpkg/status",
        "Dir::State::lists": str(root / "lists"), "Dir::Cache": str(root / "cache"),
        "Dir::Log": str(root / "log"), "APT::Update::Error-Mode": "any",
        "APT::Architecture": "amd64", "Acquire::Retries": "0",
        "Acquire::https::Timeout": "30", "Acquire::Languages": "none",
        "Acquire::AllowInsecureRepositories": "false", "Acquire::AllowWeakRepositories": "false",
        "Acquire::AllowDowngradeToInsecureRepositories": "false",
        "APT::Get::AllowUnauthenticated": "false", "Acquire::Check-Date": "true",
        "Acquire::Check-Valid-Until": "true", "Acquire::https::Verify-Peer": "true",
        "Acquire::https::Verify-Host": "true"}
    return [item for key, value in values.items() for item in ("-o", key + "=" + value)]


def execute(args, timeout=120, environment=None):
    result = subprocess.run(args, capture_output=True, text=True, env=environment or ENV, timeout=timeout)
    need(result.returncode == 0, "metadata_command_failed:" + args[0] + ":" + str(result.returncode) + ":" + result.stderr[-1200:])
    return result.stdout


def compare_versions(left, right):
    for version in (left, right):
        execute(["dpkg", "--validate-version", version])
    for operation, label in (("eq", "same"), ("gt", "newer"), ("lt", "older")):
        result = subprocess.run(["dpkg", "--compare-versions", left, operation, right],
                                capture_output=True, text=True, env=ENV, timeout=10)
        need(result.returncode in (0, 1), "version_comparison_failed")
        if result.returncode == 0:
            return label
    raise ValueError("version_comparison_incomplete")


def candidate_record(package, installed, policy, madison, compare=compare_versions):
    current = re.findall(r"^\s*Installed:\s*(\S+)\s*$", policy, re.M)
    choices = re.findall(r"^\s*Candidate:\s*(\S+)\s*$", policy, re.M)
    need(len(current) == len(choices) == 1 and current[0] == installed, "installed_policy_mismatch")
    candidate = None if choices[0] == "(none)" else choices[0]
    origins = []
    for line in madison.splitlines():
        fields = [part.strip() for part in line.split("|")]
        need(len(fields) == 3 and fields[0] == package, "unexpected_madison_schema")
        if fields[1] == candidate:
            need(bool(re.fullmatch(r"https://(?:deb\.debian\.org/debian|security\.debian\.org/debian-security) trixie(?:-updates|-security)?/main amd64 Packages", fields[2])),
                 "candidate_origin_outside_configured_archives")
            origins.append(fields[2])
    ordering = "unavailable" if candidate is None else compare(candidate, installed)
    need(ordering in {"same", "newer", "older", "unavailable"}, "unexpected_comparison_result")
    need(ordering != "newer" or bool(origins), "newer_candidate_not_in_indexes")
    return {"binary_package": package, "installed_version": installed, "candidate_version": candidate,
            "ordering": ordering, "candidate_in_configured_indexes": bool(origins),
            "origins": sorted(set(origins))}


def simulation_rows(text):
    rows = []
    for line in text.splitlines():
        need(not line.startswith("Remv "), "simulation_would_remove_packages")
        if line.startswith("Inst "):
            match = re.match(r"Inst ([a-z0-9][a-z0-9+.:_-]*)(?: \[([^\]]+)\])? \((\S+)", line)
            need(match is not None, "unexpected_simulation_schema")
            rows.append({"package": match[1], "installed_version": match[2], "planned_version": match[3]})
    return rows


def probe(packages):
    need(isinstance(packages, dict) and 1 <= len(packages) <= 128, "invalid_package_selection")
    need(all(isinstance(k, str) and re.fullmatch(r"[a-z0-9][a-z0-9+.-]{0,127}", k)
             and isinstance(v, str) and 1 <= len(v) <= 128 for k, v in packages.items()), "invalid_package_selection")
    started = monotonic()
    status = Path("/var/lib/dpkg/status")
    before = hashlib.sha256(status.read_bytes()).hexdigest()
    observed = execute(["dpkg-query", "-W", "-f=${binary:Package}\\t${Version}\\n", *sorted(packages)])
    actual = {}
    for line in observed.splitlines():
        name, version = line.split("\t")
        actual[name.split(":")[0]] = version
    need(actual == packages, "installed_selection_differs_from_scan")
    comparisons = [
        compare_versions("1:1.0-1", "9.9-9") == "newer",
        compare_versions("1.0~rc1-1", "1.0-1") == "older",
        compare_versions("1.0-1+b1", "1.0-1") == "newer"]
    need(all(comparisons), "dpkg_comparator_control_failed")
    with TemporaryDirectory(prefix="apt-candidate-", dir="/tmp") as directory:
        root = Path(directory)
        for path in ("lists/partial", "cache/archives/partial", "log"):
            (root / path).mkdir(parents=True)
        (root / "sources.list").write_text(SOURCES)
        flags = options(root)
        config = root / "apt.conf"
        config.write_text('Dir::Etc::parts "-"; Dir::Etc::main "/dev/null";')
        environment = {**ENV, "APT_CONFIG": str(config)}
        def apt(tool, *arguments):
            return execute([tool, *flags, *arguments], environment=environment)
        apt("apt-get", "update")
        indices = sorted((root / "lists").glob("*_InRelease"))
        need(len(indices) == 3, "incomplete_release_metadata")
        receipts = []
        for path in indices:
            raw = path.read_bytes()
            content = raw.decode()
            def field(name):
                match = re.search("^" + name + r":\s*(.+)$", content, re.M)
                return match[1].strip() if match else None
            receipts.append({"name": path.name, "sha256": hashlib.sha256(raw).hexdigest(),
                             "codename": field("Codename"), "date": field("Date"), "valid_until": field("Valid-Until")})
        need({row["codename"] for row in receipts} == {"trixie", "trixie-updates", "trixie-security"}, "unexpected_suite")
        candidates = [candidate_record(name, version,
            apt("apt-cache", "policy", name), apt("apt-cache", "madison", name))
            for name, version in sorted(packages.items())]
        newer = [row for row in candidates if row["ordering"] == "newer"]
        plan = []
        if newer:
            output = apt("apt-get", "--simulate", "--no-remove", "--no-install-recommends",
                         "install", *[row["binary_package"] + "=" + row["candidate_version"] for row in newer])
            plan = simulation_rows(output)
            need(all(any(p["package"].split(":")[0] == row["binary_package"] and p["planned_version"] == row["candidate_version"]
                         for p in plan) for row in newer), "simulation_did_not_plan_candidates")
        after = hashlib.sha256(status.read_bytes()).hexdigest()
        need(before == after, "installed_status_changed")
        return {"classification": "disposable_signed_apt_candidate_observation",
            "recorded_utc": datetime.now(timezone.utc).isoformat(), "candidate_packages": candidates,
            "counts": {kind: sum(r["ordering"] == kind for r in candidates) for kind in ("same", "newer", "older", "unavailable")},
            "selected_binary_packages": len(packages), "release_metadata": receipts,
            "archive_keyring_sha256": hashlib.sha256(Path(KEYRING).read_bytes()).hexdigest(),
            "authenticated_update_completed": True, "dpkg_comparator_controls_passed": 3,
            "simulation_performed": bool(newer), "simulation_plan": plan,
            "installed_status_sha256_before": before, "installed_status_sha256_after": after,
            "installed_status_unchanged": True, "packages_installed": False,
            "elapsed_seconds": round(monotonic() - started, 3), "release_gate_changed": False,
            "production_ready": False}


if __name__ == "__main__":
    print(json.dumps(probe(json.load(sys.stdin))))
