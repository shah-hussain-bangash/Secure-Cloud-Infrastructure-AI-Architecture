# Phase 7 — Testing, evaluation and local recovery rehearsal

Status: measured synthetic application verification, not production security assurance.

## Verification scope
- Existing twenty application tests plus seven new regression checks.
- Historical draft decisions, multiple-case aggregation, synthetic classification, abstention for mismatched environment, legacy SQLite schema preservation, local snapshot restore and HTML navigation references.
- Deterministic assistant contract scenarios (not statistical model accuracy).
- Sequential local performance sample and disposable database recovery.

## Reproduce locally

From the repository root, use the existing environment:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m scripts.verify_local
```

The measurement script creates its own temporary synthetic SQLite database and does not connect to the user's database or external networks. It prints results to the terminal. The stored JSON is one dated measurement run, not a guaranteed future result.

## Release readiness gates
| Gate | Evidence | Status |
|---|---|---|
| Local application regression | 27 automated tests | Passed in lab |
| Deterministic contract | 10 scenarios | Passed in lab |
| Local timing sample | 210 sequential TestClient calls | Measured |
| Disposable backup/restore | Matching case/draft/report records and SQLite integrity | Passed in lab |
| JavaScript syntax / HTML anchor integrity | Syntax check and parsed navigation | Passed |
| Visual/browser end-to-end | Real rendered user workflow | Pending |
| Hosted CI / Docker | Independent runs | Pending |
| Real identity / tenant isolation | Approved design and verified enforcement | Not implemented |
| Cloud and model integration | Authorized deployment and evaluation | Not implemented |
| Production release | Independent review and operational acceptance | Not approved |

See [verification report](../evidence/phase7-local-verification.md) and [raw measurements](../evidence/phase7-measurements.json). No third-party systems or real security controls were tested.
