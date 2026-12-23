"""Private-source logical recovery driver inside a fresh owned native cluster."""
import hashlib
import json
import os
import shutil
import sys
from time import monotonic
from uuid import uuid4
from scripts.verify_nawa_pg_identity import need, owned_path
from scripts.verify_nawa_identity import summarize_junit


def validate_recovery_candidate(plan, parent, revision, ancestor, changes, blobs, expected, dirty):
    need(plan["format_version"] == 1 and plan["classification"] == "owned_native_postgres_logical_recovery"
         and plan["postgres_major"] == 18 and plan["loopback_only"] is True
         and plan["deployment_authorized"] is False and plan["authentication"] == "synthetic_demo"
         and plan["phases"] == ["prepare", "advance", "verify"], "postgres_recovery_scope_mismatch")
    selected = plan["source"]
    path = "portal/tests/integration/test_postgres_logical_recovery.py"
    need(selected["parent_revision"] == parent["source"]["test_revision"]
         and revision == selected["test_revision"] and ancestor == selected["parent_revision"]
         and selected["repository"] == parent["source"]["repository"] and not dirty,
         "postgres_recovery_source_mismatch")
    need(selected["added_test_path"] == path and changes == ["A\t" + path], "recovery_must_only_add_reviewed_test")
    need(blobs == {**expected, path: selected["test_git_blob_sha"]}, "postgres_recovery_blob_mismatch")
    return True


def fingerprint(connection):
    from psycopg import sql
    tables = [row[0] for row in connection.execute(
        "SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename")]
    need(bool(tables), "source_tables_missing")
    digest, counts = hashlib.sha256(), {}
    for table in tables:
        rows = connection.execute(sql.SQL("SELECT coalesce(jsonb_agg(to_jsonb(t) ORDER BY to_jsonb(t)::text),"
            "'[]'::jsonb)::text FROM public.{} AS t").format(sql.Identifier(table))).fetchone()[0]
        counts[table] = len(json.loads(rows))
        digest.update(table.encode() + b"\0" + rows.encode() + b"\0")
    sequences = {}
    for row in connection.execute("SELECT sequencename FROM pg_sequences WHERE schemaname='public' ORDER BY sequencename"):
        sequences[row[0]] = connection.execute(sql.SQL("SELECT last_value,is_called FROM public.{}").format(
            sql.Identifier(row[0]))).fetchone()
    return {"table_row_counts": counts, "table_data_sha256": digest.hexdigest(),
            "sequence_count": len(sequences),
            "sequence_state_sha256": hashlib.sha256(json.dumps(sequences, sort_keys=True).encode()).hexdigest()}


def file_inventory(directory):
    need(directory.is_dir() and not directory.is_symlink(), "owned_original_directory_missing")
    result = {}
    for path in sorted(directory.iterdir()):
        need(path.is_file() and not path.is_symlink(), "unexpected_original_entry")
        result[path.name] = {"sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "bytes": path.stat().st_size}
    need(bool(result), "original_files_missing")
    return result


def validate_recovery_result(result):
    need(all(result["checks"].get(key) is True for key in (
        "source_database_and_originals_removed", "empty_replacement_database_verified",
        "all_table_sequence_and_original_state_equal_before_reconciliation",
        "actual_application_quarantine_and_reopen_passed", "private_recovery_material_removed")),
        "logical_recovery_required_check_failed")
    phases = result["phases"]
    need([row["phase"] for row in phases] == ["prepare", "advance", "verify"]
         and all(row["application_checks_passed"] is True for row in phases), "recovery_phase_order_or_status_failed")
    need(phases[0]["approved_report_and_originals_verified"] is True and phases[0]["active_sessions_at_capture"] > 0
         and phases[1]["post_snapshot_logout_verified"] is True and phases[1]["authoritative_registers_exported"] is True,
         "recovery_capture_or_authority_missing")
    need(all(phases[2][key] is True for key in ("quarantine_enforced", "stale_sessions_detected_and_cleared",
        "all_old_cookies_rejected", "restored_readiness_passed", "approved_report_and_originals_verified",
        "new_write_survives_restart")) and phases[2]["restored_active_original_versions"] > 0,
        "recovery_application_acceptance_failed")
    need(result["snapshot"]["original_files"] > 0 and result["logical_recovery_seconds"] > 0,
         "recovery_snapshot_or_timing_missing")
    return True


def run_recovery(*, source, plan, deployment, private, admin, uri, command, child_environment,
                 binaries, admin_password, app_password):
    import psycopg
    from psycopg import sql
    case = private / "case-recovery"
    case.mkdir()
    source_data, target_data, backup = case / "source-data", case / "target-data", case / "backup"
    backup.mkdir()
    stages, checks = [], {}
    marker = json.loads((private / "ownership.json").read_text())["marker"]
    def database():
        name = "nawa_identity_" + uuid4().hex[:12]
        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        admin.execute(sql.SQL("COMMENT ON DATABASE {} IS {}").format(sql.Identifier(name), sql.Literal(marker)))
        return name
    source_db = database()
    def env_for(name):
        env = child_environment(private / "volatile" / uuid4().hex, os.environ)
        env.update(DATABASE_URL=uri(name, "nawa_identity_admin", admin_password, True),
                   NAWA_IDENTITY_PG_ADMIN_URL=uri(name, "nawa_identity_admin", admin_password, True),
                   NAWA_IDENTITY_PG_RUNTIME_URL=uri(name, "nawa_identity_app", app_password, True, "nawa_identity_ordering_app"),
                   NAWA_IDENTITY_PG_MARKER=marker, NAWA_IDENTITY_SCHEMA_HEAD=deployment["migration"]["expected_schema"],
                   NAWA_RECOVERY_DIRECTORY=str(case))
        return env
    def grant(name):
        with psycopg.connect(uri(name, "nawa_identity_admin", admin_password), autocommit=True) as connection:
            connection.execute("GRANT USAGE ON SCHEMA public TO nawa_identity_app")
            connection.execute("GRANT SELECT,INSERT,UPDATE,DELETE ON ALL TABLES IN SCHEMA public TO nawa_identity_app")
            connection.execute("GRANT USAGE,SELECT ON ALL SEQUENCES IN SCHEMA public TO nawa_identity_app")
    def phase(step, name, data):
        env = env_for(name)
        env.update(NAWA_RECOVERY_PHASE=step, NAWA_RECOVERY_DATA=str(data))
        junit = case / (step + "-junit.xml")
        command([sys.executable, "-I", "-B", "-m", "pytest", "-q", "--tb=short", "-p", "no:cacheprovider",
                 "--basetemp", case / "pytest", "--junitxml", junit,
                 "tests/integration/test_postgres_logical_recovery.py"], cwd=source / "portal", environment=env)
        junit.write_text(junit.read_text(encoding="utf-8").replace(admin_password, "<redacted>").replace(app_password, "<redacted>"), encoding="utf-8")
        summarize_junit(junit, 1)
        observation = json.loads((case / (step + ".json")).read_text())
        need(observation["phase"] == step and observation["application_checks_passed"] is True, "recovery_phase_failed")
        stages.append({**observation, "junit_sha256": hashlib.sha256(junit.read_bytes()).hexdigest()})
        print(json.dumps({"recovery_phase": step, "passed": True}), flush=True)
    try:
        command([sys.executable, "-I", "-B", "-m", "alembic", "upgrade", "head"],
                cwd=source / "portal", environment=env_for(source_db))
        grant(source_db)
        phase("prepare", source_db, source_data)
        with psycopg.connect(uri(source_db, "nawa_identity_admin", admin_password)) as connection:
            original = fingerprint(connection)
        inventory = file_inventory(source_data / "uploads")
        shutil.copytree(source_data / "uploads", backup / "uploads")
        connection_env = env_for(source_db)
        parsed = psycopg.conninfo.conninfo_to_dict(uri(source_db, "nawa_identity_admin", admin_password))
        connection_env.update(PGHOST=parsed["host"], PGPORT=parsed["port"], PGUSER=parsed["user"],
                              PGPASSWORD=admin_password, PGDATABASE=source_db, PGSSLMODE="disable", PGCONNECT_TIMEOUT="2")
        dump = backup / "postgres.dump"
        command([binaries["pg_dump"], "--format=custom", "--no-owner", "--no-acl", "--file", dump],
                environment=connection_env)
        dump_hash = hashlib.sha256(dump.read_bytes()).hexdigest()
        need(dump.stat().st_size > 0 and file_inventory(backup / "uploads") == inventory, "paired_capture_failed")
        phase("advance", source_db, source_data)
        started = monotonic()
        admin.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(source_db)))
        owned_path(case, source_data)
        shutil.rmtree(source_data)
        checks["source_database_and_originals_removed"] = not source_data.exists() and not admin.execute(
            "SELECT 1 FROM pg_database WHERE datname=%s", (source_db,)).fetchone()
        target_db = database()
        with psycopg.connect(uri(target_db, "nawa_identity_admin", admin_password)) as connection:
            need(connection.execute("SELECT count(*) FROM pg_tables WHERE schemaname='public'").fetchone()[0] == 0,
                 "recovery_target_not_empty")
        checks["empty_replacement_database_verified"] = True
        need(hashlib.sha256(dump.read_bytes()).hexdigest() == dump_hash
             and file_inventory(backup / "uploads") == inventory, "paired_backup_changed")
        connection_env["PGDATABASE"] = target_db
        command([binaries["pg_restore"], "--exit-on-error", "--no-owner", "--no-acl", "--dbname", target_db, dump],
                environment=connection_env)
        target_data.mkdir()
        shutil.copytree(backup / "uploads", target_data / "uploads")
        with psycopg.connect(uri(target_db, "nawa_identity_admin", admin_password)) as connection:
            need(fingerprint(connection) == original, "restored_table_or_sequence_state_mismatch")
        need(file_inventory(target_data / "uploads") == inventory, "restored_original_inventory_mismatch")
        checks["all_table_sequence_and_original_state_equal_before_reconciliation"] = True
        grant(target_db)
        phase("verify", target_db, target_data)
        checks["actual_application_quarantine_and_reopen_passed"] = True
        return {"phases": stages, "checks": checks, "snapshot": {**original, "original_files": len(inventory),
                "original_inventory_sha256": hashlib.sha256(json.dumps(inventory, sort_keys=True).encode()).hexdigest()},
                "logical_recovery_seconds": round(monotonic() - started, 3)}
    finally:
        sensitive = [source_data, target_data, backup, case / "workflow.json", case / "registers.json",
                     *(case / (kind + "-register.json") for kind in ("access", "withdrawal", "business"))]
        for path in sensitive:
            owned_path(case, path)
            if path.is_dir(): shutil.rmtree(path)
            else: path.unlink(missing_ok=True)
        checks["private_recovery_material_removed"] = all(not path.exists() for path in sensitive)
