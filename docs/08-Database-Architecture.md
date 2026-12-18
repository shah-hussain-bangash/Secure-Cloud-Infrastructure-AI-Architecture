# Database Architecture

**SecureCloud AI | Foundation document 08 | v1.0 | Proposed design**

Status: Draft for architecture review. No implementation, live connection, benchmark, or certification is claimed. Aligned with the [project blueprint](Secure-Cloud-Infrastructure-AI-Architecture-Project-Blueprint.pdf).

## 1. Storage model
Use PostgreSQL as the initial transactional source for lab records. A separate search service is optional only if measured needs justify it. Store synthetic and minimized metadata, not raw personal surveillance or secrets.

```mermaid
erDiagram
  TENANT ||--o{ ASSET : owns
  TENANT ||--o{ EVENT : contains
  ASSET ||--o{ EVENT : referenced_by
  TENANT ||--o{ CASE : contains
  CASE ||--o{ CASE_EVIDENCE : references
  CASE ||--o{ DRAFT : has_revision
  DRAFT ||--o{ REVIEW : has_decision
  TENANT ||--o{ CONTROL : maintains
  CONTROL ||--o{ CONTROL_EVIDENCE : has
  TENANT ||--o{ AUDIT_RECORD : records
```

## 2. Conceptual schema
| Entity | Key fields | Integrity expectations |
|---|---|---|
| Tenant / role assignment | Tenant, pseudonymous actor, role, lifecycle | Explicit membership and ownership |
| Asset | Asset ID, type, owner ref, source, observed time | Tenant-contained identity |
| Event | Event ID, source, category, observed time, severity, evidence ref, validation | Source identity and duplicate handling |
| Case | Case ID, owner, state, timestamps | Valid workflow transitions |
| Case evidence | Case ID, source ref, classification | Same authorized tenant |
| Draft | Draft ID, case, revision, model version, uncertainty | Version history |
| Review | Review ID, revision, reviewer, decision, rationale | Independent decision |
| Control / evidence | Control ID, owner, status, observed time, reference | Evidence provenance |
| Audit | Actor ref, action, object ref, result, time, correlation ID | Restricted append-oriented history |

## 3. Lifecycle
Normalize event time to UTC and retain source observation vs receipt time. Preserve original source references and validation state. Duplicate records do not silently overwrite evidence. Record corrections as revisions. Use bounded lists, explicit state updates and consistent transaction boundaries. An approved reviewer accesses the specific revision, not a mutable summary.

## 4. Privacy and retention
Classify each field as public synthetic, internal, restricted or excluded. Retention durations remain proposed until owner approval. Do not import personal names, contact details, biometric data, video or credentials for the MVP. Delete disposable synthetic data through documented lifecycle review; separately preserve necessary sanitized test evidence. Test backup and restore with generated records.

## 5. Acceptance
Verify referential consistency, duplicate handling, tenant-scoped queries, version and case history, sanitized export, and a restore rehearsal. Schema migrations require revision and compatibility review before staged rollout.
