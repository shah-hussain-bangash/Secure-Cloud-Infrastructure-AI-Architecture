# Product Backlog

**SecureCloud AI | Phase 2 document 19 | v1.0 | Proposed detailed design**

Status: Draft for review. No real deployment, live integration, measured test results or certification is claimed. See the [foundation index](README.md).

## MVP epics and user stories
| ID | Priority | Story | Acceptance criterion |
|---|---|---|---|
| US-01 | Must | As an analyst, I see assigned inventory | Scoped synthetic asset and event view (FR-01) |
| US-02 | Must | I import generated records | Accepted/rejected/duplicate counts (FR-02) |
| US-03 | Must | I create a case from evidence | Persist case and link provenance (FR-03) |
| US-04 | Must | I request a draft or manually write one | Cited draft or abstention (FR-04) |
| US-05 | Must | I independently review an exact revision | Decision and rationale preserved (FR-05) |
| US-06 | Must | I record control evidence | Dated owner and status (FR-06) |
| US-07 | Must | I view a scoped dashboard and report | Filters and synthetic classification (FR-07) |
| US-08 | Must | I review identity and source status | Audited admin records (FR-08) |
| US-09 | Must | I distinguish stale from unavailable | Observation and last-success time (FR-09) |
| US-10 | Should | I see measured recovery evidence | Restore/rollback record (FR-10) |
| US-11 | Should | I review cloud inventory | Synthetic resource status and owner |
| US-12 | Should | I review device and facility metadata | Minimized generated data |
| US-13 | Should | I evaluate AI quality | Published synthetic corpus results |
| US-14 | Could | I compare approved read-only vendors | Reviewed feasibility and data scope |

## Prioritization and dependencies
Identity/contract decisions precede scoped inventory; inventory precedes evidence-linked cases; case lifecycle precedes independent review; draft contract precedes model evaluation; reporting depends on persisted records. Source integrations remain synthetic until authorization. Do not add an external action capability.

## Definition of ready
Owner, user value, requirement ID, expected result, data classification, dependency and test criteria assigned.

## Definition of done
Implementation reviewed; relevant tests actually run; failures recorded; UI states checked; documentation and evidence updated; no private data/secrets in committed artifacts. Product backlog entries remain planned until these conditions are met.
