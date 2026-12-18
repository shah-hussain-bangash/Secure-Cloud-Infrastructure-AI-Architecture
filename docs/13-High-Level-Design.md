# High-Level Design (HLD)

**SecureCloud AI | Phase 2 document 13 | v1.0 | Proposed detailed design**

Status: Draft for review. No real deployment, live integration, measured test results or certification is claimed. See the [foundation index](README.md).

## System context
SecureCloud AI is a defensive, advisory reference platform. Its initial environment is a fictitious education campus with synthetic resources and events. Approved source owners remain authoritative; the portal neither controls infrastructure nor executes remediation.

```mermaid
flowchart LR
  S[Generated fixtures and approved read-only sources] --> N[Validation and normalization]
  N --> D[(Canonical database)]
  U[Authorized operators] --> P[Web portal]
  P --> A[Application API]
  A --> D
  A --> M[Draft-only model service]
  M --> A
  A --> R[Independent review and evidence]
  R --> D
  A --> E[Scoped reports]
  A --> O[Minimized health metrics]
```

## Component boundaries
| Component | Owns | Does not own |
|---|---|---|
| Portal | Accessible presentation, case forms, state display | Authorization decisions |
| API | Tenant/role scope, validation, business transitions | Vendor administration |
| Intake | Fixture parsing, duplicate/rejected counts | Source-system changes |
| Inventory | Assets, source freshness, event evidence | Claims about assets not observed |
| Cases and reviews | Versioned drafts, independent decisions, history | Remediation execution |
| AI provider interface | Evidence-grounded draft/abstention | External tools or authorization |
| Data service | Persistence, transactions, lifecycle | Raw personal surveillance |
| Reporting | Authorized sanitized summaries | Certification |
| Health service | Dependency state and measurement | Secrets or personal payloads |

## Deployment view and evolution
Local lab: portal, modular API, PostgreSQL, deterministic model fixture and test identity provider. Staging: separate approved environment after local acceptance. Evaluate approved read-only cloud, endpoint and facilities source feed independently, with owner sign-off. Start with a single deployable application; split components only if measured workload or ownership separation warrants it.

## Cross-cutting quality criteria
Traceability (case/evidence/revision IDs), privacy by design, scope separation, bounded reads, explicit failures, repeatable builds, accessibility, and recoverability. Identity decisions remain independent of AI output. No action route from AI or the portal to third-party controls.

## Design review checklist
Review component ownership, data flow, dependencies, data classes, environment separation and failure modes. Trace BR-01 through BR-06 to FR-01 through FR-10 and record unresolved ADRs and review comments before implementation.
