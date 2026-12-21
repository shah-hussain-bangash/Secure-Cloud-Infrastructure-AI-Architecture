# R01-R10 delivery workbench verification — 21 December 2026

Historical workbench snapshot: the source ID and counts below describe the prior revision. Current proofs and UI records at the linked stable filenames have been refreshed; use [latest keyboard/workbench verification](delivery-keyboard-verification.md) for the current selected-source ID, package count and executed replay.


Selected-source ID: `8948166d0cf8212f5d9234fcd8232b11d5e10de681cdd222b73c43feafc32cd2`.

The current local workbench shows all ten work packages, source evidence, accountable-owner gaps, acceptance requirements and full handoff export. Native selection/previous/next controls, status feedback, retry after unavailable data, admin-only pilot execution in bearer mode and narrow-screen layout are implemented. The existing enterprise-plan export retains its own distinct control.

## Executed results

| Check | Result | Scope |
| --- | --- | --- |
| Strict reference runtime | Python 3.12.10; all five direct pins match | Isolated environment; cached public wheels; no downloads or global package changes |
| Regression suite | 321/321; zero failures, errors or skips | Generated local records |
| Local quality decision | All six criteria passed | 16 integrated checks and 58 fixed scenarios; no production approval |
| Fixture browser | 136/136 assertions | Four Chrome CSS widths: 1440, 768, 390, 320 |
| Bearer browser | 156/156 assertions | Generated analyst/admin tokens; no identity provider |
| PostgreSQL | 29/29 checks; engine 18.6, psycopg 3.3.6 | Disposable password-protected loopback cluster; no existing database connections |
| Reviewer package | 173 selected files; 176 archive members; manifest verified | Fresh temporary extraction; dependencies already installed |
| Extracted package tests | 321/321 | Same Python 3.12 environment; no independent reviewer |
| Pilot | 19/19 generated workflow checks | Temporary workspace; zero participants/provider connections |
| Existing preview | R01/R04 local gates verified; eight other gates pending | Reference runtime active; saved case payload and database bytes unchanged after restart and isolated pilot |

The PostgreSQL test covers nine-table SQLite migration parity, persistent workspace binding, role and self-review denial, case receipts/conflicts/concurrent first submissions, audit projection parity, dump/restore parity, restored sequences and unchanged source after restoring to a separate target. It caught a nullable UNION type-inference issue; the query now explicitly types the integer flag. The dashboard's recovery route remains SQLite-only.

Browser tests exercise all ten work-package details, phase bounds, all-phase export, correct permissions, generated pilot evidence, unchanged active cases, failure clearing, refresh recovery, labels/status associations and page geometry. Initial verification caught a duplicated export-button ID; it was corrected, and both complete suites passed again. Desktop and narrow-screen screenshots were visually inspected. These are automated CSS-frame interactions, not human accessibility, physical-device or cross-browser acceptance. Overlapping suites are not added as independent coverage.

## Evidence and acceptance boundary

- [Source-bound reference proof](release-workbench-local-acceptance.json)
- [Isolated PostgreSQL proof](postgres-lab-acceptance.json)
- [Fixture browser records](enterprise-delivery-ui/results.json)
- [Bearer browser records](enterprise-delivery-ui-bearer/results.json)
- [Fresh package extraction](delivery-package-extraction.json)
- [Existing loopback preview](delivery-loopback-acceptance.json)
- [Reproduction and interpretation](../docs/89-R01-R10-Delivery-Workbench.md)
- [PostgreSQL lab limits](../docs/90-Isolated-PostgreSQL-Acceptance-Lab.md)

Proof and current verification reports remain outside the selected-source catalog, avoiding self-referential hashes. Source-bound files/checksums are local integrity records, not independent signatures or review. Changing a selected file invalidates R01/R04 evidence until replayed. R01 also checks that the running server matches the reference environment.

R02 independent review; R03 managed identity; R05 real-model evaluation; R06 authorized cloud intake; R07 participant study; R08 human accessibility/device acceptance; R09 hosted CI/deployment; and R10 accountable enterprise pilot/release remain open. The R10 generated rehearsal is implemented and passed; it cannot substitute for named owners, real outcomes or a release decision. Hosted success is not claimed. Keep integrations disconnected, payment methods absent and spending at zero.
