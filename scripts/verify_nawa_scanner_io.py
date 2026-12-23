"""Exercise the pinned scanner's caller-owned Linux bind mounts without private images."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from uuid import uuid4

from scripts.nawa_runner import require_runner, scanner_owner_flags
from scripts.scan_nawa_images import TRIVY

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("Use a new output path")
    preflight = require_runner(ROOT / ".local")
    checks = {}
    report = {"classification": "actual_scanner_owned_mount_probe",
              "recorded_utc": datetime.now(timezone.utc).isoformat(),
              "infrastructure_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "preflight": preflight, "scanner_image": TRIVY, "checks": checks, "passed": False,
              "private_images_scanned": False, "advisories_scanned": False,
              "deployment_authorized": False, "production_ready": False}
    name = "nawa-scanner-io-" + uuid4().hex[:12]
    subprocess.run(["docker", "pull", TRIVY], check=True, capture_output=True, text=True, timeout=300)
    with TemporaryDirectory(prefix="nawa-scanner-io-", dir=ROOT / ".local") as directory:
        path = Path(directory)
        marker = path / "write-probe.txt"
        expected_uid = str(os.getuid()) if os.name == "posix" else "0"
        args_docker = ["docker", "run", "--rm", "--name", name, "--label", "securecloud.scanner-io=" + name,
                       "--network", "none", "--read-only", "--cap-drop", "ALL",
                       "--security-opt", "no-new-privileges:true", "--memory", "128m", "--cpus", "0.5",
                       "--pids-limit", "64", *scanner_owner_flags(), "--mount", "type=bind,src=" + str(path) + ",dst=/out",
                       "--entrypoint", "/bin/sh", TRIVY, "-ec",
                       "test \"$(id -u)\" = " + expected_uid + "; umask 077; printf 'synthetic scanner I/O\\n' > /out/write-probe.txt"]
        try:
            subprocess.run(args_docker, check=True, capture_output=True, text=True, timeout=30)
            checks["scanner_writes_caller_owned_bind_directory"] = marker.read_text() == "synthetic scanner I/O\n"
            if os.name == "posix":
                checks["scanner_output_owned_by_caller"] = marker.stat().st_uid == os.getuid()
                checks["scanner_output_mode_private"] = marker.stat().st_mode & 0o777 == 0o600
            marker.unlink()
            checks["host_can_read_and_remove_scanner_output"] = not marker.exists()
        finally:
            remaining = subprocess.check_output(["docker", "ps", "-aq", "--filter", "label=securecloud.scanner-io=" + name], text=True).split()
            for identifier in remaining:
                subprocess.run(["docker", "rm", "-f", identifier], check=True, capture_output=True)
            checks["owned_probe_container_removed"] = not subprocess.check_output(
                ["docker", "ps", "-aq", "--filter", "label=securecloud.scanner-io=" + name], text=True).strip()
    checks["owned_probe_directory_removed"] = not path.exists()
    report["passed"] = all(checks.values())
    report["limitations"] = ["The actual pinned scanner image runs a shell write probe only; no private image, advisory DB, cloud or application acceptance is claimed.",
                             "The Linux caller mapping covers this runner's normal Docker bind mounts; arbitrary rootless/user-namespace mappings are not established."]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report))
    if not report["passed"]:
        raise RuntimeError("scanner_mount_probe_failed")


if __name__ == "__main__":
    main()
