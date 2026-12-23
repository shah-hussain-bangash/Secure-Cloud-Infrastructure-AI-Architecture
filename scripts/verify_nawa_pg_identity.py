"""Create only an owned native PostgreSQL cluster for reviewed private acceptance."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import sys
from time import monotonic
from uuid import uuid4

from scripts.verify_nawa_identity import child_environment, METADATA, summarize_junit, validate_selection

ROOT = Path(__file__).resolve().parents[1]


def need(condition, message):
    if not condition:
        raise RuntimeError(message)


def owned_path(root, target):
    root, target = Path(root).resolve(), Path(target).resolve()
    need(target != root and target.is_relative_to(root), "owned_path_escaped_private_directory")
    return target


def validate_candidate(plan, base, deployment, revision, ancestor, changes, blobs, dirty):
    need(plan["format_version"] == 1 and plan["classification"] == "owned_native_postgres_oidc_ordering"
         and plan["postgres_major"] == 18 and plan["repeats_per_order"] == 3
         and plan["scenarios"] == ["callback_first", "logout_first"]
         and plan["loopback_only"] is True and plan["deployment_authorized"] is False
         and plan["provider"] == "in_process_httpx_fixture", "postgres_identity_scope_mismatch")
    selected = plan["source"]
    need(selected["repository"] == deployment["source"]["repository"]
         and selected["lifecycle_revision"] == base["source"]["test_revision"]
         and revision == selected["test_revision"] and ancestor == selected["lifecycle_revision"] and not dirty,
         "postgres_identity_source_mismatch")
    path = selected["added_test_path"]
    need(path == "portal/tests/integration/test_oidc_postgres_ordering.py"
         and changes == ["A\t" + path], "postgres_candidate_must_only_add_reviewed_test")
    need(blobs.get(path) == selected["test_git_blob_sha"], "postgres_test_blob_mismatch")
    expected = {row["path"]: row["git_blob_sha"] for row in deployment["source"]["files"]}
    expected[base["source"]["added_test_path"]] = base["source"]["test_git_blob_sha"]
    expected[path] = selected["test_git_blob_sha"]
    need(blobs == expected, "postgres_reviewed_source_blobs_changed")
    return True


def validate_observation(observation, scenario):
    expected = (303, 204) if scenario == "callback_first" else (204, 403)
    need(scenario in ("callback_first", "logout_first")
         and observation["scenario"] == scenario
         and (observation["first_http_status"], observation["second_http_status"]) == expected
         and observation["postgres_lock_wait_observed"] is True
         and isinstance(observation["postgres_wait_event"], str) and bool(observation["postgres_wait_event"])
         and observation["matching_session_rows_after_logout"] == 0
         and all(observation[key] is True for key in ("unaffected_sessions_verified", "fresh_session_verified",
             "runtime_role_ddl_and_admin_flags_absent", "runtime_timeouts_verified")),
         "postgres_ordering_observation_failed")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--bin-dir", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--acceptance", choices=("identity-ordering", "logical-recovery", "worker-interruption", "database-tls"), default="identity-ordering")
    args = parser.parse_args()
    recovery, worker_plan, tls_plan, tls_profile = None, None, None, None
    if args.acceptance == "database-tls":
        tls_plan = json.loads((ROOT / "workloads/nawa/postgres-tls-acceptance.json").read_text())
    if args.acceptance in {"worker-interruption", "database-tls"}:
        worker_plan = json.loads((ROOT / "workloads/nawa/postgres-worker-acceptance.json").read_text())
    if args.acceptance in {"logical-recovery", "worker-interruption", "database-tls"}:
        recovery = json.loads((ROOT / "workloads/nawa/postgres-recovery-acceptance.json").read_text())
    need(not args.output.exists(), "use_new_output_path")
    plan = json.loads((ROOT / "workloads/nawa/postgres-identity-acceptance.json").read_text())
    base = json.loads((ROOT / "workloads/nawa/identity-acceptance.json").read_text())
    deployment = json.loads((ROOT / "workloads/nawa/contract.json").read_text())
    source = args.source.resolve()
    def git(*arguments):
        return subprocess.check_output(["git", "-C", str(source), *arguments], text=True, encoding="utf-8", timeout=30).strip()
    paths = [row["path"] for row in deployment["source"]["files"]] + [
        base["source"]["added_test_path"], plan["source"]["added_test_path"]]
    if recovery:
        paths.append(recovery["source"]["added_test_path"])
    if worker_plan:
        paths.append(worker_plan["source"]["added_test_path"])
    if tls_plan:
        paths.append(tls_plan["source"]["added_test_path"])
    blobs = {}
    for path in paths:
        row = git("ls-tree", "HEAD", "--", path)
        need(row, "reviewed_private_source_file_missing")
        blobs[path] = row.split()[2]
    lifecycle = plan["source"]["lifecycle_revision"]
    baseline_blobs = {path: value for path, value in blobs.items() if path not in {plan["source"]["added_test_path"], recovery["source"]["added_test_path"] if recovery else "", worker_plan["source"]["added_test_path"] if worker_plan else "", tls_plan["source"]["added_test_path"] if tls_plan else ""}}
    validate_selection(base, deployment, lifecycle, git("rev-parse", lifecycle + "^"),
                       git("diff", "--name-status", lifecycle + "^", lifecycle).splitlines(), baseline_blobs, "")
    ordering_blobs = {path: value for path, value in blobs.items()
                      if path not in {recovery["source"]["added_test_path"] if recovery else "", worker_plan["source"]["added_test_path"] if worker_plan else "", tls_plan["source"]["added_test_path"] if tls_plan else ""}}
    selected_revision = plan["source"]["test_revision"] if recovery else git("rev-parse", "HEAD")
    validate_candidate(plan, base, deployment, selected_revision,
                       git("merge-base", lifecycle, selected_revision),
                       git("diff", "--name-status", lifecycle, selected_revision).splitlines(),
                       ordering_blobs, git("status", "--porcelain", "--untracked-files=normal"))
    if recovery:
        from scripts.nawa_pg_recovery import validate_recovery_candidate
        recovery_blobs = {path: value for path, value in blobs.items()
                          if path not in {worker_plan["source"]["added_test_path"] if worker_plan else "", tls_plan["source"]["added_test_path"] if tls_plan else ""}}
        recovery_revision = recovery["source"]["test_revision"] if worker_plan else git("rev-parse", "HEAD")
        validate_recovery_candidate(recovery, plan, recovery_revision,
            git("merge-base", selected_revision, recovery_revision),
            git("diff", "--name-status", selected_revision, recovery_revision).splitlines(), recovery_blobs, ordering_blobs,
            git("status", "--porcelain", "--untracked-files=normal"))
        if worker_plan:
            from scripts.nawa_pg_worker import validate_worker_candidate
            worker_blobs = {path: value for path, value in blobs.items()
                            if not tls_plan or path != tls_plan["source"]["added_test_path"]}
            worker_revision = worker_plan["source"]["test_revision"] if tls_plan else git("rev-parse", "HEAD")
            validate_worker_candidate(worker_plan, recovery, worker_revision,
                git("merge-base", recovery_revision, worker_revision),
                git("diff", "--name-status", recovery_revision, worker_revision).splitlines(), worker_blobs, recovery_blobs,
                git("status", "--porcelain", "--untracked-files=normal"))
            if tls_plan:
                from scripts.nawa_pg_tls import validate_tls_candidate
                validate_tls_candidate(tls_plan, worker_plan, git("rev-parse", "HEAD"),
                    git("merge-base", worker_revision, "HEAD"),
                    git("diff", "--name-status", worker_revision, "HEAD").splitlines(), blobs, worker_blobs,
                    git("status", "--porcelain", "--untracked-files=normal"))
    # Use the application's already hash-locked Python environment, never install/upgrade here.
    import psycopg
    from psycopg import sql
    need(sys.version_info[:2] == (3, 12), "use_the_dedicated_locked_python_312_environment")
    suffix = ".exe" if os.name == "nt" else ""
    binaries = {name: args.bin_dir.resolve() / (name + suffix) for name in ("postgres", "initdb", "pg_ctl")}
    if recovery and not worker_plan:
        binaries.update({name: args.bin_dir.resolve() / (name + suffix) for name in ("pg_dump", "pg_restore")})
    need(all(path.is_file() for path in binaries.values()), "postgres_native_binaries_missing")
    scratch = args.scratch.resolve()
    scratch.mkdir(parents=True, exist_ok=True)
    private = scratch / ("nawa-pg-identity-" + uuid4().hex)
    private.mkdir(mode=0o700)
    owned_path(scratch, private)
    if os.name == "nt":
        owner = subprocess.check_output(["whoami"], text=True).strip()
        subprocess.run(["icacls", str(private), "/inheritance:r", "/grant:r", owner + ":(OI)(CI)F"],
                       capture_output=True, check=True)
    marker = uuid4().hex
    ownership = private / "ownership.json"
    ownership.write_text(json.dumps({"marker": marker}), encoding="utf-8")
    cluster, volatile = private / "cluster", private / "volatile"
    volatile.mkdir()
    env = child_environment(volatile, os.environ)
    admin_password, app_password = secrets.token_hex(24), secrets.token_hex(24)
    password_file = private / "initdb-password"
    password_file.write_text(admin_password + "\n", encoding="utf-8")
    password_file.chmod(0o600)
    sequence = 0
    def redact(value):
        return value.replace(admin_password, "<redacted>").replace(app_password, "<redacted>")
    def command(arguments, *, environment=env, cwd=None, timeout=120):
        nonlocal sequence
        sequence += 1
        result = subprocess.run(list(map(str, arguments)), cwd=cwd, env=environment, capture_output=True,
                                text=True, encoding="utf-8", errors="replace", timeout=timeout)
        (private / ("operation-" + str(sequence) + ".log")).write_text(redact(result.stdout + "\n" + result.stderr), encoding="utf-8")
        need(result.returncode == 0, "private_postgres_identity_operation_failed_" + str(sequence))
        return result.stdout.strip()
    def pgctl(arguments, require_success=True):
        # Do not use PIPE: a Windows server can retain inherited pipe handles.
        nonlocal sequence
        sequence += 1
        with (private / ("pg-command-" + str(sequence) + ".log")).open("w", encoding="utf-8") as log:
            result = subprocess.run([str(binaries["pg_ctl"]), *map(str, arguments)], env=env,
                                    stdout=log, stderr=subprocess.STDOUT, timeout=45,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if require_success:
            need(result.returncode == 0, "owned_pg_control_failed")
        return result.returncode
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    def uri(database, user, password, driver=False, application="nawa_identity_observer"):
        if tls_profile:
            from scripts.nawa_pg_tls import database_uri
            return database_uri(database, user, password, port, tls_profile, driver=driver, application=application)
        protocol = "postgresql+psycopg" if driver else "postgresql"
        return f"{protocol}://{user}:{password}@127.0.0.1:{port}/{database}?sslmode=disable&connect_timeout=2&application_name={application}"
    report = {"classification": "actual_private_owned_postgres_database_tls" if tls_plan else "actual_private_owned_postgres_worker_interruption" if worker_plan else "actual_private_owned_postgres_logical_recovery" if recovery else "actual_private_oidc_owned_postgres_ordering",
              "recorded_utc": datetime.now(timezone.utc).isoformat(),
              "infrastructure_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "application_revision": deployment["source"]["revision"], "test_revision": (tls_plan or worker_plan or recovery or plan)["source"]["test_revision"],
              "test_pr": (tls_plan or worker_plan or recovery or plan)["source"].get("test_pr"), "source_file_blobs": blobs,
              "infrastructure_checkout_clean": not subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=normal"], cwd=ROOT, text=True).strip(),
              "checks": {"reviewed_test_only_source": True}, "cases": [], "docker_used": False,
              "existing_database_url_accepted": False, "external_identity_provider_verified": False,
              "tls_handshake_verified": False, "deployment_authorized": False, "passed": False}
    checks, attempted, started = report["checks"], False, monotonic()
    try:
        report["environment"] = json.loads(command([sys.executable, "-I", "-B", "-c", METADATA, source / "portal"]))
        command(["uv", "--no-config", "--offline", "pip", "check", "--python", sys.executable])
        report["postgres_version"] = command([binaries["postgres"], "--version"])
        need(report["postgres_version"].startswith("postgres (PostgreSQL) 18."), "postgres_major_mismatch")
        if recovery and not worker_plan:
            report["backup_tool_versions"] = {name: command([binaries[name], "--version"]) for name in ("pg_dump", "pg_restore")}
            need(all(version.rsplit(" ", 1)[-1] == report["postgres_version"].rsplit(" ", 1)[-1]
                     for version in report["backup_tool_versions"].values()), "backup_tool_version_mismatch")
        report["binary_sha256"] = {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in binaries.items()}
        command([binaries["initdb"], "-D", cluster, "--username=nawa_identity_admin", "--pwfile", password_file,
                 "--auth=scram-sha-256", "--encoding=UTF8", "--no-locale"], timeout=60)
        password_file.unlink()
        with (cluster / "postgresql.conf").open("a", encoding="utf-8") as configuration:
            configuration.write("\nunix_socket_directories = ''\n")
        if tls_plan:
            from scripts.nawa_pg_tls import prepare_tls
            tls_profile = prepare_tls(private, cluster)
            report["database_tls_profile"] = tls_profile["metadata"]
        attempted = True
        options = (f"-h 127.0.0.1 -p {port} -c shared_buffers=16MB -c max_connections=24 "
                   "-c log_min_error_statement=panic -c log_statement=none")
        pgctl(["-D", cluster, "-l", private / "server.log", "-o", options, "-w", "start"])
        with psycopg.connect(uri("postgres", "nawa_identity_admin", admin_password), autocommit=True) as admin:
            admin.execute(sql.SQL("CREATE ROLE nawa_identity_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE "
                                  "NOREPLICATION NOINHERIT PASSWORD {}").format(sql.Literal(app_password)))
            admin.execute("ALTER ROLE nawa_identity_app SET statement_timeout='15s'")
            admin.execute("ALTER ROLE nawa_identity_app SET lock_timeout='8s'")
            admin.execute("ALTER ROLE nawa_identity_app SET idle_in_transaction_session_timeout='20s'")
            if tls_plan:
                from scripts.nawa_pg_tls import run_tls, validate_tls_result
                report["database_tls"] = run_tls(source=source, deployment=deployment, private=private, admin=admin,
                    uri=uri, command=command, child_environment=child_environment, admin_password=admin_password,
                    app_password=app_password, profile=tls_profile)
                checks["actual_database_tls_passed"] = validate_tls_result(report["database_tls"])
                report["tls_handshake_verified"] = checks["actual_database_tls_passed"]
                report["inbound_tls_handshake_verified"] = False
            elif worker_plan:
                from scripts.nawa_pg_worker import run_worker, validate_worker_result
                report["worker"] = run_worker(source=source, deployment=deployment, private=private, admin=admin,
                    uri=uri, command=command, child_environment=child_environment,
                    admin_password=admin_password, app_password=app_password)
                checks["actual_worker_interruption_passed"] = validate_worker_result(report["worker"])
            elif recovery:
                from scripts.nawa_pg_recovery import run_recovery, validate_recovery_result
                report["recovery"] = run_recovery(source=source, plan=recovery, deployment=deployment, private=private,
                    admin=admin, uri=uri, command=command, child_environment=child_environment, binaries=binaries,
                    admin_password=admin_password, app_password=app_password)
                checks["actual_workload_logical_restore_passed"] = validate_recovery_result(report["recovery"])
            else:
                for scenario in plan["scenarios"]:
                    for iteration in range(plan["repeats_per_order"]):
                        database = "nawa_identity_" + uuid4().hex[:12]
                        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(database)))
                        admin.execute(sql.SQL("COMMENT ON DATABASE {} IS {}").format(sql.Identifier(database), sql.Literal(marker)))
                        case = private / ("case-" + scenario + "-" + str(iteration + 1))
                        case.mkdir()
                        case_env = child_environment(volatile / ("case-" + uuid4().hex), os.environ)
                        admin_uri = uri(database, "nawa_identity_admin", admin_password, True)
                        runtime_uri = uri(database, "nawa_identity_app", app_password, True, "nawa_identity_ordering_app")
                        migration_env = {**case_env, "DATABASE_URL": admin_uri}
                        command([sys.executable, "-I", "-B", "-m", "alembic", "upgrade", "head"],
                                cwd=source / "portal", environment=migration_env)
                        with psycopg.connect(uri(database, "nawa_identity_admin", admin_password), autocommit=True) as migration:
                            need(migration.execute("SELECT version_num FROM alembic_version").fetchone()[0]
                                 == deployment["migration"]["expected_schema"], "migrated_schema_mismatch")
                            migration.execute("GRANT USAGE ON SCHEMA public TO nawa_identity_app")
                            migration.execute("GRANT SELECT,INSERT,UPDATE,DELETE ON ALL TABLES IN SCHEMA public TO nawa_identity_app")
                            migration.execute("GRANT USAGE,SELECT ON ALL SEQUENCES IN SCHEMA public TO nawa_identity_app")
                        case_env.update(NAWA_IDENTITY_PG_RUNTIME_URL=runtime_uri, NAWA_IDENTITY_PG_ADMIN_URL=admin_uri,
                                        NAWA_IDENTITY_PG_MARKER=marker, NAWA_IDENTITY_ORDERING=scenario,
                                        NAWA_IDENTITY_SCHEMA_HEAD=deployment["migration"]["expected_schema"],
                                        NAWA_IDENTITY_CASE_DIRECTORY=str(case), NAWA_IDENTITY_ORDERING_OUTPUT=str(case / "ordering.json"))
                        junit = case / "junit.xml"
                        command([sys.executable, "-I", "-B", "-m", "pytest", "-q", "--tb=short", "-p", "no:cacheprovider",
                                 "--basetemp", case / "pytest", "--junitxml", junit,
                                 "tests/integration/test_oidc_postgres_ordering.py"], cwd=source / "portal", environment=case_env)
                        junit.write_text(redact(junit.read_text(encoding="utf-8")), encoding="utf-8")
                        summarize_junit(junit, 1)
                        observation = json.loads((case / "ordering.json").read_text())
                        validate_observation(observation, scenario)
                        report["cases"].append({**observation, "iteration": iteration + 1,
                                                "junit_sha256": hashlib.sha256(junit.read_bytes()).hexdigest()})
                        print(json.dumps({"scenario": scenario, "iteration": iteration + 1, "passed": True}), flush=True)
                checks["six_controlled_interleavings_passed"] = len(report["cases"]) == 6
        checks["private_checkout_remains_clean"] = not git("status", "--porcelain", "--untracked-files=normal")
    finally:
        owned_path(private, cluster)
        need(json.loads(ownership.read_text())["marker"] == marker, "native_cluster_ownership_marker_changed")
        stopped = not (cluster / "postmaster.pid").exists()
        if attempted and not stopped:
            pgctl(["-D", cluster, "-m", "fast", "-w", "-t", "30", "stop"])
            stopped = pgctl(["-D", cluster, "status"], require_success=False) == 3
        checks["owned_cluster_stopped"] = stopped
        password_file.unlink(missing_ok=True)
        if stopped:
            if cluster.exists():
                owned_path(private, cluster)
                shutil.rmtree(cluster)
            for path in private.glob("case-*/pytest"):
                owned_path(private, path)
                shutil.rmtree(path)
            owned_path(private, volatile)
            shutil.rmtree(volatile)
        checks["owned_database_and_temporary_state_removed"] = stopped and not cluster.exists() and not volatile.exists()
        if tls_plan and stopped:
            certificate_directory = owned_path(private, private / "tls")
            if certificate_directory.exists():
                shutil.rmtree(certificate_directory)
            checks["ephemeral_tls_material_removed"] = not certificate_directory.exists()
        checks["plaintext_password_file_removed"] = not password_file.exists()
        report["passed"] = all(checks.values()) and (checks.get("actual_database_tls_passed", False) if tls_plan else checks.get("actual_worker_interruption_passed", False) if worker_plan else checks.get("actual_workload_logical_restore_passed", False) if recovery else len(report["cases"]) == 6)
        report["elapsed_seconds"] = round(monotonic() - started, 3)
        report["limits"] = {"listen_address": "127.0.0.1", "shared_buffers_mib": 16, "max_connections": 24,
                            "application_statement_timeout_seconds": 15, "application_lock_timeout_seconds": 8,
                            "native_cpu_memory_limits": "not_configured"}
        report["limitations"] = ["Valid request ordering on a new loopback PostgreSQL 18 cluster and in-process provider fixture; not real IdP/TLS, exhaustive concurrency, failover or production performance.",
            "The selected database container is PostgreSQL 17.12; native 18 evidence does not qualify that image or deployment.",
            "The test observer/migrator has only this disposable cluster's administrator credentials; actual application connections use the checked DML role. This is not a production credential-separation or OS-sandbox proof.",
            "Installed binary hashes are recorded, not authenticated against publisher signatures. Application/lock source stays unchanged; raw diagnostics/JUnit remain private with passwords redacted.",
            "Existing Docker and PostgreSQL services are not controlled; only this UUID-owned cluster is started/stopped. All deployment, advisory, cloud-owner and independent release gates remain separate."]
        if recovery:
            report["limitations"][0] = ("Quiesced native PostgreSQL logical restore with synthetic demo authentication and original files; "
                "not production OIDC, selected-container qualification, point-in-time recovery, off-host backup or exhaustive failure testing.")
            report["authentication"] = "synthetic_demo"
        if worker_plan:
            report["limitations"][0] = ("Current native worker interruption before parser launch, natural lease expiry, actual replacement module/TXT parser "
                "and synthetic demo authentication; not mid-parser crash, cloud scheduling, selected-container qualification, external identity/TLS or production RTO.")
        if tls_plan:
            report["limitations"][0] = ("Actual application database connections over a synthetic lab certificate chain with libpq verify-full; "
                "not Azure endpoint/certificate acceptance, browser/API TLS, external IdP, certificate renewal, failover or production readiness.")
            report["authentication"] = "controlled_oidc_fixture"
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(report), flush=True)
    need(report["passed"], "owned_postgres_identity_acceptance_failed")


if __name__ == "__main__":
    main()