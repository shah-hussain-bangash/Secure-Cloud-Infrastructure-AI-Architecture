# Phase 19 — Local quality gate evidence

Executed 18 December 2026 in the Linux development environment using Python 3.12.16.

| Evidence | Measured result |
|---|---|
| JavaScript syntax check | Passed |
| Python automated suite | 86/86 passed; no failures, errors or skips |
| Integrated checks | 16/16 passed |
| Generated fixed scenarios | 58/58 matched |
| Read APIs | 12 |
| Sequential in-process samples | 360 |
| Highest endpoint p95 | 3.263 ms |
| Disposable SQLite restore and comparison | 23.133 ms |
| Restored payload equality | All sampled API payloads matched |
| SQLite integrity | OK |
| Local quality criteria | 6/6 passed |
| Production release approved | No |

The syntax check and runner returned exit code 0. The runtime emitted a Starlette deprecation warning concerning the TestClient HTTP dependency; the tests passed without changing dependency versions.

[Raw report](phase19-quality-results.json) · [Quality gate source](../scripts/quality_gate.py)

Measurements use tiny generated records, sequential in-process requests and disposable SQLite recovery only. They do not measure network load, production service levels, model accuracy or security effectiveness. This phase adds no real integrations or deployment. The hosted GitHub Actions workflow is configured; its execution is not established by this local report.
