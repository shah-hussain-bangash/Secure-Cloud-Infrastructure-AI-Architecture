# Disconnected local implementation - executed verification

19 December 2026. Source baseline: `319a39e6dc46d0824c2ff180ba1eb9572fdfe85e`. Local Windows execution used Python 3.14.8 and installed dependencies, including PyJWT 2.15.1. Pinned Python 3.12 environment replay remains pending.

| Check | Recorded result |
|---|---|
| Full Python suite | 229/229 passed, no failures, errors or skips |
| Local quality gate | 6/6 criteria passed; 16/16 integrated checks and 58/58 fixed generated scenarios |
| New local feature tests | 18 tests, included in the 229 total |
| Navigation mock | Passed with 30 current modules |
| Existing overview mock | Passed with disposable snapshot input |
| Existing visual sign-in mock | Passed; this remains a visual fixture, not authenticated sign-in |
| Fixture-mode browser | 100/100 sampled checks: 25 per measured CSS frame |
| Bearer-mode browser | 112/112 sampled checks: 28 per measured CSS frame |

Browser widths: 1440, 768, 390 and 320 CSS pixels. Suites overlap and must not be summed as independent coverage. New tests exercise missing/expired/wrong-audience tokens, role boundaries, persistent authorship, same-subject rejection, exact latest-revision decisions, legacy authorship handling, CSV privacy, transaction rollback and disconnected database configuration. Browser tests cover the memory-only local access session, API gating, CSV import/aggregate/export/clear and geometry. No horizontal overflow was observed in the sampled frames.

Raw records: [local quality gate](disconnected-quality-results.json), [fixture browser](implementation-ui/results.json), [bearer browser](implementation-ui-bearer/results.json). Captures were inspected locally; no tokens, private keys, input observation CSVs or screenshots are included in this release evidence.

An initial new-test run exposed three unclosed read-only SQLite connections in the test code during Windows temporary-directory cleanup. Explicit closing fixed the harness, and the full replay passed. An initial standalone invocation of the overview mock lacked its required stdin snapshot; rerunning with the disposable snapshot passed. The browser harness uses disposable headless Chrome with the previously documented in-process GPU/no-sandbox flags in this restricted environment; those flags are not an application deployment setting.

The quality gate's historical integrated scenarios remain synthetic and do not independently validate all new access boundaries; the 18 new tests and bearer browser suite provide that local functional evidence. Starlette emitted the existing TestClient deprecation warning. No PostgreSQL server/driver execution was available, and Docker engine access was denied; no alternate external database was contacted. PostgreSQL support remains code awaiting runtime validation.

Real AI/cloud adapters are not added or activated by these local features. SSO, managed key rotation/revocation, multi-tenant access, actual independent reviewer identities, real participant observations, hosted CI and production approval remain outstanding. Default fixture mode remains unauthenticated and loopback-only.

