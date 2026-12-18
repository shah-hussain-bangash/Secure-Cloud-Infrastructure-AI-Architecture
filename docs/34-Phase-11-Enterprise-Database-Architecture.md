# Phase 11 — Enterprise database architecture and migration rehearsal

## Objective

Establish an additive target relational contract and verify that generated case, history, draft and decision records can be transferred and recovered without loss. The working application remains on SQLite; no user workspace is changed.

**Status:** PostgreSQL-oriented portable DDL plus an executed SQLite-to-SQLite migration rehearsal. PostgreSQL server and client binaries are unavailable in the development lab. Actual PostgreSQL schema execution, application adapter, cutover, live backups and production tenant isolation are pending.

## Target data model

```mermaid
erDiagram
    DEMO_CASE ||--o{ DEMO_HISTORY : records
    DEMO_CASE ||--o{ DEMO_DRAFT : has_revisions
    DEMO_DRAFT ||--o| DEMO_DRAFT_DECISION : reviewed_as
    DEMO_CASE {
        text id PK
        text event_id
        text state
        text created_at
    }
    DEMO_HISTORY {
        bigint id PK
        text case_id FK
        text kind
        text at
    }
    DEMO_DRAFT {
        text case_id PK, FK
        int revision PK
        text body
        text state
    }
    DEMO_DRAFT_DECISION {
        text case_id PK, FK
        int revision PK, FK
        text decision
        text at
    }
```

[Target DDL](../database/001_reference_schema.sql) uses a deliberately portable subset of SQL with primary keys, foreign keys, unique revision identity, check constraints and indexes for case state, history and draft lookup. Application-level checks validate generated event references, draft JSON shape and agreement between draft state and decision. Event fixtures are external to these four tables; a production event catalog with a relational reference remains future work.

The first version preserves legacy timestamp strings and draft JSON strings byte-for-byte. A PostgreSQL-native revision can adopt time-zone-aware timestamp and JSON types after verified normalization, and generated numeric identifiers after sequence alignment. The target does not yet include production tenant membership or role enforcement.

## Migration and recovery rehearsal

1. Generate three fictional cases, four draft revisions and two review decisions using the existing local API in a temporary directory.
2. Extract explicit columns in stable primary-key order and compute a canonical SHA-256 record digest.
3. Apply the shared target DDL to a separate SQLite database, enabling foreign-key checks.
4. Validate and load all tables in dependency order in one transaction. Abort on validation, constraint or equality errors.
5. Check complete row equality, database integrity and foreign-key consistency.
6. Copy the target to a temporary backup, restore into another temporary database and repeat the checks.
7. Emit counts and digests only. All generated databases are removed when the run exits.

No database path or connection string is accepted by the runner; it never opens an existing workspace database or uses the network. The digests may differ between runs because the generated API creates unique IDs and timestamps; equality within one run is the acceptance criterion.

## Production PostgreSQL acceptance gates (not executed)

| Gate | Required evidence |
|---|---|
| Engine validation | Execute the target DDL and relational contract tests in an isolated disposable PostgreSQL instance |
| Application adaptation | Independently verify the PostgreSQL persistence adapter, transaction semantics, concurrency, migrations and generated identifiers |
| Security and privacy | Server-managed authorization, verified tenant isolation, least-privilege service identity, protected connections, controlled retention |
| Data integrity | Source/target reconciliation, schema version tracking, deliberate handling of conflicting or invalid legacy rows |
| Operational readiness | Approved cutover and rollback process, measured recovery rehearsal, monitoring, resource and capacity evaluation |
| Release | Independent review and documented acceptance; no production promotion until gates pass |

## Reproduce locally

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m scripts.rehearse_database
```

See [verification](../evidence/phase11-local-verification.md) and [raw run](../evidence/phase11-database-measurements.json). No server restart or additional dependencies are required for this offline milestone.

Next: Phase 12 — governed AI integration design and isolated evaluation. Real database engine and identity acceptance remain outstanding.
