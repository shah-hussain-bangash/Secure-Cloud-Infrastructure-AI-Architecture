# Enterprise architecture service performance and operational excellence

## Objective

Connect the fictional service catalog with proposed service-level objectives, availability arithmetic, demand/capacity examples, acknowledgement and continuity references, and suggested improvement discussions. This module is a read-only local reference, not live monitoring or infrastructure management.

```mermaid
flowchart LR
    A[Invented performance inputs] --> R[Read-only reconciliation]
    B[ITSM fictional service catalog and reviews] --> R
    C[Continuity tabletop report] --> R
    R --> E[GET /api/service-performance]
    E --> F[Service performance dashboard]
    F --> G[Local JSON export]
```

The strict fixture requires one example per existing service. Missing inputs remain unknown. Percentages use two-decimal display rounding; status is calculated using exact integer comparisons. Actual observed fields remain null, and approval flags false.

## Illustrative service examples

| Service | Availability example | Proposed target | Demand/capacity example |
|---|---:|---:|---:|
| Evidence data workspace | 99.50% | 99.50% | 80.00% |
| Architecture workspace | 98.20% | 99.00% | 95.00% |
| End-user computing support | Unknown | 98.00% | Unknown |
| Facilities evidence review | 99.00% | 99.20% | 75.00% |

Eligible and unavailable minutes are invented. Availability = (eligible minutes − unavailable minutes) / eligible minutes × 100. Demand/capacity = invented demand units / invented capacity units × 100. The inclusive 85% example review threshold is not a real capacity limit, measured utilization or automatic scaling rule. No service target is approved. A rounded display can equal a target while the exact ratio remains below it.

The ITSM acknowledgement counts and continuity RTO/RPO targets and outcome labels are existing fictional references, not measured SLA or recovery evidence. Proposed improvement text is for review discussion only; no operational action is performed.

## Demonstration

Open Service performance under Workspace. Filter by example availability status, including Unknown, examine proposed owner and service references, then export the full hypothetical plan. The linked service management, continuity and business value dashboards provide context.

## Verification

[Local verification](../evidence/service-performance-verification.md). Owner-reported Windows replay passed 190/190 tests. Sampled Windows Edge verification passed 48/48 checks across four measured views. [Browser evidence and captures](../evidence/service-performance-browser-verification.md); no production approval or physical-device testing.
