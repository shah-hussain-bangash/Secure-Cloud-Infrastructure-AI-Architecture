# Service performance dashboard — sampled Windows browser verification

18 December 2026; application and runner revision `89a2087`. Executed on the connected Windows desktop using installed Edge, a disposable local database, loopback server and isolated browser profiles. No real service performance information, ordinary browser tabs or live infrastructure were used.

| Measured CSS viewport | Checks passed | Document client / scroll width | Outside sampled elements |
|---|---:|---:|---:|
| Desktop 1440 × 844 | 12/12 | 1425 / 1425 | 0 |
| Tablet 768 × 844 | 12/12 | 753 / 753 | 0 |
| Narrow 390 × 844 | 12/12 | 375 / 375 | 0 |
| Filtered desktop 1440 × 844 | 12/12 | 1425 / 1425 | 0 |

**48/48 sampled checks passed (4/4 views), exit code 0, process runtime 10.77 seconds.** Verified populated summary, unmeasured service labels, exact example availability values, navigation focus, gap/unknown/within-target filters, reset, export Blob equality, refresh stale clearing and recovery, and measured layout. Ten elements were sampled per view. The shortened business-value search placeholder was observed in the DOM; its visual fit was not separately tested.

[Raw results](service-performance-browser-results.json) · [Runner](../scripts/verify_service_performance_browser.py) · [Local and owner-reported Windows tests](service-performance-verification.md).

## Actual screenshots

- [Desktop dashboard](screenshots/service-performance/desktop.png)
- [Tablet summary](screenshots/service-performance/tablet.png)
- [Narrow summary](screenshots/service-performance/narrow.png)
- [Filtered service gaps](screenshots/service-performance/filtered-gap.png)

The inspected captures show readable wrapping, visible focus, populated summary and the two fictional gap cards. The narrow screenshot shows the upper scrollable section, not all service cards simultaneously. Outer screenshots are 1600 × 950, with measured inner CSS frames, not physical-device captures. No actual monitoring, measured availability, SLA compliance, tested recovery, independent review, full accessibility audit or production acceptance is established.

## Reproduce

```powershell
.\.venv\Scripts\python.exe -m scripts.verify_service_performance_browser
```

Requires installed Edge or Chrome. Uses a new disposable workspace and capture directory.
