# Phase 11 database rehearsal verification — 2026-12-18

Local Linux lab, generated records only. SQLite version 3.55.0. The target DDL is PostgreSQL-oriented portable SQL executed on SQLite, not on PostgreSQL.

| Evidence | Observed result |
|---|---|
| Full automated Python suite | 48/48 passed (0.535 s) |
| New database contract tests | 9/9 passed |
| Migrated synthetic records | 14 across 4 tables |
| Source / target / restored record digests | Identical within the recorded run |
| Data integrity and foreign-key checks | 6/6 migration and restore checks passed |
| Late constraint failure | Transaction rollback verified |
| Python compilation | Passed |
| PostgreSQL server validation or production recovery | Not executed |

The regression tests cover missing parent references, missing revisions, duplicate revisions, invalid states, empty notes, invalid JSON, mismatched decision states and transaction rollback. The existing Starlette TestClient deprecation warning did not fail the run.

[Recorded rehearsal output](phase11-database-measurements.json). No personal notes or real infrastructure data are included.
