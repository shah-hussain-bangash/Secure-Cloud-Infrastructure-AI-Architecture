# Enterprise delivery management dashboard

## Purpose and scope

Make the existing hypothetical delivery roadmap reviewable in the local architecture portal. No actual implementation dates, staffing commitments, budget approval, cloud connectivity, independent acceptance or production release are implied.

## Data flow

```mermaid
flowchart LR
    A[Delivery planning scenario] --> D[Read-only reconciliation]
    B[Acceptance register] --> D
    C[Fictional FinOps report] --> D
    D --> E[GET /api/delivery-plan]
    E --> F[Delivery management dashboard]
    F --> G[Local JSON export]
```

The scenario is the stored source in [delivery-planning-scenario.json](architecture/delivery-planning-scenario.json). The report validates ordered gate IDs, exact requirement membership, proposed counts, gate dispositions, positive ordered effort ranges and per-provider fictional cloud amounts. The runtime uses the existing validated acceptance and FinOps reports. Inconsistent source data fails validation, instead of silently changing the numbers.

## Workstreams and decision gates

| Gate | Proposed review workstream | Illustrative person-days | Current local disposition |
|---|---|---:|---|
| G0 | Business case | 3–5 | Hypothetical only |
| G1 | Architecture and ownership | 5–8 | Independent review pending |
| G2 | Local reference review | 2–4 | Prior local verification recorded |
| G3 | Experience review | 5–10 | Partial evidence; pending |
| G4 | Separately authorized evaluation | 10–20 | Not started |
| G5 | Release decision | 3–5 | Not approved |
| Total | Hypothetical effort only | 28–52 | No actual delivery commitment |

Each card provides the proposed review owner, preceding gate as an illustrative review order, requirement counts and expected exit artifact. The ordering is not an approved schedule or critical path. Actual staffing, rates and dates require a separately negotiated scope.

## Example monthly cloud amounts

| Provider | Cost (AED) | Envelope (AED) | Envelope minus cost |
|---|---:|---:|---:|
| Azure | 300 | 280 | -20 |
| AWS | 220 | 240 | 20 |
| GCP | 230 | 250 | 20 |
| Total | 750 | 770 | 20 |

All amounts are invented and exclude labor, implementation, actual cloud prices, licenses, hosting and support. Neither the total nor individual envelopes are authorized spending.

## Local demonstration

Open the local portal, choose Delivery management in Governance, inspect six cards, search for G4 or CYB-03, clear the search and export the complete hypothetical JSON plan. The links lead to the related assessment and FinOps sections. No state changes or external actions are performed by this module.

## Verification and outstanding work

- [Local verification record](../evidence/delivery-dashboard-verification.md).
- Windows replay: owner-reported 180/180 tests. Sampled browser verification: 48/48 checks across four measured Edge views. [Evidence and captures](../evidence/delivery-browser-verification.md).
- Independent review, representative enterprise evaluation and production release decisions remain outside the demonstrated scope.
