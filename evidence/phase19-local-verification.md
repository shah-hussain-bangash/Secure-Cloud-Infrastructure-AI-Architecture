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

Measurements use tiny generated records, sequential in-process requests and disposable SQLite recovery only. They do not measure network load, production service levels, model accuracy or security effectiveness. This phase adds no real integrations or deployment. Separate Windows verification and the observed hosted CI status are provided below.

## Windows quality gate

Executed on the authorized Windows development PC with Python 3.12.10. **86/86 automated tests, 16/16 integrated checks, 58/58 fixed scenarios, 6/6 gate criteria passed.** 360 sequential in-process samples over 12 read APIs, highest p95 4.413 ms. Disposable restore and comparison 61.583 ms, matching payloads and integrity OK. Exit code 0. The standalone JavaScript syntax check was performed in Linux; Windows ran the Python quality gate only.

[Windows raw report](phase19-windows-quality-results.json) · [Observed hosted CI status](phase19-hosted-ci-status.md). Hosted CI failure is not a local acceptance pass and remains an open diagnostic task.

The later [Phase 20 diagnosis](phase20-hosted-ci-diagnosis.md) identifies the second quality job's account billing/spending-limit blocker. Hosted acceptance remains open.
