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

from scripts.observe_readiness import probe as readiness_observation
from scripts.readiness_checkpoint import checkpoint as local_checkpoint
from securecloud.readiness_alert import ReadinessAlert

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
    scratch = None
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

    def remove_owned(identifier):
        if identifier not in owned:
            raise RuntimeError("Recovery can remove only this run's created container IDs")
        command("rm", "--force", "--volumes", identifier)
        owned.remove(identifier)
        return command("inspect", identifier, check=False).returncode != 0


    try:
        image = json.loads(command("image", "inspect", args.image).stdout)[0]
        runtime_image = image["Id"]
        report["image_id"] = runtime_image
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
            "--tmpfs", "/tmp:rw,nosuid,noexec,size=64m", runtime_image, "python", "-c", inventory_code).stdout)
        require("exact_source_and_22_distribution_inventory", report["inventory"]["distributions"] == 22)
        rejected = command("run", "--rm", "--network", "none", runtime_image, "python", "-c",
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

            def new_database(name):
                return create("--name", name, "--network", "bridge", "--publish", "127.0.0.1::8915",
                    "--memory", "512m", "--cpus", "1", "--pids-limit", "128",
                    "--tmpfs", "/var/lib/postgresql:rw,nosuid,size=256m,mode=1777",
                    *mount(password_path, "/run/secrets/database-password"),
                    "--env", "POSTGRES_USER=lab_owner", "--env", "POSTGRES_DB=securecloud",
                    "--env", "POSTGRES_PASSWORD_FILE=/run/secrets/database-password",
                    database_image, "-c", "shared_buffers=16MB", "-c", "max_connections=20")
            def database_ready(identifier):
                # The image init phase has a Unix-socket-only temporary server.
                # Wait for final TCP service, not that intermediate initialization server.
                deadline = monotonic() + 45
                while monotonic() < deadline:
                    if command("exec", identifier, "pg_isready", "-h", "127.0.0.1", "-U", "lab_owner", "-d", "securecloud", check=False).returncode == 0:
                        break
                    sleep(.3)
                else:
                    raise RuntimeError("Disposable PostgreSQL did not become ready")
            sql = ("CREATE ROLE securecloud_app LOGIN PASSWORD '" + app_password + "' NOSUPERUSER NOCREATEDB NOCREATEROLE;\n"
                   "GRANT CONNECT ON DATABASE securecloud TO securecloud_app;\n"
                   "GRANT USAGE,CREATE ON SCHEMA public TO securecloud_app;\n")
            def provision_role(identifier):
                command("exec", "-i", identifier, "psql", "-v", "ON_ERROR_STOP=1", "-U", "lab_owner", "-d", "securecloud", input_text=sql)
                role = command("exec", identifier, "psql", "-At", "-U", "lab_owner", "-d", "securecloud", "-c",
                    "SELECT rolsuper OR rolcreatedb OR rolcreaterole FROM pg_roles WHERE rolname='securecloud_app'").stdout.strip()
                require("runtime_role_has_no_server_admin_or_role_creation", role == "f")
            db_id = new_database(db_name)
            database_ready(db_id)
            provision_role(db_id)
            environment = ["--env", "SECURECLOUD_AUTH_MODE=bearer",
                "--env", "SECURECLOUD_AUTH_PUBLIC_KEY_FILE=/run/secrets/public-key.pem",
                "--env", "SECURECLOUD_AUTH_ISSUER=urn:securecloud:container-lab",
                "--env", "SECURECLOUD_AUTH_AUDIENCE=container-lab",
                "--env", "SECURECLOUD_DATABASE_URL_FILE=/run/secrets/application-url",
                "--env", "SECURECLOUD_ALLOW_EXTERNAL_CONNECTIONS=true"]
            def new_application(name, database_id, workspace_id="generated-container"):
                return create("--name", name, "--network", "container:" + database_id,
                    "--read-only", "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m,mode=1777",
                    "--cap-drop", "ALL", "--security-opt", "no-new-privileges:true",
                    "--memory", "512m", "--cpus", "1", "--pids-limit", "128",
                    *mount(url_path, "/run/secrets/application-url"),
                    *mount(public_path, "/run/secrets/public-key.pem"),
                    *environment, "--env", "SECURECLOUD_WORKSPACE_ID=" + workspace_id, runtime_image)

            app_id = new_application(app_name, db_id)

            def base():
                port = command("port", db_id, "8915/tcp").stdout.strip()
                if not re.fullmatch(r"127\.0\.0\.1:\d+", port):
                    raise RuntimeError("HTTP must be bound only to loopback")
                return "http://" + port

            observed_request_ids = {}
            all_request_ids = set()
            issued_tokens = []
            log_checkpoints = {}
            private_sentinel = "generated-private-observation-" + run_id

            def headers(role="analyst", request_key=None):
                now = datetime.now(timezone.utc)
                token = jwt.encode({"sub": "generated-" + role, "roles": [role], "iss": "urn:securecloud:container-lab",
                    "aud": "container-lab", "workspace_id": "generated-container",
                    "iat": now, "exp": now + timedelta(minutes=5)}, key, algorithm="RS256")
                issued_tokens.append(token)
                values = {"Authorization": "Bearer " + token}
                if request_key:
                    values["Idempotency-Key"] = request_key
                return values

            def capture_request_id(response, status):
                remember_request_id(response.headers.get("X-Request-ID", ""), status)

            def remember_request_id(identifier, status):
                require("api_response_ids_are_server_generated_and_unique",
                    bool(re.fullmatch(r"[a-f0-9]{32}", identifier)) and identifier not in all_request_ids)
                all_request_ids.add(identifier)
                observed_request_ids[identifier] = status

            def verify_request_events(identifier, checkpoint):
                logs = command("logs", identifier)
                text = logs.stdout + "\n" + logs.stderr
                records = []
                for line in text.splitlines():
                    try:
                        value = json.loads(line)
                    except ValueError:
                        continue
                    if isinstance(value, dict) and value.get("event") in {"api_response_headers", "api_pre_header_failure"}:
                        records.append(value)
                require(checkpoint + "_structured_log_shape", bool(records) and all(
                    set(row) == {"event", "observed_at", "request_id", "route_template", "method", "status", "header_duration_ms"}
                    and datetime.fromisoformat(row["observed_at"]).utcoffset() == timedelta(0)
                    and isinstance(row["header_duration_ms"], (int, float)) and row["header_duration_ms"] >= 0
                    for row in records))
                by_id = {row["request_id"]: row for row in records}
                require(checkpoint + "_response_log_correlation", bool(observed_request_ids)
                    and len(by_id) == len(records) and all(
                    request_id in by_id and by_id[request_id]["status"] == status
                    for request_id, status in observed_request_ids.items()))
                require(checkpoint + "_request_logs_omit_private_values", all(value not in text
                    for value in [private_sentinel, db_password, app_password, *issued_tokens]))
                log_checkpoints[checkpoint] = len(observed_request_ids)
                observed_request_ids.clear()

            def request(path, auth=None, payload=None, method=None):
                values = {"Content-Type": "application/json", **(auth or {})}
                data = None if payload is None else json.dumps(payload).encode()
                try:
                    with urlopen(Request(base() + path, headers=values, data=data, method=method), timeout=10) as response:
                        capture_request_id(response, response.status)
                        return response.status, json.load(response)
                except HTTPError as error:
                    capture_request_id(error, error.code)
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

            alert = ReadinessAlert(fire_after=2, resolve_after=2)
            alert_samples = {name: 0 for name in ("ready", "not_ready", "unreachable", "unknown")}
            alert_transitions = []
            def sample_alert(expected, state, phase, event=None, token=None):
                selected_token = token if token is not None else headers("viewer")["Authorization"].removeprefix("Bearer ")
                observed = readiness_observation(base(), token=selected_token, timeout=8)
                require("alert_transport_observation_matches_controlled_phase", observed["observation"] == expected)
                if observed["status"] is not None:
                    remember_request_id(observed["request_id"], observed["status"])
                result = alert.observe(observed["observation"])
                require("alert_transition_matches_controlled_phase", result["state"] == state and result["transition"] == event)
                alert_samples[observed["observation"]] += 1
                if result["transition"]:
                    alert_transitions.append({"phase": phase, "transition": result["transition"]})
                return result

            readiness = ready()
            require("authenticated_postgres_readiness", readiness["database"]["kind"] == "postgresql")
            require("providers_disconnected", not readiness["model_connected"] and not readiness["cloud_connected"])
            sample_alert("ready", "pending", "initial")
            initial_alert = sample_alert("ready", "healthy", "initial")
            require("initial_health_does_not_emit_recovery", initial_alert["resolved"] == 0)
            require("anonymous_api_denied", request("/api/cases")[0] == 401)
            require("client_correlation_value_is_not_reflected", request(
                "/api/health?generated_private=" + private_sentinel,
                {**headers("viewer"), "X-Request-ID": private_sentinel, "X-Private-Probe": private_sentinel})[0] == 200)
            payload = {"event_id": "EVT-DEMO-02", "note": "Generated PostgreSQL container acceptance " + private_sentinel}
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
                sample_alert("not_ready", "pending", "database_outage")
                sample_alert("not_ready", "firing", "database_outage", event="opened")
                uncertain = sample_alert("unknown", "unknown", "observer_access_denied", token="generated-invalid-observer-token")
                require("probe_access_failure_keeps_incident_active", uncertain["alert_active"] and uncertain["resolved"] == 0)
                repeated = sample_alert("not_ready", "firing", "database_outage")
                require("repeated_outage_does_not_duplicate_alert", repeated["opened"] == 1)
            finally:
                command("unpause", db_id)
            started = monotonic()
            ready()
            timings["database_unpause_to_authenticated_readiness"] = round(monotonic() - started, 3)
            require("receipt_survives_database_outage", request("/api/cases", actor, payload) == (200, case))
            sample_alert("ready", "recovering", "database_recovery")
            checkpoint_path = scratch / "observer-state.json"
            checkpoint_policy = {"origin": base(), "fire_after": 2, "resolve_after": 2}
            with local_checkpoint(checkpoint_path, **checkpoint_policy) as store:
                store.save(alert.checkpoint_state(), [])
            with local_checkpoint(checkpoint_path, **checkpoint_policy) as store:
                saved_alert, _ = store.load()
            alert = ReadinessAlert.from_checkpoint(saved_alert)
            require("checkpoint_reconstruction_retains_active_incident", alert.snapshot()["alert_active"]
                and alert.snapshot()["opened"] == 1 and alert.snapshot()["resolved"] == 0)
            require("checkpoint_reconstruction_discards_old_success_streak", alert.snapshot()["state"] == "unknown"
                and alert.snapshot()["consecutive_successes"] == 0)
            after_resume = sample_alert("ready", "recovering", "database_recovery_after_observer_resume")
            require("one_new_ready_sample_cannot_resolve_checkpointed_incident", after_resume["alert_active"])
            database_alert = sample_alert("ready", "healthy", "database_recovery", event="resolved")
            require("database_recovery_resolves_after_two_ready_samples", not database_alert["alert_active"])
            read_only = command("exec", app_id, "python", "-c",
                "import os; assert not os.access('/app/securecloud/app.py',os.W_OK); print('read-only')").stdout.strip()
            require("application_source_read_only", read_only == "read-only")
            report["database_version"] = command("exec", db_id, "postgres", "--version").stdout.strip()

            # All recovery inputs are generated inside this lab, never an existing DSN/backup.
            require("draft_created_for_restore", request("/api/cases/" + str(case["id"]) + "/drafts",
                    actor, method="POST")[0] == 201)
            require("draft_reviewed_for_restore", request("/api/cases/" + str(case["id"]) + "/drafts/1/review",
                    headers("reviewer"), {"decision": "accepted_demo", "rationale": "Generated recovery review"})[0] == 200)
            require("case_reviewed_for_restore", request("/api/cases/" + str(case["id"]) + "/demo-review",
                    headers("reviewer"), {"decision": "approved", "rationale": "Generated recovery review"})[0] == 200)
            audit_status, original_audit = request("/api/workflow-audit", headers("viewer"))
            require("source_audit_read_before_backup", audit_status == 200)

            tables = ("demo_workspace_binding", "demo_case", "demo_history", "demo_draft",
                      "demo_draft_decision", "demo_case_actor", "demo_draft_actor",
                      "demo_review_actor", "demo_case_request")
            def rows(identifier):
                # Identifiers are this fixed allowlist; generated values stay in memory only.
                query = "SELECT jsonb_build_object(" + ",".join(
                    "'" + table + "',(SELECT coalesce(jsonb_agg(to_jsonb(t) ORDER BY to_jsonb(t)::text),'[]'::jsonb) FROM public."
                    + table + " AS t)" for table in tables) + ")"
                return json.loads(command("exec", identifier, "psql", "-At", "-v", "ON_ERROR_STOP=1",
                    "-U", "lab_owner", "-d", "securecloud", "-c", query).stdout)

            # A changed workspace binding is a configuration rollout fault, not an
            # image/version rollback or a schema migration. Stop only our source app.
            verify_request_events(app_id, "before_rollout")
            before_rollout = rows(db_id)
            require("rollback_workload_all_nine_tables_populated", len(before_rollout) == 9 and all(before_rollout.values()))
            def sequences():
                return json.loads(command("exec", db_id, "psql", "-At", "-v", "ON_ERROR_STOP=1",
                    "-U", "lab_owner", "-d", "securecloud", "-c",
                    "SELECT coalesce(jsonb_agg(to_jsonb(s) ORDER BY sequencename),'[]'::jsonb) "
                    "FROM pg_sequences AS s WHERE schemaname='public'").stdout)
            before_sequences = sequences()
            require("rollback_workload_has_sequences", bool(before_sequences))
            rollout_started = monotonic()
            command("stop", "--time", "20", app_id)
            require("rollout_source_app_removed", remove_owned(app_id))
            sample_alert("unreachable", "pending", "application_removed")
            sample_alert("unreachable", "firing", "application_removed", event="opened")
            candidate = new_application(app_name + "-bad-config", db_id, "generated-container-wrong-target")
            require("failed_config_candidate_exact_image", command("inspect", "--format", "{{.Image}}", candidate).stdout.strip() == runtime_image)
            deadline = monotonic() + 20
            state = {}
            while monotonic() < deadline:
                state = json.loads(command("inspect", "--format", "{{json .State}}", candidate).stdout)
                if state.get("Status") == "exited":
                    break
                sleep(.2)
            diagnostics = command("logs", candidate, check=False)
            require("wrong_workspace_rollout_rejected", state.get("Status") == "exited"
                and isinstance(state.get("ExitCode"), int) and state["ExitCode"] != 0 and not state.get("OOMKilled")
                and "Database workspace binding does not match this deployment" in diagnostics.stdout + diagnostics.stderr)
            # Readiness must remain absent during the failed replacement, before recovery.
            try:
                failed_status, _ = request("/api/operations/readiness", headers("viewer"))
            except OSError:
                failed_status = None
            require("failed_rollout_readiness_absent", failed_status is None or failed_status >= 400)
            candidate_alert = sample_alert("unreachable", "firing", "rejected_configuration")
            require("observer_retains_incident_while_application_is_down", candidate_alert["alert_active"] and candidate_alert["opened"] == 2)
            require("failed_rollout_preserves_all_nine_tables", rows(db_id) == before_rollout)
            require("failed_rollout_preserves_sequences", sequences() == before_sequences)
            require("failed_rollout_candidate_removed", remove_owned(candidate))
            app_id = new_application(app_name + "-rollback", db_id)
            require("rollback_uses_previous_image", command("inspect", "--format", "{{.Image}}", app_id).stdout.strip() == runtime_image)
            rollback_ready = ready()
            sample_alert("ready", "recovering", "configuration_recovery")
            rollback_alert = sample_alert("ready", "healthy", "configuration_recovery", event="resolved")
            require("configuration_recovery_resolves_existing_observer_incident", rollback_alert["resolved"] == 2 and not rollback_alert["alert_active"])
            require("rollback_authenticated_readiness", rollback_ready["database"]["kind"] == "postgresql"
                and not rollback_ready["model_connected"] and not rollback_ready["cloud_connected"])
            require("rollback_anonymous_api_denied", request("/api/cases")[0] == 401)
            require("rollback_viewer_write_denied", request("/api/cases", headers("viewer"), payload)[0] == 403)
            require("rollback_original_receipt_replays", request("/api/cases", actor, payload) == (200, case))
            require("rollback_original_audit_preserved", request("/api/workflow-audit", headers("viewer")) == (200, original_audit))
            require("rollback_preserves_all_nine_tables", rows(db_id) == before_rollout)
            require("rollback_preserves_sequences", sequences() == before_sequences)
            rollback_actor = headers(request_key="generated-after-config-rollback")
            rollback_status, rollback_case = request("/api/cases", rollback_actor, payload)
            require("rollback_accepts_new_write", rollback_status == 201 and rollback_case.get("id") != case["id"])
            require("rollback_new_write_is_retry_safe", request("/api/cases", rollback_actor, payload) == (200, rollback_case))
            timings["failed_configuration_rollout_to_verified_recovery"] = round(monotonic() - rollout_started, 3)
            report["configuration_rollback"] = {"verified": True,
                "fault": "Replacement app configured for the wrong workspace on this run's existing populated database",
                "recovery": "Remove only the failed owned app; recreate the previously inspected image with the original configuration",
                "database_replaced": False, "schema_downgrade_tested": False, "image_version_rollback_tested": False,
                "tables_compared": len(before_rollout), "sequences_compared": len(before_sequences),
                "new_write_and_retry_verified": True, "zero_downtime_claimed": False}
            # The successful post-rollback write is part of the subsequent restore workload.
            audit_status, original_audit = request("/api/workflow-audit", headers("viewer"))
            require("post_rollback_audit_read_before_backup", audit_status == 200)
            verify_request_events(app_id, "after_rollback")

            recovery_started = monotonic()
            command("stop", "--time", "20", app_id)
            source_rows = rows(db_id)
            require("all_nine_source_tables_populated", len(source_rows) == 9 and all(source_rows.values()))
            report["recovery_workload"] = {"tables": len(tables),
                "source_rows_by_table": {table: len(value) for table, value in source_rows.items()},
                "backup_kind": "quiesced application, custom-format logical PostgreSQL dump",
                "failure": "remove only owned source application and database containers, including tmpfs data"}
            backup_started = monotonic()
            command("exec", db_id, "pg_dump", "-U", "lab_owner", "-d", "securecloud",
                    "--format=custom", "--no-owner", "--no-privileges", "--file=/tmp/recovery.dump")
            backup = scratch / "synthetic-recovery.dump"
            command("cp", db_id + ":/tmp/recovery.dump", str(backup))
            backup.chmod(0o600)
            require("backup_exported_to_private_directory", backup.is_file() and backup.stat().st_size > 0)
            backup_sha = hashlib.sha256(backup.read_bytes()).hexdigest()
            timings["logical_backup_and_private_copy"] = round(monotonic() - backup_started, 3)

            require("source_application_removed", remove_owned(app_id))
            loss_started = monotonic()
            require("source_database_removed", remove_owned(db_id))
            original_database_id = db_id
            db_id = new_database(db_name + "-restored")
            database_ready(db_id)
            provision_role(db_id)
            require("restore_uses_new_database_container", db_id != original_database_id)
            require("restore_database_initially_has_no_app_tables",
                    command("exec", db_id, "psql", "-At", "-U", "lab_owner", "-d", "securecloud", "-c",
                        "SELECT count(*) FROM information_schema.tables WHERE table_schema='public'").stdout.strip() == "0")
            bad_archive = scratch / "invalid-synthetic.dump"
            bad_archive.write_bytes(b"invalid synthetic archive\n")
            command("cp", str(bad_archive), db_id + ":/tmp/invalid.dump")
            require("invalid_archive_rejected", command("exec", db_id, "pg_restore", "--list",
                    "/tmp/invalid.dump", check=False).returncode != 0)
            command("cp", str(backup), db_id + ":/tmp/recovery.dump")
            copied_sha = command("exec", db_id, "sha256sum", "/tmp/recovery.dump").stdout.split()[0]
            require("archive_copy_integrity", copied_sha == backup_sha)
            restore_started = monotonic()
            command("exec", db_id, "pg_restore", "-U", "lab_owner", "-d", "securecloud",
                    "--role=securecloud_app", "--no-owner", "--no-privileges", "--no-comments", "--single-transaction",
                    "--exit-on-error", "/tmp/recovery.dump")
            timings["logical_restore_command"] = round(monotonic() - restore_started, 3)
            require("restored_nine_table_content_parity_before_app", rows(db_id) == source_rows)
            app_id = new_application(app_name + "-restored", db_id)
            require("restored_application_exact_image", command("inspect", "--format", "{{.Image}}",
                    app_id).stdout.strip() == runtime_image)
            ready()
            require("restored_anonymous_api_denied", request("/api/cases")[0] == 401)
            require("restored_viewer_write_denied", request("/api/cases", headers("viewer"), payload)[0] == 403)
            require("restored_receipt_replays_original_response", request("/api/cases", actor, payload) == (200, case))
            require("restored_audit_matches_source", request("/api/workflow-audit", headers("viewer")) == (200, original_audit))
            require("restored_content_unchanged_by_startup_and_replay", rows(db_id) == source_rows)
            after_actor = headers(request_key="generated-after-image-restore")
            new_status, new_case = request("/api/cases", after_actor, payload)
            require("restored_sequence_accepts_new_case", new_status == 201 and new_case.get("id") != case["id"])
            require("restored_new_write_is_retry_safe", request("/api/cases", after_actor, payload) == (200, new_case))
            timings["source_database_removal_to_verified_recovery"] = round(monotonic() - loss_started, 3)
            timings["application_quiesce_to_verified_recovery"] = round(monotonic() - recovery_started, 3)

            sample_alert("ready", "healthy", "after_planned_restore")
            final_alert = sample_alert("ready", "healthy", "after_planned_restore")
            require("planned_restore_does_not_invent_new_recovery_event", final_alert["opened"] == 2 and final_alert["resolved"] == 2)
            report["local_alert_exercise"] = {"verified": True, "final": alert.snapshot(),
                "observation_counts": alert_samples, "transitions": alert_transitions,
                "observer_survived_application_replacement": True,
                "checkpoint_reconstruction_during_database_recovery": True,
                "checkpoint_scope": "Actual local file round-trip and new engine in this host process; separate host CLI/process tests exercise OS process restart and killed-writer recovery.",
                "sampling_paused_during_planned_backup_restore": True,
                "scope": "Controlled local probe samples, two failures to open and two ready samples to resolve. No continuous coverage, persistence, notification delivery, timing objective or deployment acceptance."}
            verify_request_events(app_id, "after_restore")
            report["request_observation"] = {"verified": True,
                "response_log_matches_by_checkpoint": log_checkpoints,
                "client_supplied_id_ignored": True,
                "generated_private_values_absent_from_captured_logs": True,
                "raw_logs_retained": False,
                "scope": "Single application process JSON events through response headers; no body-completion, shipping, retention or distributed tracing acceptance."}
            report["recovery_verified"] = True
            completed = True
    finally:
        cleanup = True
        for identifier in reversed(owned):
            command("unpause", identifier, check=False)
            cleanup = command("rm", "--force", "--volumes", identifier, check=False).returncode == 0 and cleanup
        checks["owned_containers_removed"] = cleanup
        checks["private_host_directory_removed"] = scratch is None or not scratch.exists()
        report["input_sha256"] = {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in (
            "Dockerfile.postgres", "Dockerfile.postgres.dockerignore", "scripts/postgres_runtime.py",
            "packaging/requirements-postgres-linux-amd64-py312.lock", "packaging/wheels-postgres-linux-amd64-py312.json",
            "packaging/postgres-lab-image.json", "scripts/verify_postgres_container.py",
            "scripts/observe_readiness.py", "scripts/readiness_checkpoint.py", "securecloud/readiness_alert.py")}
        report["passed"] = completed and bool(checks) and all(checks.values())
        report["limitations"] = [
            "Synthetic loopback Docker lab, not Azure or NAWA deployment, TLS, enterprise identity or production acceptance.",
            "Pinned-key test identities are generated in memory; secret files exist only in a temporary private host directory.",
            "Database runtime role can create application tables in its dedicated schema; separate migration/runtime roles remain future work.",
            "Database state uses disposable tmpfs. Logical restore uses a new owned container after removing the source; persistent disks, remote backup storage, PITR and host loss are not tested.",
            "Wrong-workspace configuration rollout/recovery, pause/unpause and quiesced logical restore are exercised. Different image versions, schema downgrade, network partitions and abrupt in-flight writes are not.",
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
