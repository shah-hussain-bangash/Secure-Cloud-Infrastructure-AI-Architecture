# Low-Level Design (LLD)

**SecureCloud AI | Phase 2 document 14 | v1.0 | Proposed detailed design**

Status: Draft for review. No real deployment, live integration, measured test results or certification is claimed. See the [foundation index](README.md).

## Application decomposition
Proposed logical folders: `apps/web`, `services/api`, `packages/contracts`, `fixtures`, `tests`, `infra`, `evidence`. These are design targets, not existing running services.

| Module | Responsibility | Inputs / outputs |
|---|---|---|
| inventory | Asset/event views | Scoped filters -> bounded result |
| intake | Synthetic record classification | Fixture -> accepted/rejected/duplicate counts |
| cases | Case state and evidence references | Case request -> persisted case version |
| drafts | Model-independent draft contract | Selected permitted evidence -> draft or abstention |
| reviews | Independent decision history | Exact draft revision -> reviewer decision |
| controls | Control and risk evidence | Dated records -> owner/status |
| reporting | Sanitized evidence summary | Scoped query -> export |
| health | Dependency state | Last success/failure -> health indicator |

## Case lifecycle
```mermaid
stateDiagram-v2
 [*] --> OPEN
 OPEN --> IN_REVIEW: submit draft or manual note
 IN_REVIEW --> APPROVED: independent decision
 IN_REVIEW --> REJECTED: return / reject
 IN_REVIEW --> NEEDS_EVIDENCE: insufficient support
 NEEDS_EVIDENCE --> OPEN: add evidence
 REJECTED --> OPEN: new draft revision
 APPROVED --> RESOLVED: record externally performed work
 RESOLVED --> CLOSED: review outcome evidence
```
A modified draft invalidates its pending approval; historical reviews remain unchanged. Case and recommendation state are distinct. Closure requires evidence review. No system action is executed by this state machine.

## Data and consistency decisions
Each domain record has a stable identifier, tenant context and relevant timestamps. Case transitions and decisions are persisted together with corresponding history. Repeated fixture intake yields a visible duplicate count rather than replacing evidence. Concurrent edits receive an explicit conflict and require refreshed review. Time fields use UTC; source observation and ingestion are separate.

## Failure handling
| Condition | Behavior |
|---|---|
| Invalid fixture | Reject with a safe explanation and count |
| Unavailable model | Manual draft path |
| Unsupported claim | Flag draft for review/abstain |
| Stale feed | Show last observed time; mark as stale |
| Version conflict | Preserve history; ask user to refresh |
| Missing or denied evidence | No unauthorized data displayed |
| Storage unavailable | Explicit unavailable state; no false success |

## Unit boundaries and tests
Domain validation, case state changes, draft contract, decision rules, report inclusion and freshness classification have isolated testable responsibilities. Integration tests cover persistence, authorized scope, state consistency and manual fallback. See [Phase 1 testing](12-Testing-Deployment-Strategy.md).
