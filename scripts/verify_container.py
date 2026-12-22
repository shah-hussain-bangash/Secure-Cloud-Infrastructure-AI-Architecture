"""Exercise a built local image using disposable Docker resources only.

No cloud calls, existing volumes, existing containers or credential configuration.
Run after building: python -m scripts.verify_container --image <local-tag>
"""
import argparse
from datetime import datetime, timezone
import json
import hashlib
from pathlib import Path
import re
import subprocess
import time
from urllib.request import Request, urlopen
from uuid import uuid4

from scripts.container_context import expected_ignore, ROOT
from scripts.verify_image_provenance import SOURCE, require


def docker(*args, check=True):
    result = subprocess.run(["docker", *args], capture_output=True, text=True, timeout=240)
    if check and result.returncode:
        raise RuntimeError("Docker operation failed: " + args[0] + "\n" + result.stderr[-3000:])
    return result.stdout.strip()



def bind_loaded_image(image, provenance, revision, run=docker):
    require(provenance.get("classification") == "local_unsigned_oci_provenance_check"
            and provenance.get("local_structure_and_content_match") is True, "Verified OCI summary required")
    declared = provenance["provenance"]
    require(declared["declared_revision"] == revision
            and declared["declared_source"].removesuffix(".git") == SOURCE.removesuffix(".git")
            and declared["declared_dockerfile"] == "Dockerfile"
            and provenance["build_inputs"]["profile"] == "sqlite", "Runtime source/profile mismatch")
    for key in ("image_manifest_digest", "image_config_digest"):
        require(bool(re.fullmatch(r"sha256:[0-9a-f]{64}", provenance[key])), "Invalid verified OCI identity")
    inspected = json.loads(run("image", "inspect", image))[0]
    image_id = inspected["Id"]
    require(bool(re.fullmatch(r"sha256:[0-9a-f]{64}", image_id)), "Unexpected loaded image ID")
    owned = None
    try:
        owned = run("create", "--pull", "never", "--platform", "linux/amd64", "--network", "none",
                    "--entrypoint", "python", image_id, "-c", "pass")
        require(bool(re.fullmatch(r"[0-9a-f]{64}", owned)), "Unexpected binding container identity")
        require_container_manifest(owned, provenance["image_manifest_digest"], run)
    finally:
        if owned is not None and re.fullmatch(r"[0-9a-f]{64}", owned):
            run("rm", "--force", "--volumes", owned)
    return {"execution_image_id": image_id, "image_manifest_digest": provenance["image_manifest_digest"],
            "image_config_digest": provenance["image_config_digest"], "loaded_manifest_verified": True,
            "signature_verification": "not_performed", "builder_identity_authenticated": False}


def require_container_manifest(identifier, expected_manifest, run=docker):
    descriptor = json.loads(run("container", "inspect", "--format", "{{json .ImageManifestDescriptor}}", identifier))
    require(isinstance(descriptor, dict)
            and descriptor.get("mediaType") == "application/vnd.oci.image.manifest.v1+json"
            and descriptor.get("digest") == expected_manifest, "Runtime container manifest mismatch")



def create_owned_volume(volume, run=docker):
    require(bool(re.fullmatch(r"securecloud-package-[0-9a-f]{12}-data", volume)), "Invalid disposable volume name")
    existing = json.loads(run("volume", "inspect", volume, check=False) or "[]")
    require(isinstance(existing, list) and not existing, "Disposable volume name already exists")
    require(run("volume", "create", volume) == volume, "Unexpected owned volume identity")


def cleanup_owned(container_id, volume, run=docker):
    if container_id is not None:
        require(bool(re.fullmatch(r"[0-9a-f]{64}", container_id)), "Invalid owned container ID")
    if volume is not None:
        require(bool(re.fullmatch(r"securecloud-package-[0-9a-f]{12}-data", volume)), "Invalid owned volume")
    completed = True
    for arguments in ([("rm", "--force", container_id)] if container_id else []) + (
            [("volume", "rm", volume)] if volume else []):
        try:
            run(*arguments)
        except (RuntimeError, subprocess.TimeoutExpired):
            completed = False
    return completed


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
    parser.add_argument("--provenance-summary", type=Path)
    args = parser.parse_args()
    require(not args.output.exists(), "Use a new container result path")
    if (ROOT / ".dockerignore").read_text(encoding="utf-8") != expected_ignore():
        raise SystemExit("Review and regenerate the Docker context first")
    name = "securecloud-package-" + uuid4().hex[:12]
    volume = name + "-data"
    checks = {}
    container_id = None
    volume_created = False
    completed = False
    report = {"classification": "disposable_local_container_verification",
              "recorded_utc": datetime.now(timezone.utc).isoformat(),
              "source_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "source_revision_note": "Git HEAD plus catalog/input hashes; optional OCI binding separately verifies the build revision.",
              "image": args.image, "checks": checks, "production_ready": False}
    started = time.monotonic()
    try:
        binding = None
        selector = args.image
        if args.provenance_summary is not None:
            binding = bind_loaded_image(args.image, json.loads(args.provenance_summary.read_text()), report["source_revision"])
            selector = binding["execution_image_id"]
            report["provenance_binding"] = binding
            checks["loaded_verified_oci_manifest"] = True
        inspect = json.loads(docker("image", "inspect", selector))[0]
        runtime_image = inspect["Id"]
        require(bool(re.fullmatch(r"sha256:[0-9a-f]{64}", runtime_image)), "Unexpected runtime image ID")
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
        package = json.loads(docker("run", "--pull", "never", "--platform", "linux/amd64", "--rm", "--network", "none", "--read-only",
                                   "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m",
                                   runtime_image, "python", "-c", code))
        report["package"] = package
        checks["exact_catalog_and_dependency_records_in_image"] = True
        dependency_code = """import importlib.metadata as m,json; from pathlib import Path
rows=json.loads(Path('/app/packaging/wheels-linux-amd64-py312.json').read_text())['distributions']
expected={r['name']:r['version'] for r in rows}
actual={d.metadata['Name'].lower().replace('_','-'):d.version for d in m.distributions() if d.metadata['Name'].lower()!='pip'}
assert actual==expected
print(json.dumps({'distributions':len(actual),'matches_lock':True}))
"""
        report["runtime_dependencies"] = json.loads(docker("run", "--pull", "never", "--platform", "linux/amd64", "--rm", "--network", "none", runtime_image, "python", "-c", dependency_code))
        checks["installed_runtime_matches_lock"] = report["runtime_dependencies"]["matches_lock"]
        quality_code = """import json
from scripts.quality_gate import run_quality_gate
r=run_quality_gate(require_reference_environment=True)
assert r['decision']['local_reference_accepted'],r['decision']
print(json.dumps({'tests':r['tests'],'decision':r['decision'],'environment':r['environment']}))
"""
        quality = json.loads(docker("run", "--pull", "never", "--platform", "linux/amd64", "--rm", "--network", "none", "--read-only",
                                   "--tmpfs", "/tmp:rw,noexec,nosuid,size=128m",
                                   runtime_image, "python", "-c", quality_code))
        report["quality"] = quality
        checks["reference_quality_in_networkless_image"] = True
        create_owned_volume(volume)
        volume_created = True
        container_id = docker("create", "--pull", "never", "--platform", "linux/amd64", "--name", name, "--network", "bridge",
               "--publish", "127.0.0.1::8915", "--mount", f"type=volume,src={volume},dst=/app/.local",
               "--read-only", "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m,mode=1777",
               "--cap-drop", "ALL", "--security-opt", "no-new-privileges:true",
               "--pids-limit", "128", "--memory", "512m", "--cpus", "1", runtime_image)
        require(bool(re.fullmatch(r"[0-9a-f]{64}", container_id)), "Unexpected owned runtime ID")
        if binding is not None:
            require_container_manifest(container_id, binding["image_manifest_digest"])
            checks["runtime_manifest_verified_before_start"] = True
        docker("start", container_id)
        port = docker("port", container_id, "8915/tcp")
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
        docker("restart", "--time", "20", container_id)
        if binding is not None:
            require_container_manifest(container_id, binding["image_manifest_digest"])
            checks["runtime_manifest_retained_after_restart"] = True
        # Docker can assign a different ephemeral host port after restart.
        port = docker("port", container_id, "8915/tcp")
        assert port.startswith("127.0.0.1:") and "\n" not in port
        base = "http://" + port
        wait_ready(base)
        report["observed_restart_to_readiness_seconds"] = round(time.monotonic() - restart_start, 3)
        with urlopen(base + "/api/cases", timeout=5) as response:
            cases = json.load(response)
        checks["case_survives_container_restart"] = any(row["id"] == case["id"] and row["note"] == "Disposable packaging restart check" for row in cases["cases"])
        deadline = time.monotonic() + 35
        while time.monotonic() < deadline:
            health = docker("inspect", "--format", "{{.State.Health.Status}}", container_id)
            if health == "healthy":
                break
            time.sleep(.3)
        checks["docker_liveness_healthy"] = health == "healthy"
        checks["read_only_application_source"] = docker("exec", container_id, "python", "-c",
            "import os; assert not os.access('/app/securecloud/app.py',os.W_OK); print('yes')") == "yes"
        checks["all_checks_passed"] = all(checks.values())
        if not checks["all_checks_passed"]:
            raise RuntimeError("One or more container checks failed")
        completed = True
    finally:
        checks["owned_runtime_resources_removed"] = cleanup_owned(container_id, volume if volume_created else None)
        checks["all_checks_passed"] = completed and all(value for key, value in checks.items() if key != "all_checks_passed")
        report["passed"] = checks["all_checks_passed"]
        report["packaging_hashes"] = {
            path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
            for path in ["Dockerfile", ".dockerignore", "compose.yaml",
                         "packaging/requirements-linux-amd64-py312.lock", "packaging/wheels-linux-amd64-py312.json",
                         "scripts/lock_dependencies.py", "scripts/verify_dependencies.py", "scripts/audit_dependencies.py",
                         "scripts/container_context.py", "scripts/verify_container.py",
                         ".github/workflows/container-reference.yml", "scripts/verify_image_provenance.py"]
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
        with args.output.open("x", encoding="utf-8", newline="\n") as output:
            output.write(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
