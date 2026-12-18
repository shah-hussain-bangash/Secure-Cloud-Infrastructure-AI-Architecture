# Assessment dashboard browser acceptance and executive reporting

**Date:** 18 December 2026 · **Application revision:** `ba1a074fa054d1be82fcbb7b2e7ff2e412b7d1f4`

## Executive summary

The read-only portfolio assessment workspace displays 27 documented architecture requirements, six decision gates, 11 proposed requirements and 27 unassessed independent outcomes. The author-side demo is suitable for a sampled local walkthrough. **Independent review remains pending; enterprise evaluation has not started; production release is not approved.**

| Evidence | Result | Scope |
|---|---:|---|
| Automated regression — Linux | 176/176 | Disposable generated workspace |
| Automated regression — Windows | 176/176 | Same application revision |
| Browser view samples | 3/3 | Desktop Edge with measured 1440 and 390 CSS-pixel frames |
| Browser checks | 36/36 | 12 repeated per view, programmatic DOM events |
| Export | Exact local report content | Blob and filename verified; not a downloaded disk file |

## Demonstration and decision gates

| Gate | Disposition | Linked requirements |
|---|---|---:|
| G0 Business scope | Hypothetical only | 0 |
| G1 Architecture review | Independent review pending | 3 |
| G2 Local reference | Prior local verification recorded | 15 |
| G3 Experience acceptance | Partial evidence; pending | 1 |
| G4 Enterprise evaluation | Not started | 7 |
| G5 Release decision | Not approved | 1 |

Linked counts describe proposed review assignments, not gate passes. The assessment queue can filter proposed requirements (11) and G4 (7); search finds a specific reference and presents an empty state if no match exists. The report export reproduces the same fixed register with no actual decision or personal information.

## Observed issue and resolution

The initial run passed the narrow frame, but two desktop navigation-focus waits timed out. An explicit-frame-focus harness retry showed the section fragment and scroll position correct, yet keyboard focus stayed on the document body in three samples. The application now handles ordinary internal navigation in one event: preserve the URL fragment using history, update navigation state, move focus to the destination heading and scroll into view. Modifier-click behavior remains unchanged. One static regression contract was added; all 176 tests passed in Linux and Windows. The final browser rehearsal passed all 36 checks.

## Evidence

- [Desktop assessment](../evidence/screenshots/assessment/desktop.jpg)
- [390 CSS-pixel assessment](../evidence/screenshots/assessment/narrow.jpg)
- [Proposed requirement queue](../evidence/screenshots/assessment/proposed-queue.jpg)
- [Full run results, including failed attempts](../evidence/assessment-browser-results.json)
- [Browser runner](../scripts/verify_assessment_browser.py)

The published JPEGs are inspected crops of the original 1600 × 950 PNGs, preserving the 1440 × 844 or 390 × 844 iframe pixels without resizing. Vertical scrolling is expected. The visible outline is actual focus on the destination heading.

## Reproduce locally

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m scripts.verify_assessment_browser
```

The runner uses installed Edge/Chrome, a disposable loopback application, generated data and isolated browser profiles. It invokes actual browser DOM event handlers programmatically, captures the export Blob before disk download, and simulates a single local report response failure. It reports geometry, navigation focus, filtering, exact export, stale clearing and recovery. It is **not** comprehensive manual interaction, real mobile hardware, cross-browser or accessibility acceptance, hosted CI, independent architecture review or operational assurance.
