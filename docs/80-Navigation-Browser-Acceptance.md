# Navigation browser acceptance - 19 December 2026

All 30 current navigation destinations passed automated browser traversal at 1440, 768, 390 and 320 CSS pixels. Each frame passed 47 checks: **188/188 total**, with the existing **239/239 Windows Python tests** and navigation mock checks also passing.

The destination traversal verifies the URL fragment, expected focus target, exactly one active navigation marker and compact-menu closure. Additional checks cover aliases and case handling, multi-token and punctuation queries, empty results, group visibility, clear/focus behavior, unambiguous versus ambiguous Enter, first/second Escape behavior, back/forward active markers and measured geometry. Overview intentionally receives section focus; other destinations receive their first h2 or the section itself.

| Frame | Measured CSS viewport | Checks passed | Document client/scroll width |
|---|---|---:|---|
| Desktop | 1440 x 844 | 47/47 | 1425 / 1425 |
| Tablet | 768 x 844 | 47/47 | 753 / 753 |
| Narrow | 390 x 844 | 47/47 | 375 / 375 |
| Small | 320 x 844 | 47/47 | 305 / 305 |

No horizontal document overflow or out-of-bounds sampled search/navigation element was observed. Width differences reflect the browser scrollbar. All 120 destination/frame combinations passed; those checks are included in the 188 total, not added to it.

[Raw browser records](../evidence/navigation-browser-acceptance/browser-results.json) include every destination result. Captures were inspected locally and are not published. Source baseline: `aebe839f550683970fcb602084f807a1c23d22a9`; this change expands the runner, records results and updates status copy without changing application navigation logic.

## Reproduce

```powershell
python -m scripts.verify_navigation_search_browser --browser-path '<installed-browser-path>' --output-dir '<new-output-directory>'
```

The output directory must not exist. This execution used installed Chrome with an explicitly selected `--restricted-runtime` flag, enabling in-process GPU and no-sandbox flags for the previously documented restricted test environment. These browser flags are off by default and are not application deployment settings. Tests use an isolated synthetic database, temporary loopback server and disposable browser profile. No normal browser tabs or connected providers are involved.

This closes the pending **automated navigation replay for the current 30 destinations**. Programmatic DOM keyboard events and clicks do not establish physical keyboard behavior, screen-reader support, actual phone/tablet acceptance or full accessibility. The regression used Python 3.14.8 and locally installed dependencies; pinned Python 3.12 replay remains pending. Independent review, participant observations, PostgreSQL runtime, external integrations, hosted CI and enterprise release decisions remain open.

