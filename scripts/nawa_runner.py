"""Bounded read-only runner checks and caller-owned scanner mounts."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
from tempfile import NamedTemporaryFile

MIN_FREE_BYTES = 3 * 1024**3
DOCKER_TIMEOUT_SECONDS = 10
ROOT = Path(__file__).resolve().parents[1]


def scanner_owner_flags():
    # With all capabilities dropped, container root cannot override a Linux
    # runner-owned bind directory's permissions. Use the actual directory owner.
    return ["--user", str(os.getuid()) + ":" + str(os.getgid())] if os.name == "posix" else []


def inspect_runner(scratch, *, execute=subprocess.run, disk_usage=shutil.disk_usage):
    scratch = Path(scratch)
    report = {"classification": "nawa_local_runner_preflight",
              "recorded_utc": datetime.now(timezone.utc).isoformat(), "host_system": platform.system(),
              "minimum_free_bytes": MIN_FREE_BYTES, "command_timeout_seconds": DOCKER_TIMEOUT_SECONDS,
              "checks": {}, "blockers": [], "tools": {}, "passed": False,
              "deployment_authorized": False,
              "scope": "Host scratch and bounded Docker/Compose metadata checks only; Docker internal storage, images, networking, workload and cloud acceptance are not established."}
    checks = report["checks"]
    def blocked(code):
        report["blockers"].append(code)
        return report
    try:
        scratch.mkdir(parents=True, exist_ok=True)
        report["scratch_free_bytes"] = disk_usage(scratch).free
        checks["scratch_free_space"] = report["scratch_free_bytes"] >= MIN_FREE_BYTES
        if not checks["scratch_free_space"]:
            return blocked("scratch_below_three_gib")
        with NamedTemporaryFile(dir=scratch, prefix="nawa-preflight-", delete=True) as temporary:
            temporary.write(b"owned synthetic runner probe\n")
            temporary.flush()
            temporary_name = temporary.name
        checks["scratch_write_and_remove"] = not Path(temporary_name).exists()
        if not checks["scratch_write_and_remove"]:
            return blocked("scratch_probe_cleanup_failed")
    except OSError:
        checks["scratch_write_and_remove"] = False
        return blocked("scratch_unavailable")
    commands = (
        ("docker_version", ["docker", "version", "--format", "{{.Server.Version}}"]),
        ("linux_engine", ["docker", "info", "--format", "{{.OSType}}"]),
        ("compose_version", ["docker", "compose", "version", "--short"]),
    )
    for name, arguments in commands:
        try:
            result = execute(arguments, capture_output=True, text=True, timeout=DOCKER_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            checks[name] = False
            return blocked(name + "_timeout")
        except OSError:
            checks[name] = False
            return blocked(name + "_unavailable")
        value = result.stdout.strip()
        valid = result.returncode == 0 and (value == "linux" if name == "linux_engine" else
                                            re.fullmatch(r"v?[0-9]+\.[0-9]+\.[0-9]+(?:[-+][a-zA-Z0-9.-]+)?", value) is not None)
        checks[name] = bool(valid)
        if not valid:
            return blocked(name + "_unsupported_or_failed")
        report["tools"][name] = value
    report["passed"] = all(checks.values())
    return report


class RunnerUnavailable(RuntimeError):
    def __init__(self, report):
        self.report = report
        super().__init__("runner_preflight_blocked:" + ",".join(report["blockers"]))


def require_runner(scratch):
    report = inspect_runner(scratch)
    if not report["passed"]:
        raise RunnerUnavailable(report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, default=ROOT / ".local")
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("Use a new output path")
    report = inspect_runner(args.scratch)
    report["infrastructure_revision"] = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, timeout=5).strip()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report))
    return 0 if report["passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
