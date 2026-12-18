# Phase 14 Windows verification — owner-reported, 2026-12-18

The portfolio owner supplied terminal output showing fast-forward from `bb01e53` to `bbad398`, ten changed files downloaded, and the integrated verification runner completed successfully.

| Check | Owner-reported result |
|---|---|
| Python tests | 71/71 passed (3.563 s) |
| Integrated checks | 16/16 passed |
| Fixed scenarios | 58/58 matched |
| API measurement samples | 330 across 11 GET APIs |
| Highest endpoint p95 | 2.444 ms |
| Backup / restore and compare | 12.064 ms / 37.647 ms |
| All API payloads match after restore | True |
| SQLite integrity | ok |
| Portable migration / restore subchecks | 6/6 passed |

[Raw Windows runner output](phase14-windows-results.json). This is a transcription of the owner's terminal evidence, not a separately executed Windows run by the assistant. Sequential in-process timings are not network/load performance; the fixture contract checks are not live AI or security validation. Production readiness is false, and actual PostgreSQL, identity, model/cloud integration and browser acceptance remain outstanding.
