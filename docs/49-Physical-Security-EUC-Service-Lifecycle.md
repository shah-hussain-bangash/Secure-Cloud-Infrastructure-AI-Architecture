# Physical Security & EUC — service lifecycle evidence rehearsal

**18 December 2026 | Offline fictional service metadata**

This extends the proposed [physical-security](09-Physical-Security-Architecture.md) and [end-user-computing](10-End-User-Computing-Architecture.md) designs with a stand-alone lifecycle/evidence-freshness reporting exercise. It changes no application API, live inventory, physical access, endpoint administration or actual monitoring.

## Design

```mermaid
flowchart LR
  F[Fixed generated service records] --> V[Field and ID validation]
  V --> S[Classify evidence freshness at fixed reference time]
  S --> R[Aggregate domain and owner-review report]
```

Two fictional owner groups, five records each. Evidence freshness is independent of the declared evidence status and lifecycle.

| State | Interpretation within this fixture |
| --- | --- |
| Fresh | Available source, timestamp no later than reference time and no older than illustrative 24-hour window. |
| Stale | Available source, observation older than the window. |
| Unavailable | Source unavailable; historic observation does not imply current health. |
| Unknown | No observation or future timestamp. |
| Not applicable | Retired record excluded from current freshness review. |

The 24-hour window is a design assumption for this rehearsal, not a contractual SLA. Fresh evidence is not a compliance conclusion; stale, unavailable, or unknown is not a security incident. A declared review-due status can suggest owner review regardless of freshness.

## Executed verification

- Ten generated records: two each in the five freshness categories.
- Seven active, two retired, one unknown lifecycle.
- Six suggested owner reviews, three per domain. No action is performed.
- **13/13 new unit tests passed**; the complete 89-test local application snapshot plus 13 new standalone tests passed **102/102** on Linux (2.019s). The previous 89-test quality gate and Windows browser evidence remain historical; no new quality-gate or Windows run is claimed.

Reproduce from repository root:

```powershell
.\.venv\Scripts\python.exe -m scripts.rehearse_service_lifecycle
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

[Generated fixture](../fixtures/service-lifecycle-demo.json) · [Runner](../scripts/rehearse_service_lifecycle.py) · [Raw report](../evidence/service-lifecycle-rehearsal.json).

This is local synthetic architecture evidence, not a real facilities or EUC control test. Actual integration, service-owner approval, incident operations, independent review and production acceptance remain outstanding. PHY-02/EUC-02 in the traceability register remain proposed.
