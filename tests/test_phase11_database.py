"""Offline relational contract checks. PostgreSQL engine acceptance is separate."""
import sqlite3
import unittest

from scripts.rehearse_database import SCHEMA, LAYOUT, digest, load_target, rehearse, snapshot, validate


def sample():
    timestamp = "2026-12-18T08:00:00+00:00"
    return {
        "demo_case": [["CASE-DEMO-1", "EVT-DEMO-01", "Fictional", "APPROVED_DEMO", timestamp]],
        "demo_history": [[1, "CASE-DEMO-1", "created", "Fictional", timestamp]],
        "demo_draft": [["CASE-DEMO-1", 1, '{"evidence_refs":["EVT-DEMO-01"]}', "ACCEPTED_DEMO", timestamp]],
        "demo_draft_decision": [["CASE-DEMO-1", 1, "accepted_demo", "Fictional", timestamp]],
    }


class DatabaseContractTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript(SCHEMA.read_text(encoding="utf-8"))

    def test_full_generated_round_trip_and_recovery(self):
        report = rehearse()
        self.assertFalse(report["postgresql_runtime_verified"])
        self.assertEqual(report["table_counts"], {
            "demo_case": 3, "demo_history": 5, "demo_draft": 4, "demo_draft_decision": 2
        })
        self.assertTrue(all(report["checks"].values()))
        self.assertEqual(len(set(report["record_digests"].values())), 1)

    def test_load_matches_every_column(self):
        records = sample()
        load_target(self.db, records)
        self.assertEqual(snapshot(self.db), records)
        self.assertEqual(digest(snapshot(self.db)), digest(records))

    def test_foreign_key_rejects_orphan_history(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO demo_history VALUES(1,'missing','created','Fictional','timestamp')")

    def test_composite_foreign_key_rejects_missing_revision(self):
        load_target(self.db, sample())
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO demo_draft_decision VALUES('CASE-DEMO-1',2,'accepted_demo','Fictional','timestamp')")

    def test_duplicate_revision_rejected(self):
        load_target(self.db, sample())
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO demo_draft SELECT * FROM demo_draft")

    def test_invalid_case_state_and_empty_note_rejected(self):
        for note, state in [("fictional", "INVALID"), (" ", "IN_REVIEW")]:
            with self.subTest(state=state, note=note):
                with self.assertRaises(sqlite3.IntegrityError):
                    self.db.execute("INSERT INTO demo_case VALUES(?,?,?,?,?)",
                                    ("case", "EVT-DEMO-01", note, state, "timestamp"))

    def test_decision_mismatch_and_invalid_json_rejected(self):
        for index, value in [(2, "{"), (3, "RETURNED_DEMO")]:
            data = sample()
            data["demo_draft"][0][index] = value
            with self.subTest(index=index):
                with self.assertRaises(ValueError):
                    validate(data)

    def test_atomic_rollback_after_late_constraint_failure(self):
        data = sample()
        data["demo_draft_decision"][0][3] = " "
        with self.assertRaises(sqlite3.IntegrityError):
            load_target(self.db, data)
        self.assertEqual(snapshot(self.db), {name: [] for name, _, _ in LAYOUT})

    def test_unknown_event_reference_rejected(self):
        data = sample()
        data["demo_case"][0][1] = "UNKNOWN"
        with self.assertRaises(ValueError):
            load_target(self.db, data)
        self.assertEqual(snapshot(self.db), {name: [] for name, _, _ in LAYOUT})


if __name__ == "__main__":
    unittest.main()
