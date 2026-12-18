# API Specification

**SecureCloud AI | Phase 2 document 15 | v1.0 | Proposed detailed design**

Status: Draft for review. No real deployment, live integration, measured test results or certification is claimed. See the [foundation index](README.md).

## Scope
Conceptual internal application contract for a local synthetic reference prototype. The API manages records and review decisions only. It contains no scanning, exploitation, containment or external administration endpoints. Routes below are proposed names, not deployed services.

| Resource | Operation | Purpose |
|---|---|---|
| Inventory | Read asset/event records | Browse authorized generated records |
| Fixture intake | Submit generated event dataset | Return validation summary |
| Cases | Create/read/update case notes | Record analyst-owned review workflow |
| Drafts | Request or save draft | Produce versioned advisory text |
| Reviews | Record independent decision | Bind rationale to current revision |
| Outcomes | Record owner-supplied evidence | Record external outcome, never dispatch |
| Controls | Read/add evidence record | Maintain scoped control register |
| Reports | Read sanitized summary | Export reviewed synthetic findings |
| Health | Read dependency status | Distinguish available, stale and unavailable |

## Common contract
Inputs and outputs are versioned structured records. Scope is established through authenticated application identity. Required fields and value constraints are documented in [data contracts](17-Data-Contracts.md). Lists provide bounded pagination; response metadata carries data classification, observation time if relevant and correlation reference.

## Example synthetic responses
```json
{"dataset":"campus-demo-v1","classification":"synthetic","accepted":3,"rejected":1,"duplicates":1}
```
```json
{"case_id":"CASE-DEMO-01","status":"IN_REVIEW","draft_revision":2,"evidence_refs":["EVT-DEMO-02"],"environment":"synthetic"}
```
These are illustrative records, not evidence from a real system.

## Error categories
Invalid input, unavailable dependency, conflict, missing/unavailable resource, insufficient authorization and incomplete evidence. Errors should be understandable without exposing sensitive internals. Model failure preserves manual workflow. No externally supplied tenant field or model output grants authority.

## Contract acceptance
Validate schema examples, omitted fields, malformed synthetic fixtures, duplicate records, bounded result sets, documented role expectations, version conflicts and error consistency. Freeze contract version only after implementation and test evidence.
