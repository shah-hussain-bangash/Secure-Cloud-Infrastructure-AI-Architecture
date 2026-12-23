"""Build/rehearse the pinned private NAWA source locally; publish sanitized metadata only."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import ipaddress
import os
from pathlib import Path
import platform
import re
import secrets
import socket
import subprocess
from time import monotonic, sleep
from urllib.request import urlopen
from uuid import uuid4
try:
    from scripts.nawa_runner import require_runner
    from scripts.verify_nawa_dependency_alignment import verify_checkout, verify_baked_locks
    from scripts.verify_nawa_database_patch import validate_patch as validate_database_patch, package_versions, restore_database
except ModuleNotFoundError:
    from nawa_runner import require_runner
    from verify_nawa_dependency_alignment import verify_checkout, verify_baked_locks
    from verify_nawa_database_patch import validate_patch as validate_database_patch, package_versions, restore_database

ROOT = Path(__file__).resolve().parents[1]
BOOTSTRAP = "import json,sys\nbundle=json.load(sys.stdin)\nnamespace={\"__name__\":\"upstream_rehearsal\"}\nexec(compile(bundle[\"source\"],\"upstream-rehearsal\",\"exec\"),namespace)\nhttpx=namespace[\"httpx\"]\noptions={\"base_url\":\"http://127.0.0.1:8080\",\"trust_env\":False,\"headers\":{\"Origin\":bundle[\"origin\"],\"Host\":bundle[\"origin\"].split(\"://\",1)[1]}}\nif bundle[\"phase\"]==\"exercise\":\n    with httpx.Client(**options) as analyst,httpx.Client(**options) as reviewer,httpx.Client(**options) as other,httpx.Client(**options) as anonymous,httpx.Client(**options) as admin:\n        receipt=namespace[\"exercise\"](analyst,reviewer,other,anonymous,admin)\n    print(json.dumps({\"workflow_verified\":True,\"receipt\":receipt,\"milliseconds\":receipt[\"milliseconds\"]}))\nelse:\n    with httpx.Client(**options) as reviewer:\n        namespace[\"sign_in\"](reviewer,\"reviewer\")\n        namespace[\"verify_report\"](reviewer,bundle[\"receipt\"])\n    print(json.dumps({\"persisted_report_and_originals_verified\":True}))\n"


def need(condition, code):
    if not condition:
        raise RuntimeError(code)


def selection(contract, revision, tree_blobs, dirty):
    need(revision == contract["source"]["revision"], "private_source_revision_mismatch")
    need(not dirty, "private_source_requires_clean_checkout")
    for item in contract["source"]["files"]:
        need(tree_blobs.get(item["path"]) == item["git_blob_sha"], "private_source_file_pin_mismatch")
    return True


def check_images(expected, services):
    need(set(services) == {"api", "web", "worker", "db"}, "unexpected_service_inventory")
    for role, row in services.items():
        need(row["image_id"] == expected[role], "runtime_image_identity_mismatch")
        if role in {"api", "worker", "web"}:
            need(type(row["uid"]) is int and row["uid"] > 0, "application_not_nonroot")
    need(services["api"]["uid"] == services["worker"]["uid"] == 10001, "api_worker_uid_mismatch")
    return True


def choose_subnet(prefixes):
    occupied = [ipaddress.ip_network(value, strict=False) for value in prefixes if value != "0.0.0.0/0"]
    candidates = [f"10.253.{part}.0/28" for part in range(240, 256)]
    candidates += ["172.31.240.0/28", "192.168.254.0/28"]
    for value in candidates:
        network = ipaddress.ip_network(value)
        if not any(network.overlaps(other) for other in occupied if other.version == 4):
            return value
    raise RuntimeError("no_nonoverlapping_owned_lab_subnet")


def overlay_lineage(base_layers, overlay_layers):
    need(bool(base_layers) and overlay_layers[:len(base_layers)] == base_layers
         and len(overlay_layers) > len(base_layers), "overlay_base_layers_mismatch")
    return True


def image_metadata(item):
    return {"image_id": item["Id"], "configured_user": item.get("Config", {}).get("User", ""),
            "os": item["Os"], "architecture": item["Architecture"]}


PUBLIC_SOURCE = "https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture"
PRIVATE_SOURCE = "https://github.com/shah-hussain-bangash/nawa-document-intelligence"
PATCH_VERSION = "2.15.1"


def image_build_sources(receipt):
    if receipt.get("image_build_sources"):
        return json.loads(json.dumps(receipt["image_build_sources"]))
    worker_revision = receipt.get("candidate", {}).get("baseline_runtime_revision", receipt["infrastructure_revision"])
    return {"api": {"revision": receipt["source_revision"], "repository": PRIVATE_SOURCE},
            "web": {"revision": receipt["infrastructure_revision"], "repository": PUBLIC_SOURCE},
            "worker": {"revision": worker_revision, "repository": PUBLIC_SOURCE}, "db": None}


def reuse_images(receipt, source_revision, candidate=None, api_candidate=None, worker_candidate=None, db_candidate=None):
    need(receipt.get("passed") is True and receipt.get("hosting_overlays_exercised") is True,
         "successful_overlay_receipt_required")
    need(receipt["source_revision"] == source_revision and set(receipt["images"]) == {"api", "web", "worker", "db"},
         "reuse_source_or_role_mismatch")
    need(receipt.get("checks") and all(receipt["checks"].values()), "incomplete_reuse_receipt")
    need(bool(api_candidate) == bool(worker_candidate), "api_and_worker_patch_must_be_paired")
    changes = {role: value for role, value in (("web", candidate), ("api", api_candidate), ("worker", worker_candidate), ("db", db_candidate)) if value}
    need(changes, "candidate_image_required")
    images = json.loads(json.dumps(receipt["images"]))
    for role in images:
        need(re.fullmatch(r"sha256:[a-f0-9]{64}", images[role]["image_id"]) is not None, "invalid_reused_image_id")
    for role, value in changes.items():
        need(re.fullmatch(r"sha256:[a-f0-9]{64}", value) is not None, "candidate_must_be_local_immutable_image_id")
        images[role]["image_id"] = value
    return images


def verify_python_patch(before, after):
    need(before["application_manifest_sha256"] == after["application_manifest_sha256"]
         and before["application_file_count"] == after["application_file_count"], "candidate_changed_application_files")
    original, patched = dict(before["distributions"]), dict(after["distributions"])
    need(original.pop("pyjwt") == "2.13.0" and patched.pop("pyjwt") == PATCH_VERSION, "unexpected_pyjwt_patch_versions")
    need(original == patched, "candidate_changed_unrelated_distribution_versions")
    need(after["valid_token_roundtrip"] is True, "patched_library_functional_check_failed")
    return {"application_manifest_sha256": after["application_manifest_sha256"],
            "application_file_count": after["application_file_count"], "other_distribution_versions_unchanged": True,
            "changed_distribution": {"name": "PyJWT", "from": "2.13.0", "to": PATCH_VERSION},
            "valid_token_roundtrip": True}


PYTHON_AUDIT = r"""
import hashlib,importlib.metadata,json,pathlib,re,secrets,time,sys
files=sorted(p for p in pathlib.Path('/app').rglob('*') if p.is_file())
lock=pathlib.Path('/app/requirements.lock')
lock_sha=hashlib.sha256(lock.read_text().encode()).hexdigest()
if sys.argv[1:]==['--aligned-source-lock']: files.remove(lock)
else: assert not sys.argv[1:]
adapter=pathlib.Path('/opt/nawa-worker-supervisor.py')
if adapter.is_file(): files.append(adapter)
digest=hashlib.sha256()
for p in files:
    digest.update(str(p).encode()+b'\0')
    with p.open('rb') as stream:
        while chunk:=stream.read(1048576): digest.update(chunk)
distributions={}
for item in importlib.metadata.distributions():
    name=re.sub(r'[-_.]+','-',item.metadata['Name']).lower()
    assert name not in distributions, 'duplicate_distribution'
    distributions[name]=item.version
roundtrip=False
if distributions.get('pyjwt')=='2.15.1':
    import jwt
    now=int(time.time())
    claims={'sub':'synthetic-reference','iss':'https://issuer.invalid','aud':'local-reference','iat':now,'exp':now+60}
    key=secrets.token_bytes(32)
    token=jwt.encode(claims,key,algorithm='HS256')
    decoded=jwt.decode(token,key,algorithms=['HS256'],issuer=claims['iss'],audience=claims['aud'])
    assert decoded==claims
    roundtrip=True
print(json.dumps({'application_manifest_sha256':digest.hexdigest(),'application_file_count':len(files),
                  'distributions':distributions,'valid_token_roundtrip':roundtrip,'runtime_lock_sha256':lock_sha}))
"""



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--hosting-overlays", action="store_true", help="Integrate platform overlays in a local shared network namespace")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--reuse-images", type=Path, help="Reuse exact images from a successful local overlay receipt")
    parser.add_argument("--web-image", help="Immutable replacement web image; payload/config must match the receipt")
    parser.add_argument("--api-image", help="Immutable API dependency-patch candidate; pair with --worker-image")
    parser.add_argument("--worker-image", help="Immutable worker dependency-patch candidate")
    parser.add_argument("--aligned-source", action="store_true", help="Verify the exact owning-source PyJWT pin/lock transition for native API/worker builds")
    parser.add_argument("--db-image", help="Immutable bounded PostgreSQL helper/OS candidate; requires a private helper build receipt")
    parser.add_argument("--database-build-receipt", type=Path)
    args = parser.parse_args()
    need(bool(args.db_image) == bool(args.database_build_receipt), "database_candidate_requires_build_receipt")
    need(not args.aligned_source or (args.reuse_images and args.api_image and args.worker_image), "aligned_source_requires_paired_candidates_and_baseline")
    need(not args.output.exists(), "use_new_output_path")
    need(bool(args.reuse_images) == bool(args.web_image or args.api_image or args.worker_image or args.db_image), "reuse_and_candidates_must_be_supplied_together")
    need(not args.reuse_images or args.hosting_overlays, "reuse_requires_shared_network_overlays")
    runner_preflight = require_runner(ROOT / ".local")
    source = args.source.resolve()
    contract = json.loads((ROOT / "workloads/nawa/contract.json").read_text())
    local = ROOT / ".local"
    local.mkdir(exist_ok=True)
    private = local / ("nawa-source-" + uuid4().hex)
    private.mkdir(mode=0o700)
    if os.name == "nt":
        principal = subprocess.check_output(["whoami"], text=True).strip()
        acl = subprocess.run(["icacls", str(private), "/inheritance:r", "/grant:r", principal + ":(OI)(CI)F"],
                             capture_output=True, text=True)
        need(acl.returncode == 0, "private_work_directory_acl_failed")
    password = secrets.token_hex(24)
    sequence = 0
    def command(arguments, *, cwd=None, input_text=None, timeout=300):
        nonlocal sequence
        sequence += 1
        result = subprocess.run(list(map(str, arguments)), cwd=cwd, input=input_text,
                                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
        log = (result.stdout + "\n" + result.stderr).replace(password, "<redacted>")
        (private / ("operation-" + str(sequence) + ".log")).write_text(log, encoding="utf-8")
        need(result.returncode == 0, "private_operation_failed_" + str(sequence))
        return result.stdout.strip()
    def git(*arguments):
        return command(["git", "-C", source, *arguments], timeout=60)
    revision = git("rev-parse", "HEAD")
    blobs = {}
    for item in contract["source"]["files"]:
        row = git("ls-tree", "HEAD", "--", item["path"])
        need(bool(row), "private_source_file_missing")
        blobs[item["path"]] = row.split()[2]
    selection(contract, revision, blobs, git("status", "--porcelain", "--untracked-files=normal"))
    alignment = verify_checkout(source, revision) if args.aligned_source else None
    started = monotonic()
    project = "nawa-source-" + uuid4().hex[:12]
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    origin = "http://localhost:" + str(port)
    env_file, override = private / "compose.env", private / "bounded.json"
    tags = {"api": project + "-api:review", "worker": project + "-api:review", "web": project + "-web:review"}
    services = {
        "api": {"image": tags["api"], "mem_limit": "1g", "cpus": 1, "pids_limit": 128, "restart": "no"},
        "worker": {"image": tags["worker"], "mem_limit": "1g", "cpus": 1, "pids_limit": 128, "restart": "no"},
        "web": {"image": tags["web"], "mem_limit": "256m", "cpus": 0.25, "pids_limit": 128, "restart": "no"},
        "db": {"mem_limit": "512m", "cpus": 0.5, "pids_limit": 128, "restart": "no"}}
    override.write_text(json.dumps({"services": services}), encoding="utf-8")
    compose_args = ["docker", "compose", "--project-name", project, "--env-file", env_file,
                    "-f", source / "portal/compose.yaml", "-f", override]
    def compose(*arguments, timeout=300):
        return command([*compose_args, *arguments], timeout=timeout)
    def docker(*arguments, input_text=None, timeout=300):
        return command(["docker", *arguments], input_text=input_text, timeout=timeout)
    def image(reference):
        item = json.loads(docker("image", "inspect", reference))[0]
        return image_metadata(item)
    client_name = project + "-client"
    def phase(label):
        print(json.dumps({"phase": label}), flush=True)
    checks = {}
    report = {"classification": "actual_private_nawa_local_image_rehearsal", "runner_preflight": runner_preflight,
              "recorded_utc": datetime.now(timezone.utc).isoformat(), "source_revision": revision,
              "infrastructure_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "source_file_blobs": blobs, "checks": checks, "deployment_authorized": False,
              "registry_promotion_verified": False, "source_business_logic_copied_to_infrastructure": False,
              "hosting_overlays_exercised": args.hosting_overlays}
    if args.hosting_overlays:
        report["classification"] = "actual_private_nawa_local_hosting_overlays"
    resources_started = False
    complete = False
    try:
        env_file.write_text("POSTGRES_PASSWORD=" + password + "\nNAWA_LOCAL_PORT=" + str(port) + "\n", encoding="utf-8")
        env_file.chmod(0o600)
        prefixes = []
        for identifier in docker("network", "ls", "--quiet").split():
            configs = json.loads(docker("network", "inspect", "--format", "{{json .IPAM.Config}}", identifier))
            prefixes.extend(row["Subnet"] for row in (configs or []) if row.get("Subnet"))
        if os.name == "nt":
            routes = json.loads(command(["powershell", "-NoProfile", "-Command",
                "ConvertTo-Json -Compress -InputObject @(Get-NetRoute -AddressFamily IPv4 | Select-Object -ExpandProperty DestinationPrefix)"]))
            prefixes.extend(routes)
        else:
            routes = json.loads(command(["ip", "-j", "-4", "route", "show", "table", "all"]))
            prefixes.extend(row["dst"] for row in routes if row.get("dst") not in (None, "default"))
        subnet = choose_subnet(prefixes)
        override_model = {"services": services, "networks": {"default": {"ipam": {"config": [{"subnet": subnet}]}}}}
        override.write_text(json.dumps(override_model), encoding="utf-8")
        checks["dedicated_subnet_overlap_checked"] = True
        phase("configuration")
        compose("config", "--quiet")
        report["tools"] = {"host_python": platform.python_version(), "host_os": platform.platform(),
                           "docker_server": docker("version", "--format", "{{.Server.Version}}"),
                           "compose": docker("compose", "version", "--short")}
        if args.reuse_images:
            phase("reusing_recorded_images_with_bounded_candidates")
            previous = json.loads(args.reuse_images.read_text(encoding="utf-8"))
            images = reuse_images(previous, alignment["baseline_source_revision"] if alignment else revision,
                                  args.web_image, args.api_image, args.worker_image, args.db_image)
            for role in images:
                actual = image(images[role]["image_id"])
                need(actual["image_id"] == images[role]["image_id"] and actual["os"] == "linux"
                     and actual["architecture"] == "amd64", "reused_image_identity_mismatch")
                images[role].update(actual)
            def web_payload(reference):
                code = ("find /usr/share/nginx/html -type f -exec sha256sum {} \\; ; "
                        "sha256sum /etc/nginx/nginx.conf /etc/nginx/conf.d/default.conf "
                        "/etc/nginx/conf.d/nawa-proxy-headers.inc")
                manifest = docker("run", "--rm", "--name", client_name,
                    "--label", "securecloud.local-project=" + project, "--network", "none",
                    "--read-only", "--cap-drop", "ALL", "--security-opt", "no-new-privileges:true",
                    "--memory", "128m", "--cpus", "0.5", "--pids-limit", "64",
                    "--entrypoint", "/bin/sh", reference, "-ec", code)
                rows = sorted(manifest.splitlines())
                need(len(rows) >= 4, "web_payload_manifest_empty")
                return "\n".join(rows)
            # Include early disposable audit clients in finally cleanup if a timeout occurs.
            resources_started = True
            before_payload = web_payload(previous["images"]["web"]["image_id"])
            need(web_payload(images["web"]["image_id"]) == before_payload, "candidate_changed_frontend_or_proxy_configuration")
            report["candidate"] = {"baseline_web_image_id": previous["images"]["web"]["image_id"],
                "candidate_web_image_id": images["web"]["image_id"], "baseline_runtime_revision": previous["infrastructure_revision"],
                "payload_and_proxy_manifest_sha256": hashlib.sha256(before_payload.encode()).hexdigest(),
                "unchanged_roles": [role for role in images if images[role]["image_id"] == previous["images"][role]["image_id"]],
                "baseline_images": previous["images"], "baseline_image_build_sources": image_build_sources(previous)}
            report["image_build_sources"] = image_build_sources(previous)
            for role in images:
                if images[role]["image_id"] != previous["images"][role]["image_id"]:
                    report["image_build_sources"][role] = {"revision": report["infrastructure_revision"], "repository": PUBLIC_SOURCE}
            if alignment:
                report["source_dependency_alignment"] = alignment
                report["image_build_sources"]["api"] = {"revision": revision, "repository": PRIVATE_SOURCE}
            if args.api_image:
                patch_results = {}
                for role in ("api", "worker"):
                    baseline = previous["images"][role]["image_id"]
                    selected = images[role]["image_id"]
                    before = json.loads(docker("image", "inspect", baseline))[0]
                    after = json.loads(docker("image", "inspect", selected))[0]
                    if not alignment:
                        overlay_lineage(before["RootFS"]["Layers"], after["RootFS"]["Layers"])
                    for field in ("User", "Cmd", "Entrypoint", "WorkingDir", "Env"):
                        need(before["Config"].get(field) == after["Config"].get(field), "patch_changed_runtime_contract")
                    def python_audit(reference, *arguments):
                        return docker("run", "--rm", "--name", client_name,
                            "--label", "securecloud.local-project=" + project, "--network", "none",
                            "--read-only", "--cap-drop", "ALL", "--security-opt", "no-new-privileges:true",
                            "--memory", "256m", "--cpus", "0.5", "--pids-limit", "64",
                            "--entrypoint", "python", reference, "-B", *arguments)
                    audit_options = ["--aligned-source-lock"] if alignment else []
                    old = json.loads(python_audit(baseline, "-c", PYTHON_AUDIT, *audit_options))
                    new = json.loads(python_audit(selected, "-c", PYTHON_AUDIT, *audit_options))
                    if alignment:
                        verify_baked_locks(alignment, old, new)
                    patch_results[role] = verify_python_patch(old, new)
                    python_audit(selected, "-m", "pip", "check")
                    patch_results[role]["pip_dependency_check_passed"] = True
                report["candidate"]["python_patch"] = patch_results
                checks["api_worker_application_and_other_distribution_versions_unchanged"] = True
                checks["pyjwt_patch_roundtrip_and_installed_dependency_checks"] = True
            if args.db_image:
                baseline = previous["images"]["db"]["image_id"]
                selected = images["db"]["image_id"]
                old_image = json.loads(docker("image", "inspect", baseline))[0]
                new_image = json.loads(docker("image", "inspect", selected))[0]
                overlay_lineage(old_image["RootFS"]["Layers"], new_image["RootFS"]["Layers"])
                for field in ("User", "Cmd", "Entrypoint", "WorkingDir", "Env"):
                    need(old_image["Config"].get(field) == new_image["Config"].get(field), "database_runtime_contract_changed")
                def database_audit(reference):
                    def run(code):
                        return docker("run", "--rm", "--name", client_name,
                            "--label", "securecloud.local-project=" + project, "--network", "none",
                            "--read-only", "--cap-drop", "ALL", "--cap-add", "SETUID", "--cap-add", "SETGID",
                            "--security-opt", "no-new-privileges:true", "--memory", "128m", "--cpus", "0.5",
                            "--pids-limit", "64", "--entrypoint", "/bin/sh", reference, "-ec", code)
                    value = {"local_manifest": run("find /usr/local -type f ! -path /usr/local/bin/gosu -exec sha256sum {} \\; | sort"),
                             "packages": package_versions(run("apk info -v")), "postgres_version": run("postgres --version"),
                             "gosu_version": run("gosu --version"), "gosu_sha256": run("sha256sum /usr/local/bin/gosu").split()[0]}
                    need(run("gosu postgres id -u") == "70" and run("gosu postgres id -g") == "70",
                         "database_privilege_drop_failed")
                    return value
                build = json.loads(args.database_build_receipt.read_text(encoding="utf-8"))
                report["candidate"]["database_patch"] = validate_database_patch(
                    database_audit(baseline), database_audit(selected), build)
                checks["database_engine_entrypoint_and_unrelated_packages_preserved"] = True
                checks["database_helper_artifact_and_privilege_drop_verified"] = True
            checks["native_candidates_bound_to_aligned_source" if alignment else "recorded_images_reused_without_application_rebuild"] = True
            checks["web_payload_and_proxy_configuration_unchanged"] = True
        else:
            phase("actual_private_images_building")
            compose("build", "api", "web", timeout=1200)
            phase("images_built")
            images = {}
            for role in ("api", "web"):
                item = json.loads(docker("image", "inspect", tags[role]))[0]
                images[role] = {"image_id": item["Id"], "configured_user": item["Config"]["User"],
                                "os": item["Os"], "architecture": item["Architecture"]}
                need(item["Os"] == "linux" and item["Architecture"] == "amd64", "unexpected_image_platform")
            images["worker"] = dict(images["api"])
            if args.hosting_overlays:
                phase("building_actual_application_overlays")
                report["upstream_images"] = {role: dict(images[role]) for role in ("api", "web")}
                inputs = ["workloads/nawa/" + value for value in (
                    "Dockerfile.web", "Dockerfile.web.dockerignore", "Dockerfile.worker",
                    "Dockerfile.worker.dockerignore", "nginx.conf", "nginx-main.conf",
                    "proxy-headers.conf", "worker_supervisor.py")]
                report["overlay_inputs_sha256"] = {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in inputs}
                for role, source_role, argument in (("web", "web", "NAWA_WEB_IMAGE"), ("worker", "api", "NAWA_API_IMAGE")):
                    # Unique owned local tags are build selectors, never registry release references.
                    before = json.loads(docker("image", "inspect", tags[source_role]))[0]
                    need(before["Id"] == report["upstream_images"][source_role]["image_id"], "overlay_base_changed_before_build")
                    target = project + "-" + role + "-overlay:review"
                    docker("build", "--pull=false", "--build-arg", argument + "=" + tags[source_role],
                           "-f", ROOT / ("workloads/nawa/Dockerfile." + role), "-t", target, ROOT, timeout=600)
                    after = json.loads(docker("image", "inspect", tags[source_role]))[0]
                    built = json.loads(docker("image", "inspect", target))[0]
                    need(after["Id"] == before["Id"], "overlay_base_changed_during_build")
                    overlay_lineage(before["RootFS"]["Layers"], built["RootFS"]["Layers"])
                    images[role] = image(target)
                checks["actual_overlay_base_layer_binding"] = True
        if args.hosting_overlays:
            # The API anchors the replica network; only the web port is published.
            topology = private / "shared-network.yaml"
            topology.write_text(
                "services:\n  api:\n    ports:\n      - \"127.0.0.1:" + str(port) + ":8080\"\n"
                "  web:\n    ports: !reset []\n    network_mode: service:api\n"
                "  worker:\n    ports: !reset []\n    network_mode: service:api\n"
                "    command: [\"python\", \"/opt/nawa-worker-supervisor.py\"]\n"
                "    healthcheck:\n      test: [\"CMD\", \"python\", \"-c\", "
                "'import urllib.request; urllib.request.urlopen(\"http://127.0.0.1:8001/health/ready\", timeout=2)']\n"
                "      interval: 2s\n      timeout: 3s\n      retries: 60\n      start_period: 10s\n", encoding="utf-8")
            compose_args.extend(["-f", topology])
        if not args.reuse_images:
            docker("pull", "postgres:17-alpine")
            db_image = json.loads(docker("image", "inspect", "postgres:17-alpine"))[0]
            images["db"] = {"image_id": db_image["Id"], "repo_digests": db_image.get("RepoDigests", [])}
        report["images"] = images
        for role in services:
            services[role]["image"] = images[role]["image_id"]
            services[role]["pull_policy"] = "never"
        override.write_text(json.dumps(override_model), encoding="utf-8")
        if not args.reuse_images:
            checks["actual_private_api_and_web_images_built"] = True
        resources_started = True
        phase("owned_stack_starting")
        compose("up", "-d", "--no-build", "--pull", "never", "--wait", "--wait-timeout", "180", timeout=300)
        phase("owned_stack_ready")
        bound = {}
        ids = {}
        for role in services:
            identifier = compose("ps", "--quiet", role)
            need(bool(re.fullmatch(r"[a-f0-9]{64}", identifier)), "unexpected_owned_container_identity")
            item = json.loads(docker("container", "inspect", identifier))[0]
            need(item["Config"]["Labels"].get("com.docker.compose.project") == project, "container_ownership_mismatch")
            ids[role] = identifier
            bound[role] = {"image_id": item["Image"]}
            if role != "db":
                bound[role]["uid"] = int(docker("exec", identifier, "id", "-u"))
        checks["owned_images_and_runtime_uids"] = check_images({r: images[r]["image_id"] for r in services}, bound)
        if args.hosting_overlays:
            for role in ("web", "worker"):
                item = json.loads(docker("container", "inspect", ids[role]))[0]
                need(item["HostConfig"]["NetworkMode"] == "container:" + ids["api"], "replica_network_not_shared")
                need(not item["HostConfig"].get("PortBindings"), "sidecar_port_published")
            checks["shared_replica_network_namespace"] = True
        binding = compose("port", "api" if args.hosting_overlays else "web", "8080")
        need(binding == "127.0.0.1:" + str(port), "web_must_be_loopback_only")
        checks["loopback_only_published_web"] = True
        api_env = dict(value.split("=", 1) for value in json.loads(docker("container", "inspect", ids["api"]))[0]["Config"]["Env"] if "=" in value)
        checks["synthetic_extractive_queued_mode"] = (
            api_env.get("AUTH_MODE") == "demo" and api_env.get("MODEL_MODE") == "extractive"
            and api_env.get("INLINE_INGESTION") == "false")
        need(checks["synthetic_extractive_queued_mode"], "unexpected_lab_workload_mode")
        rehearsal = (source / "portal/scripts/rehearse_quotation.py").read_text(encoding="utf-8")
        def exercise(step, receipt=None):
            bundle = {"source": rehearsal, "phase": step, "origin": origin, "receipt": receipt}
            output = docker("run", "--rm", "--name", client_name,
                "--label", "securecloud.local-project=" + project, "--pull", "never",
                "--network", "container:" + ids["api" if args.hosting_overlays else "web"],
                "--read-only", "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m,mode=1777",
                "--cap-drop", "ALL", "--security-opt", "no-new-privileges:true", "--memory", "512m",
                "--cpus", "0.5", "--pids-limit", "64", "--entrypoint", "python", "-i",
                images["api"]["image_id"], "-c", BOOTSTRAP, input_text=json.dumps(bundle), timeout=180)
            return json.loads(output)
        phase("authenticated_upstream_quotation_rehearsal")
        result = exercise("exercise")
        need(result.get("workflow_verified") is True, "upstream_workflow_not_verified")
        receipt = result["receipt"]
        (private / "synthetic-receipt.json").write_text(json.dumps(receipt), encoding="utf-8")
        checks["authenticated_bilingual_quotation_workflow"] = True
        report["observed_milliseconds"] = result["milliseconds"]
        if args.db_image:
            phase("quiesced_database_loss_and_fresh_restore")
            restored_started = monotonic()
            report["database_recovery"] = restore_database(
                docker, compose, override_model, override, project, ids["db"], private)
            compose("up", "-d", "--no-build", "--pull", "never", "--wait", "--wait-timeout", "180", timeout=240)
            for role in ids:
                ids[role] = compose("ps", "--quiet", role)
                info = json.loads(docker("container", "inspect", ids[role]))[0]
                need(info["Image"] == images[role]["image_id"], "restored_runtime_image_mismatch")
            status = docker("exec", ids["db"], "sh", "-ec", "grep '^Uid:' /proc/1/status")
            need(status.split()[1:] == ["70"] * 4, "database_server_must_run_nonroot")
            verified = exercise("verify", receipt)
            need(verified.get("persisted_report_and_originals_verified") is True, "restored_application_data_failed")
            checks["source_database_removed_and_empty_target_restored"] = True
            checks["restored_application_report_originals_and_access_verified"] = True
            checks["database_server_runs_as_postgres"] = True
            report["database_recovery"]["quiesce_backup_through_verified_application_seconds"] = round(monotonic() - restored_started, 3)
            fresh = exercise("exercise")
            need(fresh.get("workflow_verified") is True, "post_restore_new_work_failed")
            checks["new_authenticated_workflow_after_database_restore"] = True
        if args.hosting_overlays:
            def probe(path):
                code = ("import json,urllib.request,urllib.error\n"
                        "try:\n r=urllib.request.urlopen('http://127.0.0.1:8001/" + path + "',timeout=2); print(r.status)\n"
                        "except urllib.error.HTTPError as e: print(e.code)\n"
                        "except (OSError,urllib.error.URLError): print(0)\n")
                return int(docker("exec", ids["api"], "python", "-c", code))
            def wait_ready(seconds=45):
                deadline = monotonic() + seconds
                while monotonic() < deadline:
                    if probe("health/ready") == 200:
                        return
                    sleep(.5)
                raise RuntimeError("actual_worker_probe_recovery_timeout")
            def signal_child(action):
                # Discover only a direct child of this owned supervisor; never signal host processes.
                code = ("import os,pathlib,signal\n"
                        "found=[]\n"
                        "for entry in pathlib.Path('/proc').iterdir():\n"
                        " if entry.name.isdigit():\n"
                        "  try:\n"
                        "   status=(entry/'status').read_text(); cmd=(entry/'cmdline').read_bytes().split(b'\\x00')\n"
                        "   if 'PPid:\\t1\\n' in status and b'uae_ai.worker' in cmd: found.append(int(entry.name))\n"
                        "  except (OSError,ProcessLookupError): pass\n"
                        "assert len(found)==1, 'owned_worker_child_not_unique'\n"
                        "heartbeat=pathlib.Path(os.environ['WORKER_HEARTBEAT_FILE'])\n"
                        "action=" + repr(action) + "\n"
                        "if action=='pause':\n"
                        " os.kill(found[0],signal.SIGSTOP); os.utime(heartbeat,(1,1))\n"
                        "elif action=='resume': os.kill(found[0],signal.SIGCONT)\n"
                        "else:\n heartbeat.touch(); os.kill(found[0],signal.SIGKILL)\n")
                docker("exec", ids["worker"], "python", "-c", code)
            wait_ready()
            checks["actual_worker_http_probes_ready"] = probe("health/live") == 200
            phase("controlled_actual_worker_pause")
            signal_child("pause")
            need(probe("health/ready") == 503, "paused_stale_worker_still_ready")
            checks["paused_worker_stale_heartbeat_not_ready"] = True
            resumed = monotonic()
            signal_child("resume")
            wait_ready()
            report["worker_resume_to_ready_seconds"] = round(monotonic() - resumed, 3)
            checks["actual_heartbeat_recovers_after_resume"] = True
            phase("controlled_actual_worker_child_exit")
            failed = monotonic()
            signal_child("kill")
            deadline = monotonic() + 30
            while monotonic() < deadline:
                state = json.loads(docker("container", "inspect", ids["worker"]))[0]["State"]
                if not state["Running"]:
                    break
                sleep(.2)
            need(not state["Running"] and state["ExitCode"] == 1, "supervisor_masked_actual_child_exit")
            need(probe("health/ready") == 0, "dead_worker_probe_still_serving")
            checks["actual_child_exit_fails_supervisor_despite_fresh_heartbeat"] = True
            # Reads must remain consistent while the worker is down.
            need(exercise("verify", receipt).get("persisted_report_and_originals_verified") is True,
                 "report_unavailable_during_worker_outage")
            checks["report_and_originals_readable_during_worker_outage"] = True
            compose("up", "-d", "--no-deps", "--no-build", "--pull", "never", "--wait",
                    "--wait-timeout", "120", "worker", timeout=180)
            wait_ready()
            new_work = exercise("exercise")
            need(new_work.get("workflow_verified") is True, "worker_failed_to_process_after_recovery")
            checks["new_authenticated_bilingual_workflow_after_worker_failure"] = True
            report["worker_failure_to_new_verified_workflow_seconds"] = round(monotonic() - failed, 3)
            phase("graceful_actual_worker_stop")
            stopped = monotonic()
            compose("stop", "--timeout", "30", "worker", timeout=60)
            state = json.loads(docker("container", "inspect", ids["worker"]))[0]["State"]
            need(not state["Running"] and state["ExitCode"] == 0, "actual_worker_graceful_stop_failed")
            checks["actual_worker_sigterm_supervisor_exit_zero"] = True
            report["worker_graceful_stop_seconds"] = round(monotonic() - stopped, 3)
        phase("controlled_api_worker_restart")
        restart_started = monotonic()
        if args.hosting_overlays:
            # Rejoin the anchor namespace when recycling the shared local replica.
            compose("stop", "--timeout", "30", "web", "worker", timeout=90)
            compose("restart", "--timeout", "20", "api")
            report["restart_scope"] = "api_anchor_restart_then_web_worker_namespace_rejoin"
        else:
            compose("restart", "--timeout", "20", "api", "worker")
        compose("up", "-d", "--no-build", "--pull", "never", "--wait", "--wait-timeout", "120", timeout=180)
        verified = exercise("verify", receipt)
        need(verified.get("persisted_report_and_originals_verified") is True, "post_restart_data_verification_failed")
        checks["persisted_approved_report_and_originals_after_restart"] = True
        report["restart_to_verified_report_seconds"] = round(monotonic() - restart_started, 3)
        queue = json.loads(compose("exec", "-T", "worker", "python", "-m", "uae_ai.worker_status", "queue"))
        report["worker_queue_integer_observations"] = {k: v for k, v in queue.items() if type(v) is int and re.fullmatch(r"[a-z_]{1,48}", k)}
        checks["worker_queue_command_succeeded"] = True
        checks["source_checkout_remained_clean"] = not git("status", "--porcelain", "--untracked-files=normal")
        need(checks["source_checkout_remained_clean"], "private_checkout_changed")
        report["runtime_uids"] = {r: bound[r]["uid"] for r in ("api", "web", "worker")}
        complete = True
    finally:
        phase("owned_cleanup")
        cleaned = True
        if resources_started:
            try:
                clients = docker("ps", "-aq", "--filter", "label=securecloud.local-project=" + project).split()
                for identifier in clients:
                    docker("rm", "-f", identifier)
                compose("down", "--volumes", "--remove-orphans", timeout=180)
                remaining = docker("ps", "-aq", "--filter", "label=com.docker.compose.project=" + project)
                volumes = docker("volume", "ls", "-q", "--filter", "label=com.docker.compose.project=" + project)
                networks = docker("network", "ls", "-q", "--filter", "label=com.docker.compose.project=" + project)
                clients = docker("ps", "-aq", "--filter", "label=securecloud.local-project=" + project)
                cleaned = not remaining and not volumes and not networks and not clients
            except Exception:
                cleaned = False
        (private / "database.dump").unlink(missing_ok=True)
        if args.db_image:
            checks["private_database_backup_removed"] = not (private / "database.dump").exists()
        env_file.unlink(missing_ok=True)
        checks["owned_stack_volumes_and_network_removed"] = cleaned
        checks["generated_credential_file_removed"] = not env_file.exists()
        report["passed"] = complete and all(checks.values())
        report["elapsed_seconds"] = round(monotonic() - started, 3)
        report["limitations"] = [
            "Actual private NAWA source and images, but local synthetic demo sessions, not Azure, OIDC or enterprise acceptance.",
            "Two upstream application images and three application services; Container Apps overlays and registry promotion are not exercised.",
            "Mutable upstream base tags and unpinned APT selections remain; local image IDs are fixed for execution, not reproducible registry release references.",
            "Restart occurs after the generated workflow; no in-flight worker lease recovery, off-host restore or RPO/RTO is established.",
            "Private source/build/rehearsal diagnostics remain under ignored private scratch and are not published; generated credentials are redacted from those logs.",
            "New local application images/build cache remain for private review; no registry push or global prune occurs.",
            "No fresh OS vulnerability scan of these NAWA images or model-quality acceptance is claimed."]
        if args.reuse_images:
            report["limitations"].append("Only explicit immutable candidate roles are replaced; application file hashes, other installed dependency versions and reused image IDs are checked. Native source alignment, when exercised, is recorded separately; this does not clear advisory, provenance, identity or cloud release gates.")
        if args.db_image:
            report["limitations"].append("Database restore is a quiesced synthetic logical backup on the same host and PostgreSQL engine; no off-host durability, PITR, interrupted writes or production RPO/RTO is established.")
        if args.hosting_overlays:
            report["limitations"][1] = "Actual web/worker overlays run in a local shared network namespace; Azure and promoted registry images are not exercised."
            report["limitations"].append("Worker pause/child exit occur while idle after workflow completion; no interrupted-job lease recovery or network/TLS/OIDC acceptance is claimed.")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as file:
            json.dump(report, file, indent=2)
        print(json.dumps(report), flush=True)
    need(report["passed"], "actual_private_nawa_rehearsal_failed")


if __name__ == "__main__":
    main()
