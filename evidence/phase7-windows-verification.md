# Phase 7 — Windows verification (user-reported terminal evidence)

Date: 18 December 2026. Repository revision `e1df9f5`. Source: portfolio owner's supplied Windows PowerShell output; transcribed, not independently executed by the assistant on that machine.

- Python 3.12.10, Windows AMD64, FastAPI 0.141.1, SQLite 3.49.1.
- 27/27 automated tests passed in 1.563 seconds.
- 10/10 deterministic contract regression scenarios passed.
- 210 sequential in-process measurements, 30 per endpoint.

| Endpoint | Median ms | p95 ms |
|---|---:|---:|
| /api/health | 1.152 | 1.464 |
| /api/inventory | 1.193 | 1.470 |
| /api/workspace | 1.202 | 1.477 |
| /api/cloud | 1.266 | 1.511 |
| /api/report | 1.432 | 1.693 |
| /api/drafts | 1.396 | 1.499 |
| /api/evaluation | 1.227 | 1.490 |

Disposable synthetic backup 11.695 ms; restore and comparison 23.192 ms. Snapshot size 36,864 bytes; record comparison matched, integrity check ok. Existing TestClient httpx deprecation warning did not prevent the run.

See [raw transcription](phase7-windows-measurements.json) and [separate Linux run](phase7-measurements.json). No concurrent/network performance, real cloud connection, AI accuracy, live security assurance or production RTO/RPO measured. Results are from one local Windows run.
