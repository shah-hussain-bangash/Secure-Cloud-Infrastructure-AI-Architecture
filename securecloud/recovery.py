"""Bounded SQLite recovery rehearsal using a read-only source and disposable copies."""
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from time import perf_counter

WORKFLOW_TABLES = frozenset({"demo_case", "demo_history", "demo_draft", "demo_draft_decision",
                             "demo_case_actor", "demo_draft_actor", "demo_review_actor"})
MAX_BYTES = 16 * 1024 * 1024


class RecoveryError(ValueError):
    pass


def inspect_copy(connection):
    schema = connection.execute("SELECT type,name,tbl_name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type,name").fetchall()
    names = [r[0] for r in connection.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
    if not WORKFLOW_TABLES <= set(names):
        raise RecoveryError("The workspace does not contain the complete current workflow schema")
    rows = {}
    for name in names:
        quoted = '"' + name.replace('"', '""') + '"'
        rows[name] = sorted(connection.execute("SELECT * FROM " + quoted).fetchall(), key=repr)
    sequence = connection.execute("SELECT name,seq FROM sqlite_sequence ORDER BY name").fetchall()
    return {"schema": schema, "rows": rows, "sequence": sequence,
            "integrity": connection.execute("PRAGMA integrity_check").fetchall() == [("ok",)],
            "foreign_keys": connection.execute("PRAGMA foreign_key_check").fetchall() == []}


def rehearse_recovery(path: Path, max_bytes=MAX_BYTES):
    started = perf_counter()
    def progress(status, remaining, total):
        if total * page_size > max_bytes or perf_counter() - started > 10:
            raise RecoveryError("Recovery rehearsal exceeded its local size or time limit")
    try:
        # URI mode=ro prevents this connection from creating or modifying the active database.
        uri = Path(path).resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True, timeout=1)) as source:
            source.execute("PRAGMA query_only=ON")
            page_size = source.execute("PRAGMA page_size").fetchone()[0]
            size = page_size * source.execute("PRAGMA page_count").fetchone()[0]
            if size > max_bytes:
                raise RecoveryError("Workspace exceeds the 16 MiB local rehearsal limit")
            with TemporaryDirectory(prefix="securecloud-recovery-") as directory:
                snapshot = Path(directory) / "snapshot.sqlite"
                restored = Path(directory) / "restored.sqlite"
                with closing(sqlite3.connect(snapshot)) as target:
                    source.backup(target, pages=128, progress=progress, sleep=.01)
                with closing(sqlite3.connect(snapshot)) as saved, closing(sqlite3.connect(restored)) as target:
                    saved.backup(target, pages=128, progress=progress, sleep=.01)
                # Reopen both copies to verify persisted state rather than only connection memory.
                with closing(sqlite3.connect(snapshot)) as saved, closing(sqlite3.connect(restored)) as target:
                    before, after = inspect_copy(saved), inspect_copy(target)
                checks = {
                    "snapshot_integrity": before["integrity"], "restored_integrity": after["integrity"],
                    "snapshot_foreign_keys": before["foreign_keys"], "restored_foreign_keys": after["foreign_keys"],
                    "schema_equal": before["schema"] == after["schema"],
                    "all_table_rows_equal": before["rows"] == after["rows"],
                    "autoincrement_sequence_equal": before["sequence"] == after["sequence"],
                }
                tables = [{"table": name, "rows": len(rows), "matched": rows == after["rows"].get(name)}
                          for name, rows in before["rows"].items()]
        return {"engine": "sqlite", "recorded_at": datetime.now(timezone.utc).isoformat(),
                "scope": "Point-in-time disposable snapshot/restore; not an active restore, production recovery guarantee or RTO/RPO result.",
                "active_workspace_modified": False, "copies_retained": False,
                "logical_source_bytes": size, "elapsed_ms": round((perf_counter()-started)*1000, 3),
                "checks": checks, "tables": tables, "table_count": len(tables), "passed": all(checks.values())}
    except sqlite3.Error:
        raise RecoveryError("Local recovery rehearsal failed; no active workspace restore was attempted") from None

