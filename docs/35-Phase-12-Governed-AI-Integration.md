# Phase 12 — Governed AI integration reference and evaluation

## Status

A structured mock-provider boundary is integrated into the existing synthetic case-draft workflow. It exercises evidence minimization, response schema validation, exact fact matching, abstention, policy versioning and revision-bound illustrative review. The provider is a deterministic stub, not a trained model or cloud AI integration. No external actions or operational recommendations exist.

```mermaid
flowchart LR
  F[Generated event and asset fixture] --> B[Source contract]
  B --> P[Minimal immutable fact packet]
  P --> M[Deterministic structured stub]
  M --> S[Strict response contract]
  S --> G[Exact evidence matching]
  G -->|Admitted| D[Advisory draft]
  G -->|Not admitted| A[Abstain]
  D --> H[Illustrative revision-bound human review]
  H --> R[Local decision history]
```

## Contract and governance

| Component | Implemented behavior |
|---|---|
| Source validation | Only the pre-existing generated event/asset conditions are admitted |
| Minimal packet | Event ID, asset ID, category and observed timestamp; no analyst notes or rationale |
| Structured candidate | Strict outcome and fact fields; additional fields and wrong types rejected |
| Evidence gate | All four returned facts must match the admitted packet exactly |
| Abstention | Invalid source, invalid shape, mismatched evidence, provider abstention or failure produces no summary/references |
| Output composition | Existing deterministic summary composed from admitted fields, not unconstrained provider text |
| Review | Admitted output remains pending illustrative revision review, with no automatic case-state change |
| Trace | Provider identifier, policy version, decision and reason are persisted with newly created drafts |
| Evaluation | Fixed cases through the same boundary; summary and scenario result API and dashboard |

Existing stored revisions remain readable; earlier drafts do not have Phase 12 metadata. No arbitrary model input submission, provider selection or external tool interface is exposed. The legacy Phase 5 evaluation remains unchanged to preserve historical contract baselines.

## Future enterprise model acceptance (not implemented)

An organization-approved model may be evaluated in a separately authorized isolated environment. Prior to enabling it, establish dataset approval, provider and model version provenance, privacy review, response contract adherence, independently curated evaluation cases, human quality assessment, latency/cost measurement and change-control gates. Production monitoring must distinguish abstention and invalid-response rates from genuine factual quality and include drift and incident escalation plans.

The current mock tests do not measure model accuracy, hallucination rates, inference latency or production monitoring. Actual independent reviewer identity remains pending, as explained in Phase 10. The application is unauthenticated, synthetic and restricted to local loopback.

## Verification

- 58/58 Python tests passed (48 prior + 10 new).
- 16/16 fixed provider-contract scenarios matched: 3 admitted synthetic drafts, 13 abstentions.
- JavaScript syntax and Python compilation passed.
- Browser rendering remains pending.

Open the AI governance section of the local dashboard and confirm counts and limitations. Create a fictional case and draft; inspect the new evidence gate reason and policy identifier. The draft remains pending until the existing illustrative review step.

[Raw contract results](../evidence/phase12-governance-results.json) · [Verification](../evidence/phase12-local-verification.md)

Next: Phase 13 — authorized cloud integration architecture and synthetic connector contract, without connecting to external infrastructure.
