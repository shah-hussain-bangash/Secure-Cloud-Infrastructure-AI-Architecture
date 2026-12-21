# R01-R10 local delivery workbench

The dashboard's R01-R10 delivery shortcut opens an evidence-aware workbench. Choose any of ten work packages, inspect implementation, acceptance requirements, accountable owner and source links; move between phases or export the complete JSON handoff. Refresh errors clear exports and execution controls. The native select, labelled controls, status feedback and responsive cards support keyboard and narrow-screen use.

## What can be accepted locally

R01 is verified only when the recorded strict Python 3.12 quality gate and both fixture/bearer browser suites pass for the current selected-source identifier, and the active server also matches the reference environment. R04 is verified only by current-source isolated PostgreSQL evidence covering workspace, retry, audit, migration and dump/restore parity. Source changes invalidate both recorded gates. The identifier covers the explicit reviewer-package selection, not Git HEAD or an independent signature.

The proof files `evidence/release-workbench-local-acceptance.json` and `evidence/postgres-lab-acceptance.json` deliberately stay outside the selected-source package to avoid self-referential hashes. They are repository records, not independent attestations. A local file owner can change them. The package has no access to an active database, private keys or local configuration.

R02/R07/R08 require actual independent or participant/accessibility evidence. R03/R05/R06 require authorized identity/model/cloud integrations. R09 requires successful hosted execution and an approved deployment. R10 requires accountable owners, real outcomes and a release decision. None is automatically approved by local tests. Provider integrations remain disconnected and spending policy remains zero; billing settings are not queried.

## Isolated pilot

POST /api/pilot/rehearse is admin-only in bearer mode; fixture mode permits the generated lab. It creates ephemeral signing material and a temporary workspace, exercises role/workspace denial, creation/retry/conflict, separate-subject reviews, audit, restart and SQLite recovery, then deletes the temporary workspace. It never restores over the active database. Only aggregate booleans/counts are returned. Generated subjects do not establish human identity; participant count is zero.

A per-process lock rejects concurrent pilot execution with 409. The latest result is memory-only and clears on restart or a failed attempt. This lock is for the single-process local reference; multi-worker job coordination is not implemented. GET /api/development-status requires the configured normal API authentication and exposes no subject IDs, tokens or user notes. It reports whether an authorized caller may rehearse and whether the local process is running a rehearsal.

## Replay

Use the pinned Python 3.12 environment and requirements.txt. PostgreSQL additionally needs requirements-postgres.txt and locally installed engine binaries; see [isolated engine lab](90-Isolated-PostgreSQL-Acceptance-Lab.md).

```powershell
python -m scripts.quality_gate --require-reference-environment --output .local/fresh-quality.json
python -m scripts.verify_roadmap_ui --application --enterprise-delivery
python -m scripts.verify_roadmap_ui --application --bearer --enterprise-delivery
```

Chrome is required for this sampled browser runner. Its four CSS widths are 1440, 768, 390 and 320 pixels. These are programmatic interactions, not manual screen-reader, physical-device or cross-browser acceptance. See the current repository evidence for executed counts and limitations. Existing milestone reports are historical snapshots; this guide does not convert them into current acceptance.

Keyboard/focus extension: [native controls and asynchronous focus](91-Delivery-Workbench-Keyboard-and-Async-Focus.md) documents the latest workbench interaction behavior. Pilot completion preserves the selected phase; R10 remains accessible through the phase selector.
