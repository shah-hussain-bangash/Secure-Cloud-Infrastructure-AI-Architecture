# Recovery workspace - 19 December 2026

Baseline: `494562680cad99e75dce9580587f87aa4524b20f`. Windows / Python 3.14.8 / locally installed dependencies. Pinned Python 3.12 and PostgreSQL runtime replay remain pending.

| Check | Recorded result |
|---|---|
| Python regression | 239/239 passed, no skips, errors or failures |
| Local quality gate | 6/6 criteria, 16/16 integrated checks and 58/58 fixed generated scenarios passed |
| New recovery tests | 10 included in the 239 total |
| Populated recovery fixture | 7/7 checks; seven tables and nine generated rows matched |
| Fixture browser suite | 124/124 sampled checks, four CSS frames |
| Bearer browser suite | 148/148 sampled checks, four CSS frames |

Measured widths: 1440, 768, 390 and 320 CSS pixels. The browser suites overlap and are not independent coverage totals. They verify the UI run/export flow, row-count rendering, source-case equality and geometry; bearer frames additionally verify analyst denial and the switch to a locally signed admin test identity. No horizontal overflow was observed. Browser databases have empty workflow tables; populated coverage comes from the separate generated test fixture.

The populated fixture contains one case, one case author, one draft, one draft author, one draft decision, two history rows and two reviewer-attribution rows. All rows, schema and sequence state matched after reopening the restored copy. Tests also verify byte-for-byte source preservation in that isolated fixture, additional-table/sequence coverage, missing-source behavior, size limits, temporary-copy cleanup, concurrency rejection and lock release after an error. No free-text note, review rationale or subject identifier is exported.

Raw records: [quality gate](recovery-quality-results.json), [populated comparison](recovery-populated-results.json), [fixture browser](recovery-ui/results.json), [bearer browser](recovery-ui-bearer/results.json).

Limitations: this is local functional verification, not disaster recovery, production backup retention, PostgreSQL restoration, a service-level guarantee or independent review. The ten-second bound is checked during SQLite backup progress; it is not a general process deadline for subsequent integrity/comparison work. The application lock is per process. Source files may change through other legitimate writers while a consistent snapshot is taken; the rehearsal itself opens the source read-only. Existing Starlette TestClient deprecation and restricted-environment headless Chrome constraints remain as previously documented. AI/cloud providers remain disconnected, and production acceptance remains open.

