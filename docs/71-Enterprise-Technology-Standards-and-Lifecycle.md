# Enterprise architecture standards and technology lifecycle management

## Scope
A read-only architecture review catalog for fictional standards proposals, not external standards certification, actual vendor lifecycle data or approval of changes.

The local fixture links seven proposals to documented architecture decisions, requirements and acceptance gates. It preserves independent review status and exposes a proposed owner and selection criterion per item. Lifecycle directions (maintain, modernize, evaluate, retirement proposal) represent review discussion only. There is no real asset retirement, purchase, configuration change or implementation authority.

```mermaid
flowchart LR
    A[Hypothetical standards fixture] --> R[Validate and reconcile]
    B[Existing architecture decisions] --> R
    C[Acceptance register] --> R
    R --> E[GET /api/technology-standards]
    E --> F[Read-only review catalog]
    F --> G[Local JSON export]
```

## Example portfolio
| Direction | Proposals |
|---|---:|
| Maintain | 3 |
| Modernize | 1 |
| Evaluate | 2 |
| Retirement proposal | 1 |

Two fictional exception requests remain pending proposed review; zero are approved. Invented impact and effort values are separate 1–3 ordinal examples, not measured technical debt or a prioritization score. The existing gate and decision references provide review sequencing context, not executed migration dependencies or approved dates.

Open Technology standards from Governance, filter by lifecycle direction, review the proposed criteria, debt examples and exception status, and export the complete catalog. Follow the linked acceptance assessment and delivery roadmap for context.

## Verification
[Local verification](../evidence/technology-standards-verification.md). Windows replay passed 195/195 tests; sampled Windows Edge verification passed 48/48 across four measured CSS views. [Browser evidence and captures](../evidence/technology-standards-browser-verification.md). Physical-device and independent acceptance remain outstanding.
