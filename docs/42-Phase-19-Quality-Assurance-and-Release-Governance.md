# Phase 19 — Quality assurance and release governance

The purpose is consistent, auditable **local reference** acceptance. This phase does not add production deployment, operational integrations, authentication, or security assurance.

## Verification pipeline

```mermaid
flowchart LR
  C[Repository change] --> S[JavaScript syntax check]
  S --> U[Python tests]
  U --> I[Integrated synthetic rehearsal]
  I --> M[12 read API measurement coverage]
  I --> R[Disposable recovery]
  M --> G[Local quality decision]
  R --> G
  G --> E[JSON evidence]
```

A failed syntax check or quality gate exits nonzero. The local gate requires all six criteria below; any missing or failed criterion blocks local acceptance. Production approval remains false even when the local gate passes.

| Gate | Rule |
|---|---|
| Test suite | At least 86 tests, no failures, errors, skips or unexpected/expected failure outcomes |
| Integrated checks | All 16 named workflow and recovery checks present and true |
| Fixed scenarios | Exact 58/58 across four generated contract suites |
| Measurement coverage | 30 sequential in-process samples for each of 12 read APIs |
| Disposable recovery | All sampled API payloads equal after SQLite restore; integrity result OK |
| Scope | Synthetic classification and no production approval |

Latency is recorded, not used as a production service target. Previous Phase 14 records remain historical (11 endpoints). Phase 19 extends the rehearsal to the architecture governance register as well.

## Reproduce locally

From the repository root using the existing Python 3.12 environment:

```powershell
.\.venv\Scripts\python.exe -m scripts.quality_gate
```

To retain a fresh report use `--output quality-results.json` (the destination must not exist). This runner discovers tests, executes the disposable rehearsal after successful tests and returns a structured local acceptance decision. A failed quality gate returns exit status 1. No existing workspace database is read.

## Continuous integration workflow

[Reference-quality workflow](../.github/workflows/phase19-reference-quality.yml) runs dependency setup from the pinned requirements, syntax validation, quality gate and JSON artifact retention for 14 days. It is configured for pull requests, pushes to main and manual dispatch. It has read-only repository permissions and performs no deployments. Hosted execution was checked: the initial push-triggered run reported failure, without accessible diagnostic logs or step details. See [observed hosted status](../evidence/phase19-hosted-ci-status.md). Hosted acceptance remains open. The local Linux and Windows runs passed independently.

## Operational readiness

The reference quality gate is not a production release process. The proposed next-stage acceptance owners and gates remain documented in the [operating model](architecture/delivery-operating-model.md). Independent security/privacy review, representative user evaluation, identity enforcement, approved model evaluation and actual platform/runtime validation are outstanding.

- [Executed local verification](../evidence/phase19-local-verification.md)
- [Raw Linux quality report](../evidence/phase19-quality-results.json)
- [Raw Windows quality report](../evidence/phase19-windows-quality-results.json)

**Phase 20 follow-up:** the second hosted quality job did not start due to a GitHub account billing/spending-limit condition, as reported by the Actions UI. [Diagnosis](../evidence/phase20-hosted-ci-diagnosis.md).

**Supplemental release update:** the minimum Python suite size is now 89 after the end-user computing usability enhancement; the Phase 19 table describes the original 86-test baseline. See [new verification](../evidence/euc-usability-verification.md).
