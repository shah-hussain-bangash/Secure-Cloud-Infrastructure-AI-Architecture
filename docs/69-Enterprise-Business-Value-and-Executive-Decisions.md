# Enterprise architecture business value and executive decisions

## Purpose

Show how a solution architect connects proposed technology workstreams to business outcomes, measures, expected review decisions and cost assumptions. This is a synthetic workshop tool. It supplies neither actual performance nor investment recommendations.

## Architecture

```mermaid
flowchart LR
    A[Invented business value fixture] --> R[Read-only reconciliation]
    B[Executive workstream and scenario report] --> R
    C[Architecture acceptance report] --> R
    D[Fictional GRC report] --> R
    R --> E[GET /api/business-value]
    E --> F[Business value dashboard]
    F --> G[Local JSON export]
```

The strict fixture requires one objective per existing workstream, one value example per existing planning scenario, integer nonnegative amounts, bounded percentage examples, consistent KPI direction and no approval or measurement claim. Requirement, owner, decision and gate references come from the existing executive planning report; fictional risks are joined only where requirement IDs overlap. The association does not establish causation or a measured risk rating.

## Proposed objectives

| Workstream | Illustrative measure | Invented baseline | Proposed target |
|---|---|---:|---:|
| Sponsor and owner scope | Ownership coverage | 60% | 100% |
| Privacy and evidence | Completeness criteria | 70% | 95% |
| Identity and cloud design | Median review turnaround | 10 days | 6 days |
| AI and experience | Representative task criteria | 75% | 90% |
| Support and release | Availability objective | 95% | 99% |

Every target is hypothetical and unapproved. All observed values are null. The availability example is a proposed discussion target, not a measured service-level agreement or objective.

## One-year illustration (AED)

| Scenario | Initial example cost | Operating example | Gross benefit example | Year-one TCO | Net value | Simple ROI |
|---|---:|---:|---:|---:|---:|---:|
| Foundation | 45,000 | 8,000 | 35,000 | 53,000 | -18,000 | -33.96% |
| Foundation and evaluation | 110,000 | 20,000 | 155,000 | 130,000 | 25,000 | 19.23% |
| Full planning package | 135,000 | 30,000 | 150,000 | 165,000 | -15,000 | -9.09% |

Initial costs are reused from the existing fictional executive scenarios. Operating and gross benefit figures are new invented inputs. TCO = initial + operating cost; net value = gross benefit - TCO; simple ROI = net value / TCO × 100, rounded to two decimals. This limited one-year model excludes tax, financing, discounting, uncertainty and separate fictional FinOps numbers. It is not a financial forecast; no scenario is recommended or authorized.

## Local workflow

1. Open Business value under Governance.
2. Review the objective cards, proposed owners, measurement plans and risks.
3. Search for a workstream or requirement, such as IAM-02.
4. Compare the example cost arithmetic and export the full read-only report.
5. Open linked executive, delivery and GRC views; actual review and decision-making remain outside this module.

[Verification](../evidence/business-value-verification.md). Owner-reported Windows replay passed 185/185 tests. Sampled Windows Edge browser verification passed 48/48 checks across four measured views. [Browser evidence and screenshots](../evidence/business-value-browser-verification.md).
