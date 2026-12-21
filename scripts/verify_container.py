"""Exercise a built local image using disposable Docker resources only.

No cloud calls, existing volumes, existing containers or credential configuration.
Run after building: python -m scripts.verify_container --image <local-tag>
"""
import argparse
from datetime import datetime, timezone
import json
import hashlib
from pathlib import Path
import subprocess
import time
from urllib.request import Request, urlopen
from uuid import uuid4

from scripts.container_context import expected_ignore, ROOT


def docker(*args, check=True):
    result = subprocess.run(["docker", *args], capture_output=True, text=True, timeout=240)
    if check and result.returncode:
        raise RuntimeError("Docker operation failed: " + args[0] + "\n" + result.stderr[-3000:])
    return result.stdout.strip()


def wait_ready(base):
    deadline = time.monotonic() + 45
    while time.monotonic() < deadline:
        try:
            with urlopen(base + "/api/operations/readiness", timeout=2) as response:
                report = json.load(response)
            if report["ready_for_local_reference"]:
                return report
        except (OSError, ValueError):
            pass
        time.sleep(.2)
    raise RuntimeError("Disposable container did not become ready")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if (ROOT / ".dockerignore").read_text(encoding="utf-8") != expected_ignore():
        raise SystemExit("Review and regenerate the Docker context first")
    name = "securecloud-package-" + uuid4().hex[:12]
    volume = name + "-data"
    checks = {}
    report = {"classification": "disposable_local_container_verification",
              "recorded_utc": datetime.now(timezone.utc).isoformat(),
              "source_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "source_revision_note": "Parent revision; packaging files may be uncommitted. See recorded packaging hashes.",
              "image": args.image, "checks": checks, "production_ready": False}
    started = time.monotonic()
    try:
        inspect = json.loads(docker("image", "inspect", args.image))[0]
        report["image_id"] = inspect["Id"]
        checks["configured_non_root"] = inspect["Config"]["User"] == "10001:10001"
        code = """import json,os; from pathlib import Path
from securecloud.review_package import snapshot
files,records,cid,total=snapshot(Path('/app'))
actual={p.relative_to('/app').as_posix() for p in Path('/app').rglob('*') if p.is_file()}
expected=set(files)|{'packaging/requirements-linux-amd64-py312.lock','packaging/wheels-linux-amd64-py312.json'}
assert actual==expected,{'unexpected_count':len(actual-expected),'missing_count':len(expected-actual)}
assert os.getuid()==10001
print(json.dumps({'selected_files':len(files),'content_id':cid,'uid':os.getuid()}))
"""
        package = json.loads(docker("run", "--rm", "--network", "none", "--read-only",
                                   "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m",
                                   args.image, "python", "-c", code))
        report["package"] = package
        checks["exact_catalog_and_dependency_records_in_image"] = True
        dependency_code = """import importlib.metadata as m,json; from pathlib import Path
rows=json.loads(Path('/app/packaging/wheels-linux-amd64-py312.json').read_text())['distributions']
expected={r['name']:r['version'] for r in rows}
actual={d.metadata['Name'].lower().replace('_','-'):d.version for d in m.distributions() if d.metadata['Name'].lower()!='pip'}
assert actual==expected
print(json.dumps({'distributions':len(actual),'matches_lock':True}))
"""
        report["runtime_dependencies"] = json.loads(docker("run", "--rm", "--network", "none", args.image, "python", "-c", dependency_code))
        checks["installed_runtime_matches_lock"] = report["runtime_dependencies"]["matches_lock"]
        quality_code = """import json
from scripts.quality_gate import run_quality_gate
r=run_quality_gate(require_reference_environment=True)
assert r['decision']['local_reference_accepted'],r['decision']
print(json.dumps({'tests':r['tests'],'decision':r['decision'],'environment':r['environment']}))
"""
        quality = json.loads(docker("run", "--rm", "--network", "none", "--read-only",
                                   "--tmpfs", "/tmp:rw,noexec,nosuid,size=128m",
                                   args.image, "python", "-c", quality_code))
        report["quality"] = quality
        checks["reference_quality_in_networkless_image"] = True
        docker("volume", "create", volume)
        docker("run", "--detach", "--name", name, "--network", "bridge",
               "--publish", "127.0.0.1::8915", "--mount", f"type=volume,src={volume},dst=/app/.local",
               "--read-only", "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m,mode=1777",
               "--cap-drop", "ALL", "--security-opt", "no-new-privileges:true",
               "--pids-limit", "128", "--memory", "512m", "--cpus", "1", args.image)
        port = docker("port", name, "8915/tcp")
        assert port.startswith("127.0.0.1:") and "\n" not in port
        base = "http://" + port
        readiness = wait_ready(base)
        checks["readiness_with_runtime_limits"] = readiness["ready_for_local_reference"]
        checks["providers_remain_disconnected"] = not readiness["model_connected"] and not readiness["cloud_connected"]
        payload = json.dumps({"event_id": "EVT-DEMO-02", "note": "Disposable packaging restart check"}).encode()
        with urlopen(Request(base + "/api/cases", data=payload, headers={"Content-Type": "application/json"}), timeout=5) as response:
            case = json.load(response)
            checks["create_generated_case"] = response.status == 201
        restart_start = time.monotonic()
        docker("restart", "--time", "20", name)
        # Docker can assign a different ephemeral host port after restart.
        port = docker("port", name, "8915/tcp")
        assert port.startswith("127.0.0.1:") and "\n" not in port
        base = "http://" + port
        wait_ready(base)
        report["observed_restart_to_readiness_seconds"] = round(time.monotonic() - restart_start, 3)
        with urlopen(base + "/api/cases", timeout=5) as response:
            cases = json.load(response)
        checks["case_survives_container_restart"] = any(row["id"] == case["id"] and row["note"] == "Disposable packaging restart check" for row in cases["cases"])
        deadline = time.monotonic() + 35
        while time.monotonic() < deadline:
            health = docker("inspect", "--format", "{{.State.Health.Status}}", name)
            if health == "healthy":
                break
            time.sleep(.3)
        checks["docker_liveness_healthy"] = health == "healthy"
        checks["read_only_application_source"] = docker("exec", name, "python", "-c",
            "import os; assert not os.access('/app/securecloud/app.py',os.W_OK); print('yes')") == "yes"
        checks["all_checks_passed"] = all(checks.values())
        if not checks["all_checks_passed"]:
            raise RuntimeError("One or more container checks failed")
    finally:
        docker("rm", "--force", name, check=False)
        docker("volume", "rm", volume, check=False)
        report["packaging_hashes"] = {
            path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
            for path in ["Dockerfile", ".dockerignore", "compose.yaml",
                         "packaging/requirements-linux-amd64-py312.lock", "packaging/wheels-linux-amd64-py312.json",
                         "scripts/lock_dependencies.py", "scripts/verify_dependencies.py", "scripts/audit_dependencies.py",
                         "scripts/container_context.py", "scripts/verify_container.py",
                         ".github/workflows/container-reference.yml"]
        }
        report["source_bytes_note"] = "Catalog content ID binds included working-tree bytes. Windows Git checkout newline conversion may differ from prior Linux/raw-Git evidence IDs; no reuse of prior source-bound gate acceptance is claimed."
        report["elapsed_seconds"] = round(time.monotonic() - started, 3)
        report["limitations"] = [
            "Fixture HTTP smoke is unauthenticated and loopback-only; bearer behavior is covered by the in-image test suite.",
            "Selected source ID excludes packaging helpers. The target runtime is hash-locked; OS packages, optional drivers and tooling remain outside that lock.",
            "Restart of one disposable volume is not backup restoration, disaster recovery, cloud or hosted acceptance.",
            "Images are retained for review; unique test container and volume are removed."
        ]
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"checks": checks, "output": str(args.output)}, indent=2))


if __name__ == "__main__":
    main()
