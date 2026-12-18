# Delivery gates and operating model

## Proposed responsibility matrix

A = accountable, R = responsible, C = consulted. This is a proposed organizational model, not a record of real personnel or approvals.

| Work item | Sponsor | Architecture | Domain owner | Governance/privacy | Delivery/operations |
|---|---|---|---|---|---|
| Business outcomes and scope | A | R | C | C | C |
| Design and trade-offs | C | A/R | C | C | C |
| Evidence classification and permitted use | C | C | R | A | C |
| Domain service ownership | C | C | A/R | C | C |
| Quality and release evidence | C | C | C | C | A/R |
| Acceptance and residual risks | A | R | C | C | C |
| Operational support and recovery ownership | C | C | C | C | A/R |

## Decision gates

| Gate | Required evidence | Present status |
|---|---|---|
| G0 — business case | Sponsor, scope, purpose, stakeholders, affordability | Hypothetical portfolio brief only |
| G1 — architecture review | Domain boundaries, data lifecycle, decisions, risk ownership and independent review | Phase 17 draft package; independent review pending |
| G2 — local reference | Generated workflows, deterministic contracts and recovery rehearsal | Prior local verification complete |
| G3 — experience review | Representative task completion, accessibility, broader browser matrix | 12 sampled Edge checks; comprehensive review pending |
| G4 — isolated enterprise evaluation | Sponsor-approved non-production scope, platform readiness and independent governance/quality assessment | Not started |
| G5 — release decision | Approved security/privacy assessment, service objectives, recovery, operations and change governance | Not approved |

A later gate may not be marked passed solely because a document exists. Keep the current application local and synthetic until a separately authorized delivery project passes necessary gates.

## Proposed measures and acceptance owners

| Measure | Collection approach | Acceptance owner | Evidence status |
|---|---|---|---|
| Evidence ownership coverage | Ratio of admitted records with approved owner/source labels | Domain/data owners | No real estate measurement |
| Review completion | Completed cases / eligible cases within agreed review window | Governance lead | Local workflow illustrated; no real usage |
| User task completion | Representative task success, time and user feedback | Product owner | Sample browser interaction verification only |
| Advisory quality | Independently scored groundedness, uncertainty and review outcomes on approved examples | AI governance owner | No trained-model evaluation |
| Service reliability and recovery | Representative approved workload and recovery observations against agreed objectives | Service owner | Disposable SQLite recovery only |
| Cost and effort | Actual allocated operating spend and measured handling time | Sponsor | No cost saving or ROI claim |

Targets are to be negotiated before pilot measurement, with baseline and sample size recorded. Local latency is not a service-level guarantee.

## Handoff checklist

- Name the responsible service owners and approved business purpose.
- Review architectural boundaries and classify allowed evidence.
- Review proposed requirements and decisions with stakeholders.
- Define acceptance methods, limitations and accountable sign-off.
- Capture actual results separately from plans and generated examples.
- Preserve unresolved risks and change history in the decision record.

No production rollout or operational connection is authorized by this portfolio package.
