# Phase 14 — Integrated reference release validation

## Decision

**Accepted as a local synthetic architecture portfolio reference; not approved for production or external exposure.** Fourteen reference milestones are documented. Browser functional acceptance and independent security review remain pending. Phase 14 is a verification and documentation milestone; the application API version remains 0.13.0.

## Integrated architecture

```mermaid
flowchart LR
  F[Generated campus fixtures] --> I[Validated evidence inventory]
  C[Generated cloud batches] --> N[Normalized planning inventory]
  I --> K[Local case]
  K --> E[Structured mock response and evidence gate]
  E --> D[Revisioned advisory draft]
  D --> H[Illustrative review]
  H --> DB[(SQLite case and decision history)]
  DB --> R[Aggregate governance report]
  P[Identity policy rehearsal] --> UI[Local dashboard]
  N --> UI
  R --> UI
  E --> UI
  DB --> B[Disposable backup and restore verification]
```

The identity policy rehearsal does not enforce access to the application. The cloud normalization and model boundary do not connect to external systems. The app remains unauthenticated and local-only.

## Local acceptance and measurements

| Evidence | Result in the Linux development lab |
|---|---|
| Complete automated suite | 71/71 passed |
| Integrated workflow and recovery checks | 16/16 passed |
| Fixed assistant, identity, response and connector scenarios | 58/58 matched |
| GET API routes measured | 11 |
| Sequential in-process samples | 330 |
| Maximum endpoint p95 | 3.634 ms |
| Synthetic backup / restore and compare | 0.802 ms / 21.062 ms |
| All 11 API payloads equal after restore | Yes |
| SQLite integrity | ok |
| Portable migration and restore subchecks | 6/6 passed |

The benchmark is one small local run of sequential warmed requests with JSON response parsing, not a network benchmark, concurrent-user test or service-level guarantee. Fixed scenario agreement is not an actual AI accuracy or security efficacy metric. Backup and restore measurements do not prove production RTO/RPO. [Raw run](../evidence/phase14-release-results.json).

## Acceptance gates

| Release gate | Current decision | Residual requirement |
|---|---|---|
| Local synthetic application contract | Pass | Reproduce on owner machine |
| Generated evidence and revision workflow | Pass | Independent authenticated reviewer not available |
| Local SQLite migration/recovery | Pass | PostgreSQL runtime and persistence adapter not validated |
| Static dashboard/API integration | Pass | Browser visual, keyboard and interaction acceptance pending |
| Identity and access governance | Design/rehearsal only | Real identity federation, enforced authorization, tenant isolation |
| AI governance | Mock contract only | Approved model integration and independent quality assessment |
| Multi-cloud integration | Generated contract only | Approved read-only sandbox integrations and validation |
| Deployment | Local loopback only | Tested staging, dependency review, operational readiness, external audit if applicable |
| Production release | **Not approved** | All required gates and organization approvals |

No compliance certification, operational telemetry or real incident handling claim is made.

## Reproduce

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m scripts.verify_release
```

The integrated runner uses fresh temporary generated data, checks the 11 read APIs and case/draft lifecycle, preserves a superseded revision, confirms review separation at the workflow level, checks aggregate export minimization, restores a disposable copy, runs the portable migration rehearsal and emits results. It accepts no existing database path.

Read the [browser acceptance checklist](32-Phase-9-Enterprise-Dashboard.md#windows-browser-acceptance-checklist), including identity, AI governance and cloud connector sections added later. Do not expose the unauthenticated service on a public endpoint.

[Final portfolio architecture handoff](38-Portfolio-Architecture-Handoff.md) · [Verification evidence](../evidence/README.md)
