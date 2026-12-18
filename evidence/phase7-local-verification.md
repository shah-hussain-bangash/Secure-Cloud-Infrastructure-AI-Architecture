# Phase 7 verification evidence

Date: 18 December 2026. Linux x86_64, Python 3.12.16, FastAPI 0.141.1, SQLite 3.55.0. All records generated and disposable.

## Actual tests
- 27/27 Python automated tests passed.
- 10/10 deterministic contract scenarios passed; this is not an AI accuracy measure.
- JavaScript syntax and Python compilation passed.

## Local performance sample
30 warm, sequential, in-process TestClient calls per endpoint; no network transport or concurrent workload. Median and nearest-rank p95 measured in milliseconds.

| Endpoint | Samples | Median (ms) | p95 (ms) |
|---|---:|---:|---:|
| `/api/health` | 30 | 0.543 | 2.404 |
| `/api/inventory` | 30 | 0.728 | 0.952 |
| `/api/workspace` | 30 | 0.752 | 0.855 |
| `/api/cloud` | 30 | 0.675 | 1.002 |
| `/api/report` | 30 | 0.802 | 0.942 |
| `/api/drafts` | 30 | 0.778 | 0.999 |
| `/api/evaluation` | 30 | 0.688 | 1.059 |

## Recovery rehearsal
- Backup: 1.297 ms
- Restore plus application record comparison: 10.455 ms
- Snapshot: 36864 bytes
- Case, draft and aggregate report equality: true
- SQLite integrity result: ok

The source was a fresh disposable database with one generated case/review. This is snapshot fidelity only. No post-snapshot loss scenario, production RTO/RPO, real backup schedule, or cloud recovery was measured.

## Limitations
No live browser E2E, concurrent/load-scale performance, real identity, external integrations, model inference, security-control enforcement or production deployment tested. Hosted CI/Docker execution remains unverified. The existing TestClient httpx deprecation warning remains. Timings can vary by machine and run.
