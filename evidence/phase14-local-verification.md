# Phase 14 integrated local validation — 2026-12-18

Local Linux lab: Python 3.12.16, FastAPI 0.141.1, SQLite 3.55.0. In-process TestClient, disposable generated records; no network, user database or actual cloud services.

| Check | Observed |
|---|---|
| Full Python unittest suite | 71/71 passed (0.905 s) |
| Integrated checks | 16/16 |
| Fixed scenarios across four suites | 58/58 (10 + 18 + 16 + 14) |
| GET API performance samples | 330 (11 endpoints, 30 per endpoint) |
| Highest measured endpoint p95 | 3.634 ms |
| Backup / restore and compare | 0.802 ms / 21.062 ms |
| All API payloads match after restoration | True |
| SQLite integrity | ok |
| Portable schema migration subchecks | 6/6 passed |
| Node syntax / Python compilation | Passed |

[Raw release results](phase14-release-results.json). Timings are sequential and local, not load or production performance. Fixed scenarios are deterministic contract checks, not AI accuracy or real authorization efficacy. The Starlette TestClient deprecation warning did not cause failure. Browser visual testing, hosted CI, production PostgreSQL, real identity/model/cloud integration, independent security review and production release remain unverified.
