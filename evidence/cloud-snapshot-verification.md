# Offline cloud snapshot verification — 21 December 2026

Selected-source ID: 6a7d942859a51741c98d18fa9953e6f0abcb94dab641e0f8ffc4c37658b387ce.

The dashboard now accepts bounded fictional provider snapshots, distinguishes complete/partial/stale evidence, filters known generated resource assessments and exports a private comparison. No vendor API, account discovery or operational action is performed.

| Executed check | Result | Scope |
| --- | --- | --- |
| Strict reference suite | 392/392; six quality criteria passed | Python 3.12.10; zero failures, errors or skips |
| New snapshot tests | 22/22 | Completeness, freshness, privacy, shape/bounds, catalog binding, roles/workspace and unchanged database |
| Combined fixture UI | 324/324 assertions | Delivery, offline AI, operations and snapshots; four CSS widths |
| Combined bearer UI | 368/368 assertions | Generated analyst/admin/viewer tokens; no identity provider |
| Expanded keyboard replay | 368/368 assertions | Existing Python 3.14.8 / Playwright 1.65.2 controller; installed Chrome 159 |
| PostgreSQL lab | 30/30 checks | Disposable loopback engine 18.6 / psycopg 3.3.6; no existing database |
| Fresh reviewer ZIP | 189 selected files / 192 members; manifest verified | 392/392 tests passed after temporary extraction |
| Running preview | Example state totals match; unknown ID omitted | Saved case payload and database bytes unchanged after restart, pilot and comparison |

The example yields one unchanged resource, one changed, one absent from a declared complete upload, one not observed in a partial upload, and two unassessed because the GCP example is stale. An unexpected Azure ID is counted without being returned. Missing or stale evidence is not interpreted as resource deletion.

API/logic tests cover empty complete versus partial batches, omitted providers, inclusive freshness boundary, stale/future data, exact ID comparisons, changed-field-only output, duplicate provider/resource/JSON keys, unknown/invalid fields, timestamp/type/size rules, stale catalog, encoding, no network, permissions and read-only database behavior.

Browser checks cover catalog discovery, generated/imported comparisons, provider filtering, count reconciliation, private export, raw-value/unknown-ID omission, file clearing, invalid/stale input, pending-clear cancellation, unavailable/retry and geometry. A held authorized response is released after switching to viewer; the page must not expose its report. Server-side viewer denial is also checked.

The first bearer replay raced a redundant admin sign-in refresh, clearing its report before assertions. Diagnostic replay identified the missing-summary failure. The runner now avoids redundant verification and waits for the verified role when switching; assertions were retained. The complete source-bound suites were replayed afterward.

Keyboard paths add snapshot entry, refresh/catalog download, example activation, predictable results-heading focus, export, native provider selection, table access and Clear. Desktop and 320-pixel comparison rendering were inspected visually. These are programmatic input/CSS-frame checks, not human screen-reader, physical-device or cross-browser acceptance.

## Records

- [Fixture UI](cloud-snapshot-ui/results.json)
- [Bearer UI](cloud-snapshot-ui-bearer/results.json)
- [Keyboard replay](cloud-snapshot-keyboard-ui-final/results.json)
- [Strict reference proof](release-workbench-local-acceptance.json)
- [PostgreSQL proof](postgres-lab-acceptance.json)
- [Fresh ZIP extraction](delivery-package-extraction.json)
- [Workspace/pilot preservation](delivery-loopback-acceptance.json)
- [Snapshot loopback comparison](cloud-snapshot-loopback-acceptance.json)
- [Schema, privacy and interpretation](../docs/94-Offline-Cloud-Snapshot-Comparison.md)

Current verification/proof records remain outside the source catalog to avoid self-reference. Source identity covers the selected review files, not Git HEAD or an independent signature. R01/R04 local evidence matches this source; eight other enterprise gates remain pending.

Snapshot source/completeness/origin claims are unverified; the clock and planning are generated. No real cloud health, authorized source access, resource deletion, compliance or release approval is established. Imports remain transient; this is not secure erasure or a guarantee about browser/host diagnostics. The keyboard controller is separate from strict Python 3.12 core validation. Suites overlap and are not added as independent coverage. Integrations stay disconnected, payment methods absent and spending remains zero.
