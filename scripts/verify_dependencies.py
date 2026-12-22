"""Verify the target lock in an isolated offline Linux/Python 3.12 environment."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import venv

from scripts.lock_dependencies import collect, LOCK, MANIFEST, ROOT


def run(command):
    return subprocess.run(command, text=True, capture_output=True, timeout=120)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wheels", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--profile", choices=("sqlite", "postgresql"), default="sqlite")
    args = parser.parse_args()
    lock_path = LOCK if args.profile == "sqlite" else "packaging/requirements-postgres-linux-amd64-py312.lock"
    manifest_path = MANIFEST if args.profile == "sqlite" else "packaging/wheels-postgres-linux-amd64-py312.json"
    if sys.version_info[:2] != (3, 12) or platform.system() != "Linux" or platform.machine() not in {"x86_64", "AMD64"}:
        raise SystemExit("This lock is verified only on Linux amd64 / CPython 3.12")
    manifest = json.loads((ROOT / manifest_path).read_text())
    lock = (ROOT / lock_path).read_text()
    checks = {}
    checks["wheel_metadata_and_hashes_match"] = collect(args.wheels) == manifest["distributions"]
    inputs = (ROOT / "requirements.txt").read_text().encode()
    checks["direct_inputs_match"] = hashlib.sha256(inputs).hexdigest() == manifest["direct_input_normalized_sha256"]
    if args.profile == "postgresql":
        checks["baseline_lock_bound"] = manifest["baseline_lock_sha256"] == hashlib.sha256((ROOT / LOCK).read_bytes()).hexdigest()
        checks["baseline_manifest_bound"] = manifest["baseline_manifest_sha256"] == hashlib.sha256((ROOT / MANIFEST).read_bytes()).hexdigest()
        checks["optional_input_bound"] = manifest["optional_input_normalized_sha256"] == hashlib.sha256((ROOT / "requirements-postgres.txt").read_text().encode()).hexdigest()
    assert all(checks.values()), checks
    with tempfile.TemporaryDirectory(prefix="dependency-verification-") as tmp:
        work = Path(tmp)
        venv.create(work / "env", with_pip=True)
        python = str(work / "env/bin/python")
        command = [python, "-m", "pip", "--isolated", "install", "--no-index", "--no-cache-dir",
                   "--only-binary=:all:", "--find-links", str(args.wheels), "--require-hashes"]
        installed = run(command + ["-r", str(ROOT / lock_path)])
        checks["offline_hashed_install"] = installed.returncode == 0
        if not checks["offline_hashed_install"]:
            raise RuntimeError(installed.stderr[-2000:])
        checks["pip_check"] = run([python, "-m", "pip", "check"]).returncode == 0
        direct_report = work / "direct-requirements.json"
        direct = run([python, "-m", "pip", "--isolated", "install", "--dry-run", "--no-index",
                      "--find-links", str(args.wheels), "--report", str(direct_report),
                      "-r", str(ROOT / ("requirements.txt" if args.profile == "sqlite" else "requirements-postgres.txt"))])
        checks["direct_requirements_and_extras_already_satisfied"] = direct.returncode == 0 and direct_report.is_file() and json.loads(direct_report.read_text()).get("install") == []
        inventory = run([python, "-c", "import importlib.metadata as m,json; print(json.dumps({d.metadata['Name'].lower().replace('_','-'):d.version for d in m.distributions() if d.metadata['Name'].lower()!='pip'}))"])
        observed = json.loads(inventory.stdout)
        checks["exact_installed_distribution_set"] = observed == {row["name"]: row["version"] for row in manifest["distributions"]}
        bad = work / "wrong-hash.lock"
        first_hash = manifest["distributions"][0]["sha256"]
        bad.write_text(lock.replace(first_hash, "0" * 64, 1))
        rejected = run(command + ["--ignore-installed", "--target", str(work / "bad"), "-r", str(bad)])
        checks["wrong_artifact_hash_rejected"] = rejected.returncode != 0 and "HASHES" in rejected.stderr.upper()
        missing = work / "missing-transitive.lock"
        missing.write_text("\n".join(line for line in lock.splitlines() if not line.startswith("h11==")) + "\n")
        rejected = run(command + ["--ignore-installed", "--target", str(work / "missing"), "-r", str(missing)])
        checks["missing_transitive_pin_rejected"] = rejected.returncode != 0 and ("hash" in rejected.stderr.lower() or "pinned" in rejected.stderr.lower())
        record = {"classification": "offline_target_dependency_verification",
                  "recorded_utc": datetime.now(timezone.utc).isoformat(), "target": manifest["target"],
                  "profile": args.profile, "python": platform.python_version(), "distribution_count": len(observed), "checks": checks,
                  "lock_sha256": hashlib.sha256((ROOT / lock_path).read_bytes()).hexdigest(),
                  "manifest_sha256": hashlib.sha256((ROOT / manifest_path).read_bytes()).hexdigest(),
                  "production_ready": False}
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(record))
    if not all(checks.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
