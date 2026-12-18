# Engineering case study — SecureCloud AI

## Executive summary
This portfolio project addresses fragmented enterprise infrastructure evidence. It demonstrates a synthetic cross-domain inventory and accountable local case workflow. The implemented result is a FastAPI/SQLite reference application rather than a live security operations platform.

## Business problem and scope
A fictional multi-campus institution provides the design context. Infrastructure, endpoint, facility and governance teams need a consistent evidence view without granting an AI agent operational authority. Scope is intentionally limited to generated metadata and human-owned decisions.

## Solution architecture
```mermaid
flowchart TD
 F[Fixed synthetic source fixtures] --> I[Typed inventory and validation]
 I --> A[Application API]
 U[Local browser UI] --> A
 A --> S[(Local SQLite case and draft history)]
 A --> D[Deterministic advisory summary]
 D --> R[Illustrative revision review]
 R --> S
 C[Multi-cloud planning fixtures] --> A
 S --> E[Aggregate reporting]
```
No operational routing or live external connector exists. Independent reviewer identity, real tenant enforcement and provider authorization are proposed future work.

## Engineering decisions
| Decision | Reason | Trade-off |
|---|---|---|
| Modular FastAPI application | Deliver a coherent local slice | No distributed scaling evidence |
| SQLite | Easy reproducibility and local persistence | PostgreSQL migration still needed |
| Standard browser technologies | Avoid build dependency for prototype | Next.js migration pending |
| Deterministic summary | Verifiable evidence contract | Not actual model intelligence |
| Generated fixtures | Avoid live data and external access | No enterprise integration evidence |
| Human interpretation | AI does not modify infrastructure | Illustrative review is not authorization |
| Explicit output limitations | Avoid misleading operational claims | More review work before pilot |

## Demonstrated workflow
Select a generated event, create a fictional case, produce a versioned evidence draft, record an illustrative review, inspect history and export aggregate data. Multi-cloud planning demonstrates ownership, example health and arbitrary budget inputs. No AI-controlled actions are dispatched.

## Results and evidence
| Result | Evidence |
|---|---|
| 27/27 application checks | [Linux lab](../evidence/phase7-local-verification.md), [Windows owner report](../evidence/phase7-windows-verification.md) |
| 10/10 deterministic contract scenarios | [Raw measurements](../evidence/phase7-measurements.json) |
| 210 sequential samples per environment | [Linux](../evidence/phase7-measurements.json), [Windows](../evidence/phase7-windows-measurements.json) |
| Matched disposable database snapshots | [Verification](../evidence/README.md) |

No business time savings, production uptime or model accuracy are claimed. This project provides a credible local engineering foundation, not a customer pilot.

## Interview discussion
Explain why the data model preserves source references; why review is separate from operational execution; trade-offs of SQLite and modular architecture; limitations of the timing benchmark; and how a future authorized pilot would establish real operational evidence. Evidence-based architecture decisions are the central portfolio value.

## Future milestones
Validate browser workflows; implement genuine identity and separate reviewer responsibilities; evaluate an authorized model with representative data; review cloud ownership and costs before a read-only integration; measure recovery under representative conditions; obtain independent production review.
