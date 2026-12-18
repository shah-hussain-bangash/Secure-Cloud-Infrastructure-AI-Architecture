# Technology selection and architectural decisions

These decisions complement the original proposed ADRs. Product categories are illustrative; no vendor partnership, licensing quote or verified compatibility is implied.

## Selection criteria

| Criterion | Suggested weight | Evaluation question |
|---|---:|---|
| Governance and data ownership | 30% | Can owners approve scope, retention and disclosure? |
| Integration and maintainability | 20% | Can approved data contracts and ownership be sustained? |
| Reliability and recoverability | 20% | Can a representative authorized evaluation meet agreed objectives? |
| Lifecycle cost | 15% | What are subscription, support, staffing and change costs? |
| User experience | 15% | Can representative users complete tasks accurately? |

Weights are an illustrative starting point for sponsor review, not a completed procurement or vendor ranking. A failed mandatory governance requirement cannot be offset by higher scores elsewhere.

## Architecture decisions

| Decision | Recommended reference direction | Alternative | Trade-off | Status |
|---|---|---|---|---|
| ADR-P17-01 Application shape | Retain modular FastAPI reference | Distributed services | Fewer coordination boundaries; revisit when workload evidence supports it | Implemented local shape |
| ADR-P17-02 Data | SQLite for demonstration; managed relational target for review | Separate document store | Relational history and constraints; target runtime not validated | Reference implemented; target design |
| ADR-P17-03 Cloud approach | Provider-neutral evidence contract | Provider-specific workspaces | Consistent review model; provider-specific details may be lost | Generated contracts only |
| ADR-P17-04 Identity | Enterprise-managed identity boundary | Custom identity system | Central ownership; organization-specific lifecycle and acceptance required | Proposed only |
| ADR-P17-05 Facilities | Aggregate service assurance | Person-level access/video collection | Minimizes unnecessary personal data; excludes investigative use cases | Generated freshness example only |
| ADR-P17-06 Endpoint | Owner-approved summary metadata | Direct device operations | Preserve endpoint team authority; no remote execution | Generated device examples only |
| ADR-P17-07 AI | Advisory-only, structured output and uncertainty | AI-led operational decisions | Maintains review responsibility; requires quality and human factors evaluation | Deterministic contract only |
| ADR-P17-08 Reporting | Aggregate oversight, minimized free text | Raw evidence export | Less disclosure; granular review requires independently governed access | Local aggregate export |

## Candidate technology categories

| Need | Candidates for later evaluation | Decision evidence still required |
|---|---|---|
| Cloud hosting | Azure, AWS, GCP managed application platforms | Approved geography, service support model, cost and contracts |
| Endpoint management | Organization-approved UEM/MDM platform | Inventory coverage, data owner consent and supported interfaces |
| Facilities assurance | Existing facilities-management and physical-security reporting platforms | Metadata scope, retention, privacy and vendor ownership |
| Identity | Existing organization-managed IdP | Lifecycle ownership, compatibility and independent acceptance |
| Data | Managed PostgreSQL or approved relational alternative | Actual runtime test, representative workload and recovery proof |
| AI | Approved hosted or private inference service | Authorized evaluation, grounding, uncertainty, quality, cost and release review |
| Oversight | Existing reporting/BI service or local aggregate view | Classification-aware sharing and decision-owner feedback |

No integration is claimed beyond the local synthetic prototype. No prices or comparative vendor performance are supplied without an evidence-based procurement study.
