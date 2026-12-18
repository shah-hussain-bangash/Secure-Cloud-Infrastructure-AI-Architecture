# Delivery management dashboard — sampled Windows browser verification

18 December 2026; tested application and runner revision `d66322a`. Executed on the connected Windows desktop using installed Edge, a disposable local database, loopback test server and isolated browser profiles. The ordinary user workspace was not used for browser activity.

| Measured CSS viewport | Checks passed | Client / scroll width | Outside sampled elements |
|---|---:|---|---:|
| Desktop 1440 × 844 | 12/12 | 1425 / 1425 | 0 |
| Tablet 768 × 844 | 12/12 | 753 / 753 | 0 |
| Narrow 390 × 844 | 12/12 | 375 / 375 | 0 |
| Filtered desktop 1440 × 844 | 12/12 | 1425 / 1425 | 0 |

**48/48 sampled checks passed (4/4 views), exit code 0.** Checked summary and six gates, cost totals, navigation focus, gate and requirement search, empty state, search reset, exact export Blob, cleared data on simulated local report failure, recovery and measured geometry. The geometry checks sampled 14 elements in each frame. Screenshots are 1600 × 950 outer captures with measured inner CSS frames; not physical-device screenshots.

[Raw results](delivery-browser-results.json) · [Runner](../scripts/verify_delivery_browser.py) · [Prior local verification and owner-reported Windows run](delivery-dashboard-verification.md).

## Actual screenshots

- [Desktop summary and roadmap](screenshots/delivery/desktop.png)
- [Tablet summary](screenshots/delivery/tablet.png)
- [Narrow summary](screenshots/delivery/narrow.png)
- [Filtered work package and cost table](screenshots/delivery/filtered-gate.png)

The inspected captures show the correct populated planning figures, visible focus outline, wrapped narrow-screen content and fictional scope. The screenshot views are partial, scrollable sections; they do not show every work package at once. No independent review, full accessibility audit, real-device test, operating-system download test, actual cloud budget or production release approval is established.

## Reproduce on Windows

```powershell
.\.venv\Scripts\python.exe -m scripts.verify_delivery_browser
```
Installed Edge or Chrome is required. The runner creates its own disposable test workspace and capture folder.
