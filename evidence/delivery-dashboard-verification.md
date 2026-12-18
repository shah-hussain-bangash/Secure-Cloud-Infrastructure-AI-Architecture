# Delivery management dashboard — local verification

Date: 18 December 2026. Disposable local synthetic environment, Linux, Python 3.12. No live infrastructure, customer data or external administration used.

| Check | Observed result |
|---|---|
| `python -m unittest discover -s tests -q` | 180 tests passed (2.585 s) |
| `python -m scripts.portfolio_overview_snapshot` | 22 in-process GET reports returned successfully |
| `node --check securecloud/static/app.js` | Passed |
| `node scripts/verify_delivery_plan.js < snapshot.json` | Passed: summary, six gates, cost figures, search, empty state, stale clearing |
| Existing assessment and overview mock DOM scripts | Both passed |

The new Python contracts verify the reconciliation, hypothetical scope, review ordering, GET-only route, HTML bindings and rejection of 11 altered planning examples. The Starlette TestClient deprecation warning was observed; no dependency change was made.

The prior 176-test Windows and sampled Edge evidence applies to the prior application baseline. Browser rendering, physical-device checks and Windows replay of this new revision have not been performed. Mock DOM checks are not browser acceptance. No independent or production approval or real budget authorization.

## Reproduce locally

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m scripts.portfolio_overview_snapshot | node scripts/verify_delivery_plan.js
```

The mock checks use only disposable generated records.
