# Local operations verification — 21 December 2026

Historical operations snapshot. Current combined replay and refreshed proofs are described in [latest cloud snapshot verification](cloud-snapshot-verification.md); source ID and dedicated counts below describe the prior revision.


Selected-source ID: 4288fc4126d381034ed012da9f0035739c17fd83c39bcd5504c249f218cdad68.

The operations dashboard separates liveness from narrow local readiness, exposes admin-only bounded API aggregates, displays partial/503 diagnostics and exports private snapshots. Readiness uses the selected database; telemetry stores declared route templates and fixed labels without request content. No paid monitoring or provider integration was added.

| Executed check | Result | Scope |
| --- | --- | --- |
| Strict reference suite | 370/370; six quality criteria passed | Python 3.12.10; zero failures, errors or skips |
| New operations tests | 23/23 | Probe failures, read-only storage, environment, permissions, privacy, bounds, concurrency, histograms, exceptions and reset |
| Combined fixture browser | 260/260 assertions | Workbench, offline AI and operations; four CSS widths |
| Combined bearer browser | 296/296 assertions | Generated analyst/admin/viewer roles; no identity provider |
| Expanded keyboard replay | 300/300 assertions | Existing Python 3.14.8 / Playwright 1.65.2 controller; installed Chrome 159 |
| PostgreSQL laboratory | 30/30 checks | Engine 18.6 / psycopg 3.3.6; actual selected-database readiness added |
| Fresh reviewer ZIP | 184 selected files / 187 members; manifest verified | 370/370 tests passed after temporary extraction |
| Running loopback preview | Reference readiness passed; aggregates reconcile and remain bounded | Saved case payload and database bytes unchanged after restart, pilot and probes |

Unit/API tests cover missing/corrupt/incomplete storage, no missing-file creation, read-only preservation, version failure, sanitized errors, normal authentication and admin/workspace boundaries. Counter tests cover empty populations, all histogram boundaries, overflow, unknown labels/methods, 65-series cap, 1000 concurrent updates, immutable snapshots, dropped invalid samples, inferred handler errors and new-instance reset. The metrics endpoint excludes itself.

Browser checks exercise complete/partial/unavailable states, readiness 503 display, exports, omitted raw path/query markers, aggregate/histogram reconciliation and responsive geometry. Bearer tests hold a successful admin metric response, change to viewer, release the old response and verify that neither UI nor export exposes its aggregates. Server-side viewer denial is checked too. Keyboard paths add section entry, refresh/export, JSON download and native histogram navigation.

Visual inspection found crowded metric labels; the cards were given explicit spacing, borders and block-level values. The full reference, browser, keyboard, PostgreSQL and extracted-package suites were replayed after that source change. Desktop and 320-pixel views were inspected again. Screenshots and API timings are local observations, not production performance or manual accessibility acceptance.

## Current records

- [Fixture browser](operations-ui/results.json)
- [Bearer browser](operations-ui-bearer/results.json)
- [Keyboard replay](operations-keyboard-ui-final/results.json)
- [Strict reference proof](release-workbench-local-acceptance.json)
- [PostgreSQL proof](postgres-lab-acceptance.json)
- [Fresh ZIP extraction](delivery-package-extraction.json)
- [Workspace/pilot preservation](delivery-loopback-acceptance.json)
- [Operations loopback verification](operations-loopback-acceptance.json)
- [Probe, telemetry and timing limits](../docs/93-Local-Readiness-and-API-Observations.md)

Current proof/report files remain outside the source catalog to avoid self-reference. The selected-source ID identifies the review selection, not Git HEAD or an independent signature. R01/R04 local evidence matches this source; eight other enterprise gates remain pending.

The readiness probe checks direct versions, SELECT 1 and nine table names; it does not establish full schema/data integrity, migrations, provider health or release approval. API duration covers the ASGI header stage (or unhandled pre-header failure), excludes body/network completion, and reports p95 as an upper bucket. Counters are memory-only per app instance and omit post-header failures; they are not a complete audit, clustered monitor or SLA.

The keyboard controller uses its existing Python 3.14 environment separately from strict Python 3.12 core validation. Automated suites overlap and are not added as independent coverage. Human assistive-technology/device review, independent findings, live integrations, hosted CI/deployment and enterprise release remain open. Payment methods stay absent and spending remains zero.
