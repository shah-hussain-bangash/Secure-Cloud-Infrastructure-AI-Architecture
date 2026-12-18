# Requirements-to-evidence traceability

This matrix maps portfolio requirements to actual local evidence or proposed acceptance artifacts. It is not a compliance assessment.

**L** = local synthetic behavior verified; **R** = generated contract/rehearsal only, not real integration or enforcement; **P** = proposed, no implementation or acceptance evidence. L and R are not production passes.

| ID | Domain | Requirement | Status | Evidence or next acceptance gate |
|---|---|---|:---:|---|
| ENT-01 | Enterprise | Evidence, ownership and case workflow | L | [Integrated validation](../../evidence/phase14-local-verification.md) |
| ENT-02 | Enterprise | Domain boundaries approved by service owners | P | Independent architecture review and named owners |
| CYB-01 | Cyber governance | Link generated risks and control references | L | [Core workspace](../24-Phase-4-Core-Application.md) |
| CYB-02 | Cyber governance | Distinct case review and draft decision | L | [Browser verification](../../evidence/browser-acceptance-verification.md) |
| CYB-03 | Cyber governance | Enforced access and independent authenticated review | P | Organization-approved identity and authorization acceptance |
| PHY-01 | Physical security | Illustrate service freshness metadata without personal records | R | [Core workspace](../24-Phase-4-Core-Application.md) |
| PHY-02 | Physical security | Owner-approved facilities reporting scope | P | Facilities and privacy review; no video or personal access history by default |
| EUC-01 | EUC | Illustrate device ownership and evidence categories | R | [Core workspace](../24-Phase-4-Core-Application.md) |
| EUC-02 | EUC | Approved aggregate lifecycle and compliance summaries | P | EUC owner-approved evidence catalog and representative acceptance |
| CLD-01 | Cloud | Multi-cloud planning and hypothetical budget arithmetic | L | [Phase 6](../26-Phase-6-Multi-Cloud-Planning.md) |
| CLD-02 | Cloud | Provider-neutral generated record contracts | R | [Phase 13](../../evidence/phase13-local-verification.md) |
| CLD-03 | Cloud | Real owner-approved inventory coverage | P | Separately authorized evaluation; no live cloud connections established |
| AI-01 | AI | Deterministic evidence-linked drafts | R | [Phase 12](../../evidence/phase12-local-verification.md) |
| AI-02 | AI | Mock-provider output acceptance or abstention | R | [Fixed scenarios](../../evidence/phase12-governance-results.json) |
| AI-03 | AI | Independently measured approved-model quality | P | Approved evaluation dataset, rubric and human review |
| IAM-01 | Identity | Illustrate role permissions and separation of duties | R | [Phase 10](../../evidence/phase10-local-verification.md) |
| IAM-02 | Identity | Actual federated identity, lifecycle and tenant boundaries | P | Independent runtime authorization acceptance |
| DAT-01 | Data | Persistent local history and draft revisions | L | [Phase 5](../25-Phase-5-Assistant-Governance.md) · [Phase 14](../../evidence/phase14-local-verification.md) |
| DAT-02 | Data | Minimized aggregate export | L | [Browser verification](../../evidence/browser-acceptance-verification.md) |
| DAT-03 | Data | Portable relational migration and disposable restore | R | [Phase 11](../../evidence/phase11-local-verification.md) |
| DAT-04 | Data | Approved production data lifecycle and relational runtime | P | Data-owner sign-off and actual engine/runtime acceptance |
| UX-01 | UX | Sample desktop task flows and mobile document-width check | L | [Phase 16](../../evidence/browser-acceptance-verification.md) |
| UX-02 | UX | Comprehensive accessibility and cross-browser acceptance | P | Defined browser/device matrix and representative user evaluation |
| OPS-01 | Operations | Disposable local recovery and payload comparison | L | [Raw integrated results](../../evidence/phase14-release-results.json) |
| OPS-02 | Operations | Production service objectives, support and recovery | P | Authorized representative workload, service and recovery acceptance |
| GOV-01 | Governance | Explicit limitations and traceable design decisions | L | [Phase 14 acceptance decision](../37-Phase-14-Integrated-Release-Validation.md) |
| GOV-02 | Governance | Privacy, independent security review and release approval | P | Organization-specific assessment and accountable approvals |

## Review principles

- Preserve the distinction between a generated scenario match, a locally tested workflow and a verified real-world control.
- Update this matrix as independently reviewed evidence becomes available. Never replace missing evidence with inferred compliance.
- The evidence links refer to prior verified development milestones; Phase 17 adds no new test execution or production capability.
- Prioritize P items according to sponsor-approved scope, risk, ownership and resources rather than maximizing a portfolio percentage.
