# Synthetic governance workload pilot

**18 December 2026 | Local laboratory rehearsal, not an enterprise pilot**

No company authorization or real-world data was supplied. This bounded rehearsal exercises the existing application with fictional case notes and illustrative decisions in a disposable SQLite database. No account, device, building system or production data was accessed.

## Workload design

Thirty fictional cases are distributed equally across the three existing generated event references (cloud, endpoint and facilities examples). Each case receives an evidence-linked draft. Every fifth case receives a second revision. Illustrative draft acceptance/return/pending and case approval/return/review states are mixed separately. The report is reconciled against the planned case and draft state mappings, and persistence is checked after reopening the temporary database.

## Actual measured result

| Item | Observed |
|---|---:|
| Cases | 30 |
| Cases per generated event reference | 10 |
| Draft revisions | 36 |
| Superseded revisions retained | 6 |
| Illustrative draft decisions | 20 |
| Illustrative case decisions | 21 |
| Case history records | 51 |
| Reconciliation checks | 9/9 |
| Median elapsed per generated case | 4.874 ms |
| p95 elapsed per generated case | 7.123 ms |

Result distribution: 12 demo-approved, 9 demo-returned, 9 still in review. Latest drafts: 10 accepted, 10 returned, 10 pending. Draft review did not independently approve a case; actual authentication or independent identity is not implemented. Aggregate report excluded fictional note and rationale strings. All case, draft and report payloads matched after reopening the disposable database.

## Reproduction

Run from the repository root in the existing Python environment:

```powershell
.\.venv\Scripts\python.exe -m scripts.rehearse_governance_workload
```

[Runner](../scripts/rehearse_governance_workload.py) · [Raw measured results](../evidence/governance-workload-rehearsal.json)

The result was executed in the Linux lab with Python 3.12.16. The checked application, input fixture and existing release helper matched their GitHub blob hashes. The runner uses in-process sequential requests and variable illustrative decision count per case; the timings are neither throughput nor network, human productivity, cost saving, security effectiveness or production capacity measurements. This adds nine workload reconciliation checks separately from the earlier 86-test suite, not nine additional unit tests.

## Real-world evaluation prerequisites

An organization must independently approve a limited purpose, authorized non-production scope, data classification and use, responsible owners, acceptance criteria and disclosure rules. Establish a real baseline and representative sample before comparing human effort or outcomes. Do not share personal or organizational data in this portfolio without permission. No business impact, independent validation or production approval is inferred from this rehearsal.
