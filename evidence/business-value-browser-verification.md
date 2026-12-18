# Business value dashboard — sampled Windows browser verification

18 December 2026; application and runner revision `19db921`. Executed using installed Edge on the connected Windows desktop, a disposable local SQLite workspace, loopback test server and isolated browser profiles. No ordinary browser tabs, actual KPI data or real investment inputs were used.

| Measured CSS viewport | Checks passed | Document client / scroll width | Outside sampled elements |
|---|---:|---:|---:|
| Desktop 1440 × 844 | 12/12 | 1425 / 1425 | 0 |
| Tablet 768 × 844 | 12/12 | 753 / 753 | 0 |
| Narrow 390 × 844 | 12/12 | 375 / 375 | 0 |
| Filtered desktop 1440 × 844 | 12/12 | 1425 / 1425 | 0 |

**48/48 sampled checks passed (4/4 views), exit code 0, process runtime 9.97 seconds.** Checked summary, unmeasured objectives, exact displayed fictional scenario arithmetic, navigation focus, workstream and requirement search, no-match state, reset, export Blob equality, clearing stale data on simulated local report failure, recovery and measured layout. Geometry sampled 12 elements per view. Outer screenshots are 1600 × 950 with inner CSS frames; not actual mobile-device screenshots.

[Raw measurements](business-value-browser-results.json) · [Reproducible runner](../scripts/verify_business_value_browser.py) · [Local and owner-reported Windows tests](business-value-verification.md).

## Actual screenshots

- [Desktop KPI cards](screenshots/business-value/desktop.png)
- [Tablet summary](screenshots/business-value/tablet.png)
- [Narrow summary](screenshots/business-value/narrow.png)
- [Filtered objective and one-year example table](screenshots/business-value/filtered-objective.png)

Visual inspection shows populated figures, visible focus outline, wrapping cards and narrow summary. The long search placeholder truncates in the 390px input; its separate label is visible. Captures show scrollable partial sections, not every card at once. No full accessibility, physical-device, OS download, actual KPI/TCO/ROI outcomes, independent review or production acceptance is established.

## Reproduce on Windows

```powershell
.\.venv\Scripts\python.exe -m scripts.verify_business_value_browser
```

Requires installed Edge or Chrome; a new disposable test workspace and capture directory are created.
