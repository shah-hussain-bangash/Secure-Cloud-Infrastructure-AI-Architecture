# Business value dashboard — local verification

Date: 18 December 2026. Executed with disposable synthetic data, Python 3.12 on Linux; no external infrastructure or actual performance data.

| Check | Observed result |
|---|---|
| Python unittest discovery | 185/185 passed (3.066 s) |
| Portfolio snapshot | 23/23 in-process GET reports passed |
| JavaScript syntax check | Passed |
| Business value mock DOM | Passed: cards, scenario figures, search, empty state and stale clearing |
| Existing delivery, assessment and portfolio overview mock DOM scripts | Passed |

The five new unittest methods cover scope, source references, arithmetic, 12 rejected changes and the GET-only dashboard contract. The existing Starlette TestClient deprecation warning appeared; no dependency change was made.

The positive and negative ROI examples are arithmetic on invented inputs only; all KPI observed values remain null and all targets and budgets unapproved. The owner supplied Windows terminal output on 18 December 2026 showing a fast-forward pull to application commit `338bd95`, **185/185 tests passed in 6.679 seconds**, and successful Uvicorn startup on loopback port 8918. This is owner-reported terminal evidence, not independent Windows execution. Prior sampled browser verification applies to the earlier application revision; subsequent sampled Windows Edge verification passed 48/48 checks across four measured views; see [browser verification](business-value-browser-verification.md). No independent or production acceptance.

## Reproduce

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m scripts.portfolio_overview_snapshot | node scripts/verify_business_value.js
```
