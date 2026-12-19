# Fictional reference tables — comparison condition

**Scenario version SC-EVAL-V1.** All entries below are generated; no real inventory, cost, security assessment, standards approval or operational activity. This is the document condition and should not be shown during portal-only observation. Use the same task cards in both conditions. Records reproduce the selected portal table fields from evidence baseline `7267055527a0b86f5f4021eee4e935a9bab70e0c`, not a full duplicate of the interface.

## 1. Physical security / EUC service lifecycle

Fixed illustrative reference time: 18 December 2026 12:00 UTC. Illustrative freshness window: 24 hours. Freshness is a generated bookkeeping label, not a real device condition.

| Asset | Domain | Owner group | Lifecycle | Declared evidence | Freshness | Owner review |
| --- | --- | --- | --- | --- | --- | --- |
| EUC-DEMO-LIFE-01 | End-user computing | EUC service owner | Active | Recorded | Fresh | Not suggested |
| EUC-DEMO-LIFE-02 | End-user computing | EUC service owner | Active | Review due | Stale | Suggested |
| EUC-DEMO-LIFE-03 | End-user computing | EUC service owner | Active | Unknown | Unavailable | Suggested |
| EUC-DEMO-LIFE-04 | End-user computing | EUC service owner | Retired | Unknown | Not applicable | Not suggested |
| EUC-DEMO-LIFE-05 | End-user computing | EUC service owner | Unknown | Recorded | Unknown | Suggested |
| FAC-DEMO-LIFE-01 | Facilities / physical security | Facilities service owner | Active | Recorded | Fresh | Not suggested |
| FAC-DEMO-LIFE-02 | Facilities / physical security | Facilities service owner | Active | Review due | Stale | Suggested |
| FAC-DEMO-LIFE-03 | Facilities / physical security | Facilities service owner | Active | Recorded | Unavailable | Suggested |
| FAC-DEMO-LIFE-04 | Facilities / physical security | Facilities service owner | Retired | Unknown | Not applicable | Not suggested |
| FAC-DEMO-LIFE-05 | Facilities / physical security | Facilities service owner | Active | Unknown | Unknown | Suggested |

## 2. Multi-cloud planning

Fictional resource examples. Costs are arbitrary planning inputs, not actual bills or prices.

| Resource | Provider | Type | Owner | Illustrative health | Planning AED/month |
| --- | --- | --- | --- | --- | --- |
| AZ-DEMO-APP | Azure | Application hosting | App services | Available example | 180 |
| AZ-DEMO-DATA | Azure | Relational storage | Data services | Review due example | 120 |
| AWS-DEMO-APP | AWS | Application hosting | App services | Available example | 160 |
| AWS-DEMO-DATA | AWS | Object storage | Data services | Unknown example | 60 |
| GCP-DEMO-APP | GCP | Application hosting | App services | Available example | 150 |
| GCP-DEMO-OBS | GCP | Observability | Platform services | Review due example | 80 |

## 3. Architecture governance

Evidence statuses are local synthetic, rehearsal-only or proposed; none establishes production approval.

| ID | Requirement | Domain | Owner | Status | Evidence or next gate |
| --- | --- | --- | --- | --- | --- |
| ENT-01 | Evidence, ownership and case workflow | Enterprise | Enterprise architecture | Local verified | Integrated validation (evidence/phase14-local-verification.md) |
| ENT-02 | Domain boundaries approved by service owners | Enterprise | Enterprise architecture | Proposed | Independent architecture review and named owners |
| CYB-01 | Link generated risks and control references | Cyber governance | Security governance | Local verified | Core workspace (docs/24-Phase-4-Core-Application.md) |
| CYB-02 | Distinct case review and draft decision | Cyber governance | Security governance | Local verified | Browser verification (evidence/browser-acceptance-verification.md) |
| CYB-03 | Enforced access and independent authenticated review | Cyber governance | Security governance | Proposed | Organization-approved identity and authorization acceptance |
| PHY-01 | Illustrate service freshness metadata without personal records | Physical security | Facilities | Rehearsal only | Core workspace (docs/24-Phase-4-Core-Application.md) |
| PHY-02 | Owner-approved facilities reporting scope | Physical security | Facilities | Proposed | Facilities and privacy review; no video or personal access history by default |
| EUC-01 | Illustrate device ownership and evidence categories | EUC | End-user computing | Rehearsal only | Core workspace (docs/24-Phase-4-Core-Application.md) |
| EUC-02 | Approved aggregate lifecycle and compliance summaries | EUC | End-user computing | Proposed | EUC owner-approved evidence catalog and representative acceptance |
| CLD-01 | Multi-cloud planning and hypothetical budget arithmetic | Cloud | Cloud service owners | Local verified | Phase 6 (docs/26-Phase-6-Multi-Cloud-Planning.md) |
| CLD-02 | Provider-neutral generated record contracts | Cloud | Cloud service owners | Rehearsal only | Phase 13 (evidence/phase13-local-verification.md) |
| CLD-03 | Real owner-approved inventory coverage | Cloud | Cloud service owners | Proposed | Separately authorized evaluation; no live cloud connections established |
| AI-01 | Deterministic evidence-linked drafts | AI | AI governance | Rehearsal only | Phase 12 (evidence/phase12-local-verification.md) |
| AI-02 | Mock-provider output acceptance or abstention | AI | AI governance | Rehearsal only | Fixed scenarios (evidence/phase12-governance-results.json) |
| AI-03 | Independently measured approved-model quality | AI | AI governance | Proposed | Approved evaluation dataset, rubric and human review |
| IAM-01 | Illustrate role permissions and separation of duties | Identity | Identity owner | Rehearsal only | Phase 10 (evidence/phase10-local-verification.md) |
| IAM-02 | Actual federated identity, lifecycle and tenant boundaries | Identity | Identity owner | Proposed | Independent runtime authorization acceptance |
| DAT-01 | Persistent local history and draft revisions | Data | Data owner | Local verified | Phase 5 (docs/25-Phase-5-Assistant-Governance.md) · Phase 14 (evidence/phase14-local-verification.md) |
| DAT-02 | Minimized aggregate export | Data | Data owner | Local verified | Browser verification (evidence/browser-acceptance-verification.md) |
| DAT-03 | Portable relational migration and disposable restore | Data | Data owner | Rehearsal only | Phase 11 (evidence/phase11-local-verification.md) |
| DAT-04 | Approved production data lifecycle and relational runtime | Data | Data owner | Proposed | Data-owner sign-off and actual engine/runtime acceptance |
| UX-01 | Sample desktop task flows and mobile document-width check | UX | Product owner | Local verified | Phase 16 (evidence/browser-acceptance-verification.md) |
| UX-02 | Comprehensive accessibility and cross-browser acceptance | UX | Product owner | Proposed | Defined browser/device matrix and representative user evaluation |
| OPS-01 | Disposable local recovery and payload comparison | Operations | Service owner | Local verified | Raw integrated results (evidence/phase14-release-results.json) |
| OPS-02 | Production service objectives, support and recovery | Operations | Service owner | Proposed | Authorized representative workload, service and recovery acceptance |
| GOV-01 | Explicit limitations and traceable design decisions | Governance | Governance lead | Local verified | Phase 14 acceptance decision (docs/37-Phase-14-Integrated-Release-Validation.md) |
| GOV-02 | Privacy, independent security review and release approval | Governance | Governance lead | Proposed | Organization-specific assessment and accountable approvals |

## 4. Architecture standards and technology lifecycle

Hypothetical proposals only; no standard or exception is approved.

| ID | Proposal | Category | Lifecycle direction | Example exception status |
| --- | --- | --- | --- | --- |
| STD-DEMO-01 | Modular application reference | Application | Maintain | No example exception requested |
| STD-DEMO-02 | Relational data target review | Data | Modernize | Exception requested in example — pending review, not approved |
| STD-DEMO-03 | Provider-neutral evidence contract | Cloud | Maintain | No example exception requested |
| STD-DEMO-04 | Enterprise-managed identity design | Identity | Evaluate | No example exception requested |
| STD-DEMO-05 | Aggregate facilities assurance | Physical security | Maintain | No example exception requested |
| STD-DEMO-06 | Advisory AI and human review | AI | Evaluate | No example exception requested |
| STD-DEMO-07 | Unstructured report export alternative | Reporting | Retirement proposal | Exception requested in example — pending review, not approved |

The reference includes all 50 rows in the four chosen catalog collections. It omits unrelated panels, controls and non-task standard-card fields. This is a curated table comparison, not a measured existing enterprise workflow.
