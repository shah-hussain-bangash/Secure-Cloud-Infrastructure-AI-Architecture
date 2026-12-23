"""Current-source worker verification inside the existing owned native PG lab."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
from uuid import uuid4
from scripts.verify_nawa_pg_identity import need, owned_path
from scripts.verify_nawa_identity import summarize_junit


def validate_worker_candidate(plan, parent, revision, ancestor, changes, blobs, expected, dirty):
    need(plan["format_version"] == 1 and plan["classification"] == "owned_native_postgres_worker_interruption"
         and plan["postgres_major"] == 18 and plan["authentication"] == "synthetic_demo"
         and plan["natural_lease_expiry"] is True and plan["database_timestamp_edits"] is False
         and plan["lease_seconds"] == 300 and plan["loopback_only"] is True
         and plan["deployment_authorized"] is False, "worker_acceptance_scope_changed")
    selected = plan["source"]
    path = "portal/tests/integration/test_postgres_worker_interruption.py"
    need(selected["parent_revision"] == parent["source"]["test_revision"]
         and selected["repository"] == parent["source"]["repository"]
         and revision == selected["test_revision"] and ancestor == selected["parent_revision"] and not dirty,
         "worker_source_selection_changed")
    need(selected["added_test_path"] == path and changes == ["A\t" + path], "worker_candidate_must_only_add_reviewed_test")
    need(blobs == {**expected, path: selected["test_git_blob_sha"]}, "worker_reviewed_blobs_changed")
    return True


def validate_worker_result(result):
    need(all(result[key] is True for key in ("natural_lease_expiry",
        "original_process_force_stopped_after_committed_claim", "replacement_module_unmodified",
        "real_parser_and_original_bytes_verified", "active_lease_preserved", "replacement_heartbeat_progressed",
        "replacement_health_after_recovery", "queue_drained", "owned_worker_processes_exited"))
        and result["database_timestamps_edited"] is False, "worker_required_observation_failed")
    need(result["attempts_before"] == 1 and result["attempts_after"] == 2
         and result["successful_processing_audit_events"] == 1 and result["processing_stop_audit_events"] == 0
         and result["live_lease_observation_polls"] > 0, "worker_attempt_audit_or_live_claim_failed")
    need(285 <= result["lease_remaining_at_crash_seconds"] <= 301
         and result["crash_to_ready_seconds"] >= result["lease_remaining_at_crash_seconds"]
         and result["eligible_to_ready_seconds"] >= 0, "worker_natural_wait_observation_invalid")
    return True


def run_worker(*, source, deployment, private, admin, uri, command, child_environment,
               admin_password, app_password):
    import psycopg
    from psycopg import sql
    case = private / "case-worker"
    case.mkdir()
    name = "nawa_identity_" + uuid4().hex[:12]
    marker = json.loads((private / "ownership.json").read_text())["marker"]
    admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    admin.execute(sql.SQL("COMMENT ON DATABASE {} IS {}").format(sql.Identifier(name), sql.Literal(marker)))
    env = child_environment(private / "volatile" / uuid4().hex, os.environ)
    env.update(DATABASE_URL=uri(name, "nawa_identity_admin", admin_password, True),
               NAWA_IDENTITY_PG_ADMIN_URL=uri(name, "nawa_identity_admin", admin_password, True),
               NAWA_IDENTITY_PG_RUNTIME_URL=uri(name, "nawa_identity_app", app_password, True, "nawa_identity_ordering_app"),
               NAWA_IDENTITY_PG_MARKER=marker, NAWA_IDENTITY_SCHEMA_HEAD=deployment["migration"]["expected_schema"],
               NAWA_WORKER_DIRECTORY=str(case))
    try:
        command([sys.executable, "-I", "-B", "-m", "alembic", "upgrade", "head"],
                cwd=source / "portal", environment=env)
        with psycopg.connect(uri(name, "nawa_identity_admin", admin_password), autocommit=True) as connection:
            connection.execute("GRANT USAGE ON SCHEMA public TO nawa_identity_app")
            connection.execute("GRANT SELECT,INSERT,UPDATE,DELETE ON ALL TABLES IN SCHEMA public TO nawa_identity_app")
            connection.execute("GRANT USAGE,SELECT ON ALL SEQUENCES IN SCHEMA public TO nawa_identity_app")
        junit = case / "worker-junit.xml"
        command([sys.executable, "-I", "-B", "-m", "pytest", "-q", "--tb=short", "-p", "no:cacheprovider",
                 "--basetemp", case / "pytest", "--junitxml", junit,
                 "tests/integration/test_postgres_worker_interruption.py"], cwd=source / "portal",
                environment=env, timeout=420)
        junit.write_text(junit.read_text(encoding="utf-8").replace(admin_password, "<redacted>").replace(app_password, "<redacted>"),
                         encoding="utf-8")
        summarize_junit(junit, 1)
        result = json.loads((case / "worker-result.json").read_text())
        validate_worker_result(result)
        return {**result, "junit_sha256": hashlib.sha256(junit.read_bytes()).hexdigest()}
    finally:
        data = case / "data"
        owned_path(case, data)
        if data.exists():
            shutil.rmtree(data)
