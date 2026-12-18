# Software Requirements Specification

**SecureCloud AI | Foundation document 02 | v1.0 | Proposed design**

Status: Draft for architecture review. No implementation, live connection, benchmark, or certification is claimed. Aligned with the [project blueprint](Secure-Cloud-Infrastructure-AI-Architecture-Project-Blueprint.pdf).

## 1. Product boundary
A role-scoped web portal and typed API manage synthetic or explicitly approved read-only metadata. Source systems remain authoritative. Human owners perform operational changes outside SecureCloud AI.

## 2. Functional requirements
| ID | Requirement | Acceptance criterion |
|---|---|---|
| FR-01 | Tenant-scoped inventory | Authorized role receives own-tenant assets/events only |
| FR-02 | Validated event intake | Valid records persist; invalid and duplicate outcomes counted |
| FR-03 | Case workflow | Every allowed transition persists with actor and time; disallowed transitions fail safely |
| FR-04 | AI evidence summary | Draft cites permitted evidence; missing evidence is stated |
| FR-05 | Independent review | Author cannot approve own draft; changed version needs fresh review |
| FR-06 | Control evidence | Dated links, gaps and owners are recorded |
| FR-07 | Dashboard and export | Filtered charts and exports use authorized, classified data |
| FR-08 | Admin operations | Role changes and connector status changes are recorded |
| FR-09 | Source freshness | Stale and unavailable differ from healthy; observation time visible |
| FR-10 | Recovery evidence | Restore/rollback result includes revision, elapsed time and owner |

## 3. Actors and permissions
Analyst: inventory, case creation and draft. Reviewer: assigned review, not authorship of reviewed revision. Service owner: outcome evidence. Auditor: restricted evidence and exports. Administrator: identity/configuration only within granted scope. Actor and tenant are established by the service, not accepted as authority from an arbitrary request.

## 4. Workflow semantics
| State | Authorized transition |
|---|---|
| OPEN | Analyst adds evidence and prepares review |
| IN_REVIEW | Independent reviewer decides or returns for changes |
| APPROVED | Responsible owner may record an external outcome |
| REJECTED | Analyst revises; old decision remains historical |
| RESOLVED | Reviewer confirms outcome evidence |
| CLOSED | Read-only history; further issue opens linked case |
| NEEDS_EVIDENCE | Analyst supplies missing evidence; no closure |

Case state and recommendation revision state are separate; an unavailable model does not block manual drafting. Concurrent changes are handled explicitly, preserving history.

## 5. Non-functional requirements
| ID | Quality | Target (lab, not measured) |
|---|---|---|
| NFR-01 | Authorization | All defined allowed/denied fixtures pass |
| NFR-02 | Performance | p95 dashboard API below 500 ms under declared load |
| NFR-03 | Recovery | RTO <=30 min; RPO <=24 h in documented rehearsal |
| NFR-04 | Accessibility | Keyboard operability, labels, readable focus and contrast |
| NFR-05 | Privacy | No raw personal data in fixtures, model prompts or exports |
| NFR-06 | Maintainability | Typed contracts, versioned migrations, reproducible test setup |
| NFR-07 | Observability | Source freshness, failed jobs, latency and correlation references |

## 6. Contract and failure behavior
Conceptual resources: assets, events, cases, drafts, reviews, controls, evidence and audit exports. Responses distinguish validation error, unavailable dependency, conflict, not found/not authorized and accepted result without exposing private internals. Lists have bounded pagination and filters. Intake tracks event identity and duplicate status. No external actions are dispatched by AI.

## 7. Traceability
FR-01/08 map to [identity/security](05-Cybersecurity-Architecture.md); FR-02/09 to [data](08-Database-Architecture.md); FR-03/05/06 to [governance](07-Security-Governance-Framework.md); FR-04 to [AI](06-AI-Architecture.md); FR-07 to [UX](11-UI-UX-Design-Specification.md); all to [verification](12-Testing-Deployment-Strategy.md).
