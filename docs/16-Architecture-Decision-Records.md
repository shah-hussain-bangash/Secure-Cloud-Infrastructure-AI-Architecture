# Architecture Decision Records (ADRs)

**SecureCloud AI | Phase 2 document 16 | v1.0 | Proposed detailed design**

Status: Draft for review. No real deployment, live integration, measured test results or certification is claimed. See the [foundation index](README.md).

## Decision register
All decisions are proposed for architecture review; no vendor selection or deployment is finalized.

| ADR | Decision | Alternative considered | Rationale / trade-off | Revisit trigger |
|---|---|---|---|---|
| 001 | Modular monolith first | Distributed microservices | Simpler local delivery; less independent scale | Measured service bottleneck |
| 002 | PostgreSQL canonical storage | Dedicated search platform from day one | Transactional consistency; search may need later expansion | Search quality/latency evidence |
| 003 | Deterministic draft fixture first | Hosted LLM immediately | Reproducible contract testing; limited realism | Approved evaluation corpus/provider |
| 004 | OIDC-compatible identity | Custom authentication | Avoid custom authentication design; provider dependency | Approved identity integration |
| 005 | Synthetic sources first | Multi-cloud live integrations | Lower privacy/cost risk; no real-world coverage yet | Written owner approval |
| 006 | Advisory and human-owned outcomes | Automated external actions | Clear responsibility; no automated remediation | Not in project scope |
| 007 | Separate lab/staging/pilot | Single mixed environment | Clear provenance and acceptance; setup overhead | Sponsor approval |
| 008 | Minimized metadata | Raw logs/video/device records | Privacy and reviewability; reduced context | Qualified privacy review |
| 009 | Evidence-linked draft | Uncited natural text | Reviewability; requires evidence selection | Evaluation findings |
| 010 | Version-bound independent review | Editable approval in place | Preserves decision history; adds review steps | Workflow measurement |
| 011 | Local dashboard before cloud deployment | Cloud-first build | Lower startup complexity; later staging work | G1 acceptance |
| 012 | Measure before operational claims | Estimated success claims | Honest portfolio evidence; work required | Always |

## Decision record template
- ID/title and date
- Context and requirement references
- Options and decision
- Consequences, assumptions and risks
- Responsible reviewer and decision status
- Test/evidence links and revisit date

## Review process
Architecture lead proposes decisions; domain, privacy and service owners review applicable choices. Record acceptance or rejection with rationale. Keep superseded decisions rather than rewriting history. Decisions about actual infrastructure or real data require separate approval.
