"""Integrated local reference release rehearsal.

Temporary synthetic SQLite database only. No server binding, network calls,
external targets, live provider requests, or existing user database access.
"""
from contextlib import closing
from importlib.metadata import version
import json
from pathlib import Path
import platform
import sqlite3
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from fastapi.testclient import TestClient
from securecloud.app import create_app
from scripts.rehearse_database import rehearse

API_PATHS = (
    "/api/health", "/api/inventory", "/api/workspace", "/api/cloud",
    "/api/cloud-connectors", "/api/cases", "/api/drafts", "/api/report",
    "/api/evaluation", "/api/identity", "/api/ai-governance", "/api/architecture-governance",
)
SAMPLES = 30


def require(condition, description):
    if not condition:
        raise RuntimeError("Reference release check failed: " + description)


def get_payload(client, path):
    response = client.get(path)
    require(response.status_code == 200, path)
    return response.json()


def post_payload(client, path, body, code):
    response = client.post(path, json=body)
    require(response.status_code == code, path + " expected status " + str(code))
    return response.json()


def run_workflow(client):
    checks = {}

    def check(name, value):
        require(value, name)
        checks[name] = True

    check("portal_and_static_assets_available",
          all(client.get(p).status_code == 200 for p in ("/", "/style.css", "/app.js")))
    inv = get_payload(client, "/api/inventory")
    check("generated_inventory_expected", len(inv["assets"]) == 3 and inv["intake_counts"] == {"accepted": 3, "duplicates": 1, "rejected": 1})
    plan = get_payload(client, "/api/cloud")
    connector = get_payload(client, "/api/cloud-connectors")
    check("cloud_planning_reconciles",
          {r["id"] for r in plan["resources"]} == {r["id"] for r in connector["inventory"]}
          and connector["live_connections"] == 0 and connector["operational_actions"] == 0)
    case = post_payload(client, "/api/cases", {"event_id": inv["events"][0]["event_id"], "note": "Fictional release rehearsal note"}, 201)
    cid = case["id"]
    first = post_payload(client, f"/api/cases/{cid}/drafts", {}, 201)
    second = post_payload(client, f"/api/cases/{cid}/drafts", {}, 201)
    check("governed_draft_and_revision", first["revision"] == 1 and second["revision"] == 2
          and second["body"]["governance"]["decision"] == "advisory_draft"
          and second["body"]["evidence_refs"] == [inv["events"][0]["event_id"]])
    rationale = {"decision": "accepted_demo", "rationale": "Fictional release rationale"}
    post_payload(client, f"/api/cases/{cid}/drafts/1/review", rationale, 409)
    check("superseded_revision_not_reviewable", True)
    accepted = post_payload(client, f"/api/cases/{cid}/drafts/2/review", rationale, 200)
    check("exact_revision_review", accepted["state"] == "ACCEPTED_DEMO")
    case_rows = get_payload(client, "/api/cases")
    check("draft_review_does_not_approve_case", case_rows["cases"][0]["state"] == "IN_REVIEW")
    post_payload(client, f"/api/cases/{cid}/demo-review", {"decision": "approved", "rationale": "Fictional release rationale"}, 200)
    report = get_payload(client, "/api/report")
    check("aggregate_counts_match", report["case_counts"] == {"IN_REVIEW": 0, "APPROVED_DEMO": 1, "RETURNED_DEMO": 0})
    check("aggregate_excludes_fictional_free_text", "Fictional release rehearsal note" not in json.dumps(report)
          and "Fictional release rationale" not in json.dumps(report))
    draft_data = get_payload(client, "/api/drafts")
    check("revision_history_retained", [d["state"] for d in draft_data["drafts"]] == ["ACCEPTED_DEMO", "SUPERSEDED"]
          and len(draft_data["decisions"]) == 1 and draft_data["decisions"][0]["revision"] == 2)
    check("identity_limitation_visible", get_payload(client, "/api/health")["identity"] == "not implemented"
          and not get_payload(client, "/api/identity")["enforcement"])
    check("all_get_api_contracts_available", all(isinstance(get_payload(client, p), dict) for p in API_PATHS))
    return checks


def measure_endpoints(client):
    results = []
    for path in API_PATHS:
        get_payload(client, path)
        timings = []
        for _ in range(SAMPLES):
            start = perf_counter()
            get_payload(client, path)
            timings.append((perf_counter() - start) * 1000)
        p95 = sorted(timings)[(95 * len(timings) + 99) // 100 - 1]
        results.append({"endpoint": path, "samples": len(timings),
                        "median_ms": round(median(timings), 3), "p95_ms": round(p95, 3)})
    return results


def verify_release():
    with TemporaryDirectory(prefix="securecloud-release-") as tmp:
        root = Path(tmp)
        source = root / "source.sqlite3"
        snapshot = root / "snapshot.sqlite3"
        restored = root / "restored.sqlite3"
        with TestClient(create_app(source)) as client:
            checks = run_workflow(client)
            baseline = {p: get_payload(client, p) for p in API_PATHS}
            performance = measure_endpoints(client)
        start = perf_counter()
        with closing(sqlite3.connect(source)) as db, closing(sqlite3.connect(snapshot)) as target:
            db.backup(target)
        backup_ms = (perf_counter() - start) * 1000
        start = perf_counter()
        with closing(sqlite3.connect(snapshot)) as db, closing(sqlite3.connect(restored)) as target:
            db.backup(target)
        with TestClient(create_app(restored)) as client:
            after = {p: get_payload(client, p) for p in API_PATHS}
        with closing(sqlite3.connect(restored)) as db:
            integrity = db.execute("PRAGMA integrity_check").fetchone()[0]
        restore_ms = (perf_counter() - start) * 1000
        checks["all_api_payloads_match_after_restore"] = baseline == after
        checks["restored_sqlite_integrity"] = integrity == "ok"
        migration = rehearse()
        checks["portable_migration_checks"] = all(migration["checks"].values())
        scenario_counts = {
            "legacy_assistant": {"passed": baseline["/api/evaluation"]["passed"], "total": baseline["/api/evaluation"]["total"]},
            "identity_policy": {"passed": baseline["/api/identity"]["summary"]["passed"], "total": baseline["/api/identity"]["summary"]["total"]},
            "governed_response": {"passed": baseline["/api/ai-governance"]["summary"]["passed"], "total": baseline["/api/ai-governance"]["summary"]["total"]},
            "cloud_connector": {"passed": baseline["/api/cloud-connectors"]["summary"]["passed"], "total": baseline["/api/cloud-connectors"]["summary"]["scenarios"]},
        }
        checks["all_fixed_scenarios_match"] = all(v["passed"] == v["total"] for v in scenario_counts.values())
        require(all(checks.values()), "integrated recovery and scenario contracts")
        return {
            "classification": "synthetic",
            "scope": "Temporary generated records, in-process sequential TestClient requests, no external connection.",
            "python": platform.python_version(), "platform": platform.system(),
            "fastapi": version("fastapi"), "sqlite": sqlite3.sqlite_version,
            "checks": checks, "scenario_counts": scenario_counts,
            "performance": {"method": "30 sequential warm samples per GET API; wall-clock with response parsing, nearest-rank p95",
                            "results": performance, "sample_count": sum(row["samples"] for row in performance),
                            "highest_p95_ms": max(row["p95_ms"] for row in performance)},
            "recovery": {"backup_ms": round(backup_ms, 3), "restore_and_compare_ms": round(restore_ms, 3),
                         "snapshot_bytes": snapshot.stat().st_size, "payloads_equal": baseline == after, "integrity": integrity},
            "migration": {"counts": migration["table_counts"], "checks": migration["checks"], "postgresql_runtime_verified": False},
            "release_scope": "local synthetic reference only",
            "production_ready": False,
        }


if __name__ == "__main__":
    print(json.dumps(verify_release(), indent=2))
