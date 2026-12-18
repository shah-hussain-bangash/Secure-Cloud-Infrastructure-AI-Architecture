# Risk & Control Register

**SecureCloud AI | Phase 2 document 18 | v1.0 | Proposed detailed design**

Status: Draft for review. No real deployment, live integration, measured test results or certification is claimed. See the [foundation index](README.md).

## Risk register
Likelihood/impact values below are qualitative draft planning judgments, not assessment conclusions. No residual-risk acceptance has occurred.

| ID | Risk | Impact | Proposed treatment | Owner | Status |
|---|---|---|---|---|---|
| R-01 | Inappropriate data access | High | Define scope, review authorized role cases | Identity owner | Open |
| R-02 | Sensitive or unnecessary source data | High | Synthetic default, field review | Privacy owner | Open |
| R-03 | Stale inventory interpreted as current | Medium | Distinct freshness status, timestamp | Source owner | Open |
| R-04 | Unsupported AI claim | High | Evidence and independent review | AI lead | Open |
| R-05 | Reviewer conflict | High | Independent decision and version history | Governance owner | Open |
| R-06 | Dependency outage | Medium | Manual fallback, recovery rehearsal | Service owner | Open |
| R-07 | Unapproved source connection | High | Authorization gate and scope record | Sponsor | Open |
| R-08 | Excessive infrastructure cost | Medium | Local first, budget review | Infrastructure owner | Open |
| R-09 | Misleading portfolio claims | Medium | Report measured evidence and limits | Architecture lead | Open |

## Control traceability
| Control | Linked risks | Evidence to prepare |
|---|---|---|
| GOV-01 Source authorization | R-02,07 | Reviewed data inventory |
| GOV-02 Identity scope | R-01 | Role and scope test results |
| GOV-03 Independent review | R-05 | Revision and reviewer scenarios |
| GOV-04 Evidence provenance | R-03 | Freshness and source-reference checks |
| GOV-05 AI assurance | R-04 | Supported claims and abstention evaluation |
| GOV-06 Data lifecycle | R-02 | Privacy and retention review |
| GOV-07 Release governance | R-06,08 | Restore, rollback, cost and approval evidence |
| GOV-08 Audit integrity | R-09 | Dated sanitized evidence |

## Review procedure
Record owner, observed evidence, likelihood/impact, mitigation status, residual risk, exception expiry and decision rationale. High-impact unresolved findings block relevant acceptance. Document applicable reference framework mappings only after scope review; do not imply standards certification or legal compliance.
