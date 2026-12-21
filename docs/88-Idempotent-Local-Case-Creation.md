# Retry-safe local case creation

Current extension: [R01-R10 workbench](89-R01-R10-Delivery-Workbench.md) and [isolated PostgreSQL acceptance](90-Isolated-PostgreSQL-Acceptance-Lab.md) add engine-validated workspace, retry and audit parity. Earlier recorded counts below describe the prior SQLite revision. Dashboard recovery remains SQLite-only.


The case form now retains an opaque request key in memory when a submission outcome is uncertain. Resubmitting the unchanged event and trimmed note reuses that key. A successful receipt clears the key and note; another intentional submission gets a new key. Reloading, closing the page or ending the access session discards the browser key. Browser storage and URLs do not retain it. This is protection for retries from the same open page, not automatic recovery of an abandoned browser session.

## API contract

POST /api/cases accepts an optional Idempotency-Key header containing 1-128 ASCII letters, digits, periods, underscores, colons or hyphens.

| Request | Behavior |
| --- | --- |
| First accepted key/payload | 201; case, author, history and receipt mapping commit together; Idempotency-Replayed: false |
| Same scoped key and normalized payload | 200; original creation receipt; Idempotency-Replayed: true; no new case/history/author |
| Same scoped key with a different event or trimmed note | 409 with a generic conflict message; no new case |
| Missing header | Existing creation behavior; each accepted request creates a new case |
| Invalid key | 422 without reflecting its value; no receipt is reserved |
| Key supplied to opt-in PostgreSQL mode | Same scoped receipt and conflict contract; validated against an isolated local engine (docs/90) |

Keys are case-sensitive and scoped to fixture mode or to the configured bearer issuer, audience and verified subject. Existing roles and optional workspace binding are checked before replay. A viewer or another workspace cannot recover a receipt by presenting a known key. Another authorized analyst has a separate scope and may intentionally use the same opaque key.

The event and trimmed note are compared with the original case fields, which have no update route in this application. No duplicate note body or payload digest is stored. A BEGIN IMMEDIATE transaction and unique scoped-key constraint serialize competing first submissions. A storage failure before receipt commit rolls back the case, history and actor entry together. Request validation failures do not reserve a key.

A replay returns the original creation receipt, including its original IN_REVIEW state. It does not reset a case that has since been reviewed, nor claim that IN_REVIEW is its current state. Read the current case view after a receipt. Invalid/expired tokens and forbidden roles remain rejected; retry handling grants no review or approval authority.

## Persistence, recovery and limits

The demo_case_request table stores only scope, opaque key and case ID, with a foreign key to the case. SQLite startup creates this table alongside the existing workflow schema, including on existing local files. Existing case/history data is not rewritten. The default schema now has nine user tables: seven workflow tables, the deployment-binding marker and case receipts. Historical recovery reports with fewer tables describe earlier revisions.

The disposable recovery rehearsal compares this table too. Its export contains table counts and match flags, not stored keys, subjects or case notes. Active database files and their metadata remain excluded from reviewer packages. Receipts have no automatic expiry; they persist with their cases. Direct database edits, deletion, file replacement, rollback to an older snapshot and older application versions are outside this retry guarantee. The feature is not an immutable ledger, external-action reconciliation, identity-provider lifecycle, multi-region idempotency or production acceptance.

The browser does not retry automatically and makes no provider calls. All tests use generated local records. The browser test proxy forwards Idempotency-Key so that a deliberately lost response after server commit exercises the same header contract as the live local app.

## Reproduce verification

From the repository root, with dependencies and Chrome already installed:

    python -m unittest discover -s tests -p test_case_retry.py
    python scripts/verify_roadmap_ui.py --application --implementation --case-retry
    python scripts/verify_roadmap_ui.py --application --implementation --case-retry --bearer --workspace-bound

Tests exercise duplicate/conflicting payloads, normalization, subject scope, access denial, restart persistence, original-state receipts, concurrent submissions, transactional rollback and populated receipt recovery. Browser replay simulates a lost successful response, retries the same form, verifies one case and the same opaque key, then verifies key rotation for a second intent across four CSS widths.

Executed results are recorded in evidence/case-retry-verification.md. Python 3.12.10 is now present on the connected computer, but the reference preflight on 21 December 2026 found all five directly pinned application distributions absent in that interpreter and ran zero tests. That remains a blocked reference-environment replay, not a passing result. No package downloads, payment changes or live integrations were performed.
