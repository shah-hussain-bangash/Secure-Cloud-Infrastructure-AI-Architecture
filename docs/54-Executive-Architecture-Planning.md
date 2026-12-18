# Executive architecture reporting and decision dashboard

## Objective

Demonstrate how a solution architect can communicate proposed scope, ownership, decision checkpoints and illustrative investment trade-offs to a fictional sponsor. This report is not a real business case, procurement study, financial recommendation, estimate, authorization or release approval.

## Planning views

The fixed fictional fixture defines five workstreams in three proposed windows: foundation, evaluation and acceptance review. Each workstream has a role owner, an example cost, a decision topic and explicit architecture requirement and acceptance gate references. The report preserves the catalog's original evidence labels; all five decisions remain proposed only.

| Scenario | Illustrative cost (AED) | Difference from arbitrary 120,000 AED example envelope |
|---|---:|---:|
| Foundation scope | 45,000 | 75,000 below |
| Foundation and evaluation | 110,000 | 10,000 below |
| Full planning package | 135,000 | 15,000 above |

The scenarios are overlapping alternatives, not additive purchases. The bars compare hypothetical costs with a common fictional envelope. A scenario within the envelope is not feasible or approved solely for that reason. No benefit estimates, savings or ROI are fabricated. Real scope, baseline, benefit measures, quotes, effort, support costs, funding and governance decisions would require separate sponsor-approved evidence.

## Architecture decisions and release governance

The existing [technology decisions](architecture/technology-decisions.md) and [delivery gates](architecture/delivery-operating-model.md) are retained. This dashboard provides a planning cross-reference, not a replacement or change to those records. The gate status G5 remains not approved. Proposed windows are not scheduled dates or commitments.

## Design and local use

```mermaid
flowchart LR
    A[Fictional workstream and scenario inputs] --> C[Executive report]
    B[Existing architecture evidence catalog] --> C
    C --> D[Read-only local API]
    D --> E[Scenario comparison and workstream register]
```

Select **Executive planning** in the local workspace. The read-only `GET /api/executive-plan` returns the fixed scenario arithmetic and original evidence statuses. No actions purchase, approve, schedule, deploy or change infrastructure. Failed dashboard refresh clears this report and displays unavailable status.

[Local verification](../evidence/executive-planning-verification.md).
