# Local recovery verification workspace

The implementation workspace now includes **Recovery verification**: a bounded SQLite snapshot/restore rehearsal, live per-table results and aggregate JSON export. It opens the active database read-only, copies it to a temporary snapshot, restores a second disposable copy, reopens both copies and compares persisted state. It never replaces the active workspace and provides no backup upload/download or active-restore API.

The seven current workflow tables include cases, history, drafts, draft decisions, case authors, draft authors and review subjects. All additional user tables are also compared. Schema definitions, all table values, SQLite autoincrement sequences, integrity and foreign-key checks are included. Raw table values stay inside the comparison; the response contains only counts, check results, timing and table names.

The routine is limited to 16 MiB logical database size with a ten-second copy-progress deadline. An application-process lock rejects overlapping requests with 409. In bearer mode, only an explicit admin role can run it; other authenticated roles can inspect status. Fixture mode retains its unauthenticated local demo boundary. PostgreSQL recovery returns 501 rather than claiming support.

Results describe one point-in-time snapshot and remain in server memory until restart. Normal completion removes both temporary copies. They are not retained operational backups, a production recovery guarantee, a measured RTO/RPO or an independent acceptance decision. Empty-table rehearsal proves structure only; populated generated-data results are linked below.

## Execute and reproduce

Open `/#implementation`, find **Recovery verification**, select **Run isolated rehearsal**, inspect the seven checks and table row counts, then optionally export the aggregate result.

```powershell
python -m unittest discover -s tests -p test_recovery_workspace.py -v
python scripts/verify_roadmap_ui.py --application --implementation --recovery
python scripts/verify_roadmap_ui.py --application --implementation --recovery --bearer
```

The browser harness creates isolated databases and temporary local tokens. Its recovery frames contain empty tables; the separate populated fixture exercises all seven tables with nine generated rows, including two reviewer records. Do not treat the two data scopes as equivalent.

[Recorded checks and limitations](../evidence/recovery-workspace-verification.md) � [Populated comparison](../evidence/recovery-populated-results.json) � [Full local quality result](../evidence/recovery-quality-results.json)

