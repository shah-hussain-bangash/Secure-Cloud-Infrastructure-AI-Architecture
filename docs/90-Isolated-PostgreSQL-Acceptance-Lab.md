# Isolated PostgreSQL acceptance laboratory

R04 now has an executable local engine laboratory. It accepts an engine binary directory and a new output filename, never an existing database URL. It creates its own password-protected loopback cluster under .local/postgres-lab-*, uses generated records, stops that cluster and removes only its verified temporary directory. It never installs a system service or connects to existing databases. If cluster shutdown cannot be confirmed, the directory is retained for private diagnosis rather than deleted.

```powershell
python -m pip install -r requirements.txt -r requirements-postgres.txt
python -m scripts.verify_postgres_lab --bin-dir 'C:\Program Files\PostgreSQL\18\bin' --output .local/fresh-postgres-report.json
```

Dependency installation requires approved package availability; the executed workstation replay used cached wheels and no network downloads. Reference environment: Python 3.12, pinned direct requirements, psycopg[binary] 3.3.6. The locally tested engine was PostgreSQL 18.6 on Windows. Other engine/platform combinations need their own replay.

## Tested boundaries

The lab migrates generated records from SQLite into a fresh PostgreSQL target and compares all nine user tables. It verifies bearer workspace enforcement, write roles, separate-subject review, original request receipts, conflict denial, concurrent duplicate creation, free-text-free audit parity and rejecting an incompatible deployment binding. It then dumps to a temporary custom-format archive, restores to another fresh local database, compares table contents and API results, and verifies the restored history sequence permits a new workflow. Restoration must not modify the source.

The adapter uses transaction-scoped advisory locks for first-start metadata/schema creation and a small reference-workflow table lock for writes. Read projections use a repeatable-read snapshot for count/page consistency. Fixed SQL and driver-bound values remain separate. The audit UNION explicitly types nullable integer flags for PostgreSQL compatibility. These conservative locks demonstrate correctness for the small local reference; they are not a measured high-throughput design.

## Limits

The dashboard recovery route remains SQLite-only and does not expose PostgreSQL restore controls. This script proves a disposable local migration/dump/restore path; retained backups, point-in-time recovery, encrypted backup custody, operational monitoring, production migrations, failure injection, RPO/RTO targets and database-owner acceptance are not established. Dedicated-database workspace binding is not shared-table multi-tenancy or enterprise identity lifecycle.

The aggregate report includes driver/engine versions, selected-source identifier, checks and zero existing-database/provider connections. It excludes passwords, DSNs, private keys and generated notes/subject IDs. The password is generated per run, supplied through the child environment/private temporary password file and removed with the cluster. Source changes during the run reject acceptance. Recorded evidence is not independent review or release authority.
