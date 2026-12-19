# Technology standards dashboard — local verification

18 December 2026; Linux, Python 3.12, disposable synthetic records. Tested against the local service performance application baseline.

| Check | Result |
|---|---|
| Python unittest discovery | 195/195 passed (4.500 seconds) |
| In-process portfolio report GETs | 25/25 passed |
| JavaScript syntax | Passed |
| Technology standards mock DOM | Passed |
| Existing service performance, business value, delivery, assessment and portfolio mock DOM | Passed |

Five additional test methods cover summary, non-approval flags, reference reconciliation, twelve rejected changes and the GET-only portal contract. Existing Starlette TestClient deprecation warning observed; no dependencies changed.

The module contains hypothetical standards, fictional technical debt and exception requests only. Actual vendor end-of-support data, external standards compliance, executed modernization, physical-device testing and independent acceptance are not established. Initial publication was unavailable on 18 December; publication was resumed on 19 December. Fresh Linux replay passed 195/195 in 2.261 seconds, and 25/25 in-process GETs passed. Windows and sampled Edge results are documented in [browser verification](technology-standards-browser-verification.md).

Reproduce:
```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m scripts.portfolio_overview_snapshot | node scripts/verify_technology_standards.js
```
