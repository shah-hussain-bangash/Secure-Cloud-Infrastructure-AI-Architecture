# Architecture decision and technology selection reconciliation

**Current author-side recommendation; not approved procurement or enterprise deployment.** The historical [12 ADRs](16-Architecture-Decision-Records.md) remain unchanged. This reconciliation makes the difference between implemented local behavior and proposed target choices visible to a reviewer.

| ADR | Original decision | Current disposition | Revisit evidence |
|---|---|---|---|
| 001 | Modular monolith first | Local modular reference implemented | Actual representative workload and service ownership |
| 002 | PostgreSQL canonical storage | SQLite local; PostgreSQL-oriented design and SQLite rehearsal only | Intended engine runtime and owner-approved data objectives |
| 003 | Deterministic draft fixture first | Deterministic structured stub implemented | Authorized representative model evaluation if needed |
| 004 | OIDC-compatible identity | Proposed; visual demo sign-in is not authentication | Approved identity owner and independent acceptance |
| 005 | Synthetic sources first | Generated data only | Written data owner and domain scope approval |
| 006 | Advisory and human-owned outcomes | Advisory demonstration; illustrative review, non-enforcing | Actual accountability and authorized review design |
| 007 | Separate lab/staging/pilot | Local disposable lab; no staging/pilot deployment | Sponsor-approved non-production scope |
| 008 | Minimized metadata | Local generated metadata and aggregate report | Privacy-approved data classes, retention and disclosure |
| 009 | Evidence-linked draft | Deterministic evidence contract rehearsal | Independent advisory quality evaluation |
| 010 | Version-bound independent review | Local revision-bound illustrative history; no real independent reviewer | Actual reviewer authorization and accountability |
| 011 | Local dashboard before cloud deployment | Local dashboard and sampled Edge verification | Experience and architecture acceptance |
| 012 | Measure before operational claims | Local automated and browser evidence recorded | Representative operational evidence before new claims |

## Technology evaluation worksheet

No vendor selection is finalized. Compare alternatives using evidence collected in an approved procurement process, with the proposed [existing selection criteria](architecture/technology-decisions.md). A mandatory governance or privacy criterion cannot be compensated by a numerical score.

| Capability | Baseline | Candidate category for later evaluation | Evidence needed |
|---|---|---|---|
| Application platform | Local FastAPI | Managed application platform or approved private hosting | Approved deployment constraints, support ownership and workload evidence |
| Storage | SQLite | Approved managed relational service | Lifecycle, intended runtime, recovery and cost evidence |
| Identity | Visual local sign-in | Organization-managed IdP | Account lifecycle and independent scope acceptance |
| Cloud planning | Generated provider-neutral summaries | Owner-approved evidence exchange | Source scope and cost reconciliation |
| Facilities/EUC | Generated service freshness/lifecycle records | Existing approved enterprise service reporting | Metadata purpose, privacy and owner-approved coverage |
| AI | Deterministic advisory stub | Approved model or deterministic alternative | Representative quality, uncertainty, human review and cost evaluation |
| Reporting | Local aggregate export | Approved BI/reporting service or retained local view | Classification and recipient-owner review |

## Decision recording

For each candidate, capture requirement IDs, available evidence, mandatory constraints, trade-offs, cost assumptions, proposed decision owner, decision date and revisit condition. Leave status pending until the applicable accountable owner records actual findings. No vendor ranking, price quote, integration steps or operational entitlement is asserted.
