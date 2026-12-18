# Service performance dashboard — local verification

18 December 2026, Python 3.12 Linux, disposable synthetic data only.

| Check | Observed result |
|---|---|
| Python unittest discovery | 190/190 passed (4.402 seconds) |
| Portfolio snapshot | 24/24 in-process GET reports passed |
| JavaScript syntax | Passed |
| Service performance mock DOM | Passed: summary, unknown, filter and stale clearing |
| Existing business value, delivery, assessment and overview mock DOM | Passed |

Five new unittest methods check scope, numeric examples, inclusive threshold and exact comparison before rounding, cross-report references, rejection of 12 invalid inputs and the GET-only portal contract. The existing Starlette TestClient deprecation warning was observed; dependencies were unchanged.

Also shortened the prior business-value search placeholder to reduce narrow-screen truncation; browser visual confirmation remains pending. Prior Windows and browser evidence applies to earlier application revisions. No actual service availability, utilization, SLA compliance, production readiness or independent approval is established.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m scripts.portfolio_overview_snapshot | node scripts/verify_service_performance.js
```
