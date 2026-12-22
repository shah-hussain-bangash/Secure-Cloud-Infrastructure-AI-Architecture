"""Real Nginx proxy test against a controlled backend; never starts or claims NAWA."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
from time import monotonic, sleep
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]


def docker(*args, check=True):
    result = subprocess.run(["docker", *args], capture_output=True, text=True, timeout=240)
    if check and result.returncode:
        raise RuntimeError("Controlled proxy Docker operation failed: " + args[0])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("Use a new result path")
    images = json.loads((ROOT / "workloads/nawa/test-images.json").read_text())
    name = "nawa-proxy-fixture-" + uuid4().hex[:12]
    backend_tag, web_tag, worker_tag = name + "-backend", name + "-web", name + "-worker"
    checks, owned = {}, []
    complete = False
    record = {"classification": "controlled_nawa_hosting_proxy_adapters", "checks": checks,
              "recorded_at": datetime.now(timezone.utc).isoformat(),
              "source_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "fixture_backend": True, "fixture_worker": True, "actual_nawa_image_integrated": False, "azure_deployed": False}

    def require(key, condition):
        checks[key] = bool(condition)
        if not condition:
            raise RuntimeError("Controlled proxy check failed: " + key)

    def create(*arguments):
        identifier = docker("create", "--label", "nawa.controlled-fixture=" + name, *arguments).stdout.strip()
        if not re.fullmatch("[a-f0-9]{64}", identifier):
            raise RuntimeError("Unexpected owned container ID")
        owned.append(identifier)
        docker("start", identifier)
        return identifier

    try:
        for image in (images["python"], images["nginx"]):
            require("pinned_test_images", "@sha256:" in image)
            docker("pull", image)
        docker("build", "--platform", "linux/amd64", "-f", "workloads/nawa/Dockerfile.fixture",
               "--build-arg", "TEST_PYTHON_IMAGE=" + images["python"], "-t", backend_tag, ".")
        docker("build", "--platform", "linux/amd64", "-f", "workloads/nawa/Dockerfile.web",
               "--build-arg", "NAWA_WEB_IMAGE=" + images["nginx"], "-t", web_tag, ".")
        docker("build", "--platform", "linux/amd64", "-f", "workloads/nawa/Dockerfile.worker",
               "--build-arg", "NAWA_API_IMAGE=" + images["python"], "-t", worker_tag, ".")
        writable = ("--tmpfs", "/var/cache/nginx:rw,nosuid,size=16m,uid=101,gid=101",
                    "--tmpfs", "/var/run:rw,nosuid,size=16m,uid=101,gid=101",
                    "--tmpfs", "/tmp:rw,nosuid,size=32m,mode=1777")
        tested = docker("run", "--rm", "--network", "none", "--read-only", "--user", "101:101",
                        *writable, web_tag, "nginx", "-t", check=False)
        if tested.returncode:
            # This controlled image has no credentials; publish only its Nginx config error.
            diagnostic = next((line for line in tested.stderr.splitlines() if "[emerg]" in line), "no Nginx emergency diagnostic")
            raise RuntimeError("Controlled Nginx configuration rejected: " + diagnostic)
        require("nginx_config_valid_without_docker_dns", tested.returncode == 0)
        backend = create("--name", name + "-backend", "--network", "bridge", "--publish", "127.0.0.1::8080",
                         "--read-only", "--tmpfs", "/tmp:rw,nosuid,size=16m,mode=1777",
                         "--cap-drop", "ALL", "--security-opt", "no-new-privileges:true",
                         "--memory", "128m", "--cpus", ".25", backend_tag)
        web = create("--name", name + "-web", "--network", "container:" + backend,
                     "--read-only", "--user", "101:101", *writable,
                     "--cap-drop", "ALL", "--security-opt", "no-new-privileges:true",
                     "--memory", "128m", "--cpus", ".25", web_tag)
        child_code = "from pathlib import Path; import time\np=Path('/tmp/nawa-worker-heartbeat')\nwhile True:\n p.touch(); time.sleep(.1)"
        boot = ("import runpy,sys; ns=runpy.run_path('/opt/nawa-platform/worker_supervisor.py'); "
                "raise SystemExit(ns['run']([sys.executable,'-c'," + repr(child_code) + "]))")
        worker = create("--name", name + "-worker", "--network", "container:" + backend,
                        "--read-only", "--user", "10001:10001",
                        "--tmpfs", "/tmp:rw,nosuid,size=16m,mode=1777", "--cap-drop", "ALL",
                        "--security-opt", "no-new-privileges:true", "--memory", "128m", "--cpus", ".25",
                        worker_tag, "python", "-c", boot)
        worker_deadline = monotonic() + 20
        while monotonic() < worker_deadline:
            result = docker("exec", worker, "python", "-c",
                            "from urllib.request import urlopen; assert urlopen('http://127.0.0.1:8001/health/ready',timeout=2).status==200",
                            check=False)
            if result.returncode == 0:
                break
            sleep(.2)
        else:
            raise RuntimeError("Controlled worker HTTP adapter did not become ready")
        require("worker_overlay_fixture_http_readiness", True)
        docker("stop", "--time", "5", worker)
        require("worker_overlay_sigterm_exit_clean", docker("wait", worker).stdout.strip() == "0")
        address = docker("port", backend, "8080/tcp").stdout.strip()
        require("loopback_http_only", bool(re.fullmatch(r"127\.0\.0\.1:\d+", address)))
        def request(path):
            request = Request("http://" + address + path, headers={
                "Host": "nawa.example.invalid", "X-Forwarded-Proto": "http",
                "X-Forwarded-For": "generated-untrusted-client-value"})
            try:
                with urlopen(request, timeout=5) as response:
                    return response.status, response.headers, response.read()
            except HTTPError as error:
                return error.code, error.headers, error.read()
        deadline = monotonic() + 30
        while monotonic() < deadline:
            try:
                if request("/health/ready")[0] == 200:
                    break
            except OSError:
                pass
            sleep(.2)
        else:
            raise RuntimeError("Controlled proxy did not become ready")
        for path in ("/api/fixture?version=generated", "/auth/callback", "/health/ready"):
            status, headers, raw = request(path)
            body = json.loads(raw)
            require("route_forwarded:" + path.split("?")[0], status == 200 and body["fixture_backend"] and body["path"] == path)
            require("trusted_scheme_header:" + path.split("?")[0], body["forwarded_proto"] == "https")
            require("client_forwarded_chain_replaced:" + path.split("?")[0], body["forwarded_for"] != "generated-untrusted-client-value")
        status, headers, raw = request("/api/denied")
        require("upstream_error_status_preserved", status == 401)
        require("correlation_header_preserved", headers["X-Correlation-ID"] == "generated-proxy-fixture")
        require("security_response_headers", headers["X-Frame-Options"] == "DENY" and headers["X-Content-Type-Options"] == "nosniff")
        status, headers, raw = request("/documents")
        require("spa_fallback_separate_from_api", status == 200 and "text/html" in headers["Content-Type"])
        docker("exec", backend, "python", "-c", "from pathlib import Path; Path('/tmp/unavailable').touch()")
        require("readiness_failure_preserved", request("/health/ready")[0] == 503)
        require("liveness_stays_distinct", request("/health/live")[0] == 200)
        started = monotonic()
        docker("exec", backend, "python", "-c", "from pathlib import Path; Path('/tmp/unavailable').unlink()")
        require("readiness_recovers", request("/health/ready")[0] == 200)
        record["controlled_readiness_recovery_seconds"] = round(monotonic() - started, 3)
        record["web_overlay_image_id"] = json.loads(docker("image", "inspect", web_tag).stdout)[0]["Id"]
        complete = True
    finally:
        cleanup = True
        for identifier in reversed(owned):
            cleanup = docker("rm", "--force", "--volumes", identifier, check=False).returncode == 0 and cleanup
        checks["owned_fixture_containers_removed"] = cleanup
        record["passed"] = complete and all(checks.values())
        record["inputs_sha256"] = {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in (
            "workloads/nawa/nginx.conf", "workloads/nawa/proxy-headers.conf", "workloads/nawa/Dockerfile.web",
            "workloads/nawa/Dockerfile.web.dockerignore", "workloads/nawa/Dockerfile.worker",
            "workloads/nawa/Dockerfile.worker.dockerignore", "workloads/nawa/worker_supervisor.py",
            "workloads/nawa/test-images.json", "scripts/verify_nawa_proxy.py")}
        record["limitations"] = [
            "Real Nginx runs against a synthetic Python backend and generic static index; the worker overlay supervises a synthetic heartbeat child, not NAWA.",
            "Header/status/route tests do not validate OIDC, cookies, authorization, tenant permissions, OCR, database or cloud behavior.",
            "HTTPS forwarded scheme assumes a separately verified TLS-only ingress; no TLS handshake is exercised.",
            "Original forwarded client chains are replaced; the actual Azure client-IP/rate-limit policy requires integration review.",
            "Recovery timing is one controlled readiness-flag transition, not application RTO or dependency restoration.",
            "No image OS scan, signed provenance, registry promotion or deployment authorization is included."
        ]
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(record, indent=2) + "\n")
    print(json.dumps(record))
    return 0 if record["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
