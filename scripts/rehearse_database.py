"""Disposable, offline migration-contract rehearsal.

Always generates a source using the local demo app in a temporary directory.
Never accepts an external database path, target, connection or user records.
The shared target DDL is executed on SQLite; PostgreSQL runtime is not tested.
"""
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient
from securecloud.app import create_app

SCHEMA = Path(__file__).resolve().parent.parent / "database" / "001_reference_schema.sql"
LAYOUT = (
    ("demo_case", ("id", "event_id", "note", "state", "created_at"), "id"),
    ("demo_history", ("id", "case_id", "kind", "detail", "at"), "id"),
    ("demo_draft", ("case_id", "revision", "body", "state", "created_at"), "case_id, revision"),
    ("demo_draft_decision", ("case_id", "revision", "decision", "rationale", "at"), "case_id, revision"),
)


def snapshot(db):
    """Select explicit columns in stable order on a supplied disposable connection."""
    return {
        name: [list(row) for row in db.execute(
            f"SELECT {', '.join(cols)} FROM {name} ORDER BY {order}"
        )]
        for name, cols, order in LAYOUT
    }


def digest(records):
    return sha256(json.dumps(records, ensure_ascii=False, sort_keys=True,
                             separators=(",", ":")).encode("utf-8")).hexdigest()


def validate(records):
    """Basic application-level invariants in addition to target relational constraints."""
    for case in records["demo_case"]:
        if case[1] not in {"EVT-DEMO-01", "EVT-DEMO-02", "EVT-DEMO-03"}:
            raise ValueError("Unknown synthetic event reference")
    drafts = {}
    for case_id, revision, body, state, _ in records["demo_draft"]:
        parsed = json.loads(body)
        if not isinstance(parsed, dict) or not isinstance(parsed.get("evidence_refs"), list):
            raise ValueError("Draft body contract mismatch")
        drafts[(case_id, revision)] = state
    decisions = {(cid, rev): decision for cid, rev, decision, _, _ in records["demo_draft_decision"]}
    for key, state in drafts.items():
        expected = {"ACCEPTED_DEMO": "accepted_demo", "RETURNED_DEMO": "returned_demo"}.get(state)
        if decisions.get(key) != expected:
            raise ValueError("Draft and decision mismatch")
    if not set(decisions).issubset(drafts):
        raise ValueError("Decision missing draft")


def load_target(db, records):
    """Load the generated records into an empty disposable target atomically."""
    validate(records)
    db.execute("PRAGMA foreign_keys=ON")
    if db.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
        raise RuntimeError("Foreign-key checking must be enabled")
    with db:
        for name, cols, _ in LAYOUT:
            placeholders = ", ".join("?" for _ in cols)
            db.executemany(
                f"INSERT INTO {name} ({', '.join(cols)}) VALUES ({placeholders})",
                records[name],
            )
        if db.execute("PRAGMA foreign_key_check").fetchall():
            raise ValueError("Foreign key check failed")
        if snapshot(db) != records:
            raise ValueError("Record equality check failed")


def generated_source(path):
    def require(response, expected):
        if response.status_code != expected:
            raise RuntimeError(f"Generated fixture operation failed: {response.status_code}")
        return response.json()
    with TestClient(create_app(path)) as client:
        for number, event in enumerate(("EVT-DEMO-01", "EVT-DEMO-02", "EVT-DEMO-03"), 1):
            case = require(client.post("/api/cases", json={
                "event_id": event, "note": f"Fictional migration rehearsal {number}"
            }), 201)
            cid = case["id"]
            require(client.post(f"/api/cases/{cid}/drafts", json={}), 201)
            if number == 1:
                require(client.post(f"/api/cases/{cid}/drafts/1/review", json={
                    "decision": "accepted_demo", "rationale": "Synthetic migration rehearsal"
                }), 200)
                require(client.post(f"/api/cases/{cid}/demo-review", json={
                    "decision": "approved", "rationale": "Synthetic migration rehearsal"
                }), 200)
            elif number == 2:
                require(client.post(f"/api/cases/{cid}/drafts", json={}), 201)
                require(client.post(f"/api/cases/{cid}/drafts/2/review", json={
                    "decision": "returned_demo", "rationale": "Synthetic migration rehearsal"
                }), 200)
                require(client.post(f"/api/cases/{cid}/demo-review", json={
                    "decision": "returned", "rationale": "Synthetic migration rehearsal"
                }), 200)


def rehearse():
    with TemporaryDirectory(prefix="securecloud-db-rehearsal-") as tmp:
        root = Path(tmp)
        generated_source(root / "source.sqlite3")
        with closing(sqlite3.connect(root / "source.sqlite3")) as source:
            original = snapshot(source)
        with closing(sqlite3.connect(root / "target.sqlite3")) as target:
            target.execute("PRAGMA foreign_keys=ON")
            target.executescript(SCHEMA.read_text(encoding="utf-8"))
            load_target(target, original)
            migrated = snapshot(target)
            integrity = target.execute("PRAGMA integrity_check").fetchone()[0]
            foreign_key_errors = target.execute("PRAGMA foreign_key_check").fetchall()
            with closing(sqlite3.connect(root / "backup.sqlite3")) as backup:
                target.backup(backup)
        with closing(sqlite3.connect(root / "backup.sqlite3")) as backup, closing(sqlite3.connect(root / "restored.sqlite3")) as restored:
            backup.backup(restored)
            restored.execute("PRAGMA foreign_keys=ON")
            restored_records = snapshot(restored)
            restore_integrity = restored.execute("PRAGMA integrity_check").fetchone()[0]
            restore_fk_errors = restored.execute("PRAGMA foreign_key_check").fetchall()
        checks = {
            "migration_records_equal": original == migrated,
            "migration_integrity_ok": integrity == "ok",
            "migration_foreign_keys_ok": not foreign_key_errors,
            "backup_records_equal": original == restored_records,
            "backup_integrity_ok": restore_integrity == "ok",
            "backup_foreign_keys_ok": not restore_fk_errors,
        }
        if not all(checks.values()):
            raise RuntimeError("Migration or recovery contract failed")
        return {
            "classification": "synthetic",
            "scope": "Temporary generated SQLite source and portable PostgreSQL target DDL on SQLite only.",
            "postgresql_runtime_verified": False,
            "sqlite_version": sqlite3.sqlite_version,
            "table_counts": {name: len(rows) for name, rows in original.items()},
            "record_digests": {"source": digest(original), "target": digest(migrated),
                               "restored": digest(restored_records)},
            "checks": checks,
        }


if __name__ == "__main__":
    print(json.dumps(rehearse(), indent=2))
