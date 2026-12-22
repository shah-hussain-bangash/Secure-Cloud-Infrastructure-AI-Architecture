"""Exercise the PostgreSQL image with owned disposable Docker resources only."""
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic, sleep
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]


def command(*args, input_text=None, check=True):
    result = subprocess.run(["docker", *args], input=input_text, capture_output=True, text=True, timeout=180)
    if check and result.returncode:
        # Driver/server stderr can contain connection details: never publish it.
        raise RuntimeError("Disposable Docker operation failed: " + args[0])
    return result


def main():
    import jwt
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.hazmat.primitives import serialization
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("Use a new result path")
    toolchain = json.loads((ROOT / "packaging/postgres-lab-image.json").read_text())
    database_image = toolchain["image"]
    if not re.fullmatch(r"postgres:18-bookworm@sha256:[a-f0-9]{64}", database_image):
        raise ValueError("Review the pinned disposable database image")
    command("pull", database_image)
    checks = {}
    timings = {}
    owned = []
    completed = False
    run_id = uuid4().hex[:12]
    app_name = "securecloud-pg-app-" + run_id
    db_name = "securecloud-pg-db-" + run_id
    report = {"classification": "disposable_postgres_image_acceptance",
              "recorded_at": datetime.now(timezone.utc).isoformat(),
              "source_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "checks": checks, "observed_seconds": timings, "production_ready": False}

    def require(name, value):
        checks[name] = bool(value)
        if not value:
            raise RuntimeError("PostgreSQL image check failed: " + name)

    def create(*arguments):
        identifier = command("create", "--label", "securecloud.disposable=" + run_id, *arguments).stdout.strip()
        if not re.fullmatch(r"[a-f0-9]{64}", identifier):
            raise RuntimeError("Unexpected Docker container identity")
        owned.append(identifier)
        command("start", identifier)
        return identifier

    try:
        image = json.loads(command("image", "inspect", args.image).stdout)[0]
        report["image_id"] = image["Id"]
        report["database_image"] = database_image
        require("runtime_uid_non_root", image["Config"]["User"] == "10001:10001")
        inventory_code = """import importlib.metadata as m,json,os
from pathlib import Path
from securecloud.review_package import snapshot
files,_,cid,_=snapshot(Path('/app'))
extra={'packaging/requirements-linux-amd64-py312.lock','packaging/wheels-linux-amd64-py312.json','packaging/requirements-postgres-linux-amd64-py312.lock','packaging/wheels-postgres-linux-amd64-py312.json','scripts/postgres_runtime.py'}
actual={p.relative_to('/app').as_posix() for p in Path('/app').rglob('*') if p.is_file()}
assert actual==set(files)|extra
rows=json.loads(Path('/app/packaging/wheels-postgres-linux-amd64-py312.json').read_text())['distributions']
observed={d.metadata['Name'].lower().replace('_','-'):d.version for d in m.distributions() if d.metadata['Name'].lower()!='pip'}
assert observed=={row['name']:row['version'] for row in rows}
assert os.getuid()==10001
print(json.dumps({'selected_source_id':cid,'selected_files':len(files),'distributions':len(observed)}))
"""
        report["inventory"] = json.loads(command("run", "--rm", "--network", "none", "--read-only",
            "--tmpfs", "/tmp:rw,nosuid,noexec,size=64m", args.image, "python", "-c", inventory_code).stdout)
        require("exact_source_and_22_distribution_inventory", report["inventory"]["distributions"] == 22)
        rejected = command("run", "--rm", "--network", "none", args.image, "python", "-c",
                           "from scripts.postgres_runtime import create_app; create_app()", check=False)
        require("missing_bearer_configuration_fails_closed", rejected.returncode != 0
                and "requires bearer authentication" in rejected.stderr)
        with TemporaryDirectory(prefix="securecloud-pg-secrets-") as directory:
            scratch = Path(directory)
            def file(name, text):
                path = scratch / name
                path.write_text(text, encoding="utf-8")
                path.chmod(0o444)
                return path
            db_password = secrets.token_urlsafe(32)
            app_password = secrets.token_urlsafe(32)
            password_path = file("database-password", db_password)
            url_path = file("application-url", "postgresql://securecloud_app:" + app_password +
                            "@127.0.0.1:5432/securecloud?sslmode=disable")
            key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
            public_path = file("public-key.pem", key.public_key().public_bytes(
                serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo).decode())

            def mount(path, target):
                return ("--mount", "type=bind,src=" + str(path) + ",dst=" + target + ",readonly")

            db_id = create("--name", db_name, "--network", "bridge", "--publish", "127.0.0.1::8915",
                "--memory", "512m", "--cpus", "1", "--pids-limit", "128",
                "--tmpfs", "/var/lib/postgresql:rw,nosuid,size=256m,mode=1777",
                *mount(password_path, "/run/secrets/database-password"),
                "--env", "POSTGRES_USER=lab_owner", "--env", "POSTGRES_DB=securecloud",
                "--env", "POSTGRES_PASSWORD_FILE=/run/secrets/database-password",
                database_image, "-c", "shared_buffers=16MB", "-c", "max_connections=20")
            # The image init phase has a Unix-socket-only temporary server.
            # Wait for final TCP service, not that intermediate initialization server.
            deadline = monotonic() + 45
            while monotonic() < deadline:
                if command("exec", db_id, "pg_isready", "-h", "127.0.0.1", "-U", "lab_owner", "-d", "securecloud", check=False).returncode == 0:
                    break
                sleep(.3)
            else:
                raise RuntimeError("Disposable PostgreSQL did not become ready")
            sql = ("CREATE ROLE securecloud_app LOGIN PASSWORD '" + app_password + "' NOSUPERUSER NOCREATEDB NOCREATEROLE;\n"
                   "GRANT CONNECT ON DATABASE securecloud TO securecloud_app;\n"
                   "GRANT USAGE,CREATE ON SCHEMA public TO securecloud_app;\n")
            command("exec", "-i", db_id, "psql", "-v", "ON_ERROR_STOP=1", "-U", "lab_owner", "-d", "securecloud", input_text=sql)
            role = command("exec", db_id, "psql", "-At", "-U", "lab_owner", "-d", "securecloud", "-c",
                "SELECT rolsuper OR rolcreatedb OR rolcreaterole FROM pg_roles WHERE rolname='securecloud_app'").stdout.strip()
            require("runtime_role_has_no_server_admin_or_role_creation", role == "f")
            environment = ["--env", "SECURECLOUD_AUTH_MODE=bearer",
                "--env", "SECURECLOUD_WORKSPACE_ID=generated-container",
                "--env", "SECURECLOUD_AUTH_PUBLIC_KEY_FILE=/run/secrets/public-key.pem",
                "--env", "SECURECLOUD_AUTH_ISSUER=urn:securecloud:container-lab",
                "--env", "SECURECLOUD_AUTH_AUDIENCE=container-lab",
                "--env", "SECURECLOUD_DATABASE_URL_FILE=/run/secrets/application-url",
                "--env", "SECURECLOUD_ALLOW_EXTERNAL_CONNECTIONS=true"]
            app_id = create("--name", app_name, "--network", "container:" + db_id,
                "--read-only", "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m,mode=1777",
                "--cap-drop", "ALL", "--security-opt", "no-new-privileges:true",
                "--memory", "512m", "--cpus", "1", "--pids-limit", "128",
                *mount(url_path, "/run/secrets/application-url"),
                *mount(public_path, "/run/secrets/public-key.pem"),
                *environment, args.image)

            def base():
                port = command("port", db_id, "8915/tcp").stdout.strip()
                if not re.fullmatch(r"127\.0\.0\.1:\d+", port):
                    raise RuntimeError("HTTP must be bound only to loopback")
                return "http://" + port

            def headers(role="analyst", request_key=None):
                now = datetime.now(timezone.utc)
                token = jwt.encode({"sub": "generated-" + role, "roles": [role], "iss": "urn:securecloud:container-lab",
                    "aud": "container-lab", "workspace_id": "generated-container",
                    "iat": now, "exp": now + timedelta(minutes=5)}, key, algorithm="RS256")
                values = {"Authorization": "Bearer " + token}
                if request_key:
                    values["Idempotency-Key"] = request_key
                return values

            def request(path, auth=None, payload=None):
                values = {"Content-Type": "application/json", **(auth or {})}
                data = None if payload is None else json.dumps(payload).encode()
                try:
                    with urlopen(Request(base() + path, headers=values, data=data), timeout=10) as response:
                        return response.status, json.load(response)
                except HTTPError as error:
                    try:
                        body = json.loads(error.read())
                    except ValueError:
                        body = {}
                    return error.code, body

            def ready():
                deadline = monotonic() + 45
                while monotonic() < deadline:
                    try:
                        status, body = request("/api/operations/readiness", headers("viewer"))
                        if status == 200 and body.get("ready_for_local_reference"):
                            return body
                    except (OSError, ValueError):
                        pass
                    sleep(.3)
                raise RuntimeError("Authenticated PostgreSQL application did not become ready")

            readiness = ready()
            require("authenticated_postgres_readiness", readiness["database"]["kind"] == "postgresql")
            require("providers_disconnected", not readiness["model_connected"] and not readiness["cloud_connected"])
            require("anonymous_api_denied", request("/api/cases")[0] == 401)
            payload = {"event_id": "EVT-DEMO-02", "note": "Generated PostgreSQL container acceptance"}
            require("viewer_write_denied", request("/api/cases", headers("viewer"), payload)[0] == 403)
            actor = headers(request_key="generated-container-retry")
            status, case = request("/api/cases", actor, payload)
            require("authenticated_case_created", status == 201)
            require("idempotent_case_replay", request("/api/cases", actor, payload) == (200, case))
            started = monotonic()
            command("restart", "--time", "20", app_id)
            ready()
            timings["app_restart_to_authenticated_readiness"] = round(monotonic() - started, 3)
            require("receipt_survives_app_restart", request("/api/cases", actor, payload) == (200, case))
            command("pause", db_id)
            try:
                status, body = request("/api/operations/readiness", headers("viewer"))
                require("database_outage_not_ready", status == 503 and not body.get("ready_for_local_reference", True))
            finally:
                command("unpause", db_id)
            started = monotonic()
            ready()
            timings["database_unpause_to_authenticated_readiness"] = round(monotonic() - started, 3)
            require("receipt_survives_database_outage", request("/api/cases", actor, payload) == (200, case))
            read_only = command("exec", app_id, "python", "-c",
                "import os; assert not os.access('/app/securecloud/app.py',os.W_OK); print('read-only')").stdout.strip()
            require("application_source_read_only", read_only == "read-only")
            report["database_version"] = command("exec", db_id, "postgres", "--version").stdout.strip()
            completed = True
    finally:
        cleanup = True
        for identifier in reversed(owned):
            command("unpause", identifier, check=False)
            cleanup = command("rm", "--force", "--volumes", identifier, check=False).returncode == 0 and cleanup
        checks["owned_containers_removed"] = cleanup
        report["input_sha256"] = {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in (
            "Dockerfile.postgres", "Dockerfile.postgres.dockerignore", "scripts/postgres_runtime.py",
            "packaging/requirements-postgres-linux-amd64-py312.lock", "packaging/wheels-postgres-linux-amd64-py312.json",
            "packaging/postgres-lab-image.json", "scripts/verify_postgres_container.py")}
        report["passed"] = completed and bool(checks) and all(checks.values())
        report["limitations"] = [
            "Synthetic loopback Docker lab, not Azure or NAWA deployment, TLS, enterprise identity or production acceptance.",
            "Pinned-key test identities are generated in memory; secret files exist only in a temporary private host directory.",
            "Database runtime role can create application tables in its dedicated schema; separate migration/runtime roles remain future work.",
            "Database state uses disposable tmpfs; restart check restarts only the application. This is not durable database recovery.",
            "DB outage uses pause/unpause without a network-partition, process crash, failed rollout or backup-restore claim.",
            "One CPU / 512MiB / 128 PID limits per container are configured, not a capacity benchmark.",
            "Cancellation/restart observations are not RPO/RTO or service objectives. DB transport TLS is disabled only inside the shared isolated namespace.",
            "No OS vulnerability gate, image provenance/signature, cloud identity, live model or release acceptance is established."
        ]
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
