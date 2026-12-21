# Delivery workbench keyboard verification — 21 December 2026

Historical keyboard/workbench snapshot. Current acceptance proofs have been refreshed for the offline AI revision; see [latest executed verification](offline-ai-verification.md) for its source ID and results.


Selected-source ID: `a6fd3036e81f1b4b4eed65dbd4ed5e9e15350a38574755c6aa4833bfdbbb0188`.

The current R01-R10 workbench adds concise atomic phase announcements, predictable focus at disabled navigation boundaries, larger controls/text, explicit loading states, and pilot completion that preserves user selection and focus. Browser requests stayed on an isolated loopback fixture; live identity, model and cloud integrations remain disconnected.

| Executed check | Result | Environment and scope |
| --- | --- | --- |
| Native browser keyboard | 248/248 assertions | Existing Python 3.14.8 / Playwright 1.65.2; installed Chrome 159; four CSS widths |
| Fixture UI | 136/136 assertions | Pinned Python 3.12.10 and isolated generated records |
| Bearer UI | 156/156 assertions | Pinned Python 3.12.10; generated analyst/admin tokens |
| Strict reference suite | 321/321 tests; six quality criteria passed | Zero failures, errors or skips |
| Isolated PostgreSQL | 29/29 checks | Engine 18.6 / psycopg 3.3.6; temporary cluster removed; no existing databases |
| Fresh reviewer package | 174 selected files / 177 members; manifest verified | 321/321 tests passed after temporary extraction |

The keyboard replay retains the earlier module navigation, roadmap, native details and environment-export paths. New workbench checks use Tab/Shift+Tab, Enter/Space, Home/End and arrows after explicit task-entry focus. They exercise phase entry, native selection, first/last boundaries, all-phase download, focus outlines, pending-pilot browsing, completion focus/selection, unavailable-response retry, late-response rejection, busy states, target heights and page geometry.

A controlled delayed request holds the generated pilot pending while keyboard navigation changes the selected phase. The request is then released to the actual isolated application; completion must preserve that new selection and focus. A generated 503 and a delayed older response test failure/retry and response ordering. The initial runner's request-wrapper restoration incorrectly returned a function to Playwright evaluation; it was corrected without relaxing checks. The complete replay then passed. Screenshots at desktop and narrow widths were visually inspected.

## Current records

- [Keyboard assertions](delivery-keyboard-ui/results.json)
- [Fixture UI](enterprise-delivery-ui/results.json)
- [Bearer UI](enterprise-delivery-ui-bearer/results.json)
- [Source-bound reference acceptance](release-workbench-local-acceptance.json)
- [Isolated PostgreSQL acceptance](postgres-lab-acceptance.json)
- [Fresh package extraction](delivery-package-extraction.json)
- [Loopback workspace preservation](delivery-loopback-acceptance.json)
- [Behavior and reproduction](../docs/91-Delivery-Workbench-Keyboard-and-Async-Focus.md)

Current verification/proof artifacts remain outside the selected-source catalog to avoid self-reference. Source identity is a local integrity record, not an independent signature. R01/R04 proofs were refreshed for this selected revision. The running reference preview retains its saved cases and database bytes after the isolated pilot.

These suites overlap and are not added as independent coverage. Browser keyboard input and CSS-frame geometry do not establish manual keyboard, screen-reader, physical-device, cross-browser or WCAG acceptance. The keyboard controller uses its pre-existing Python 3.14 environment; it does not supply reference-runtime acceptance. R08 human acceptance and the remaining provider/human/hosted/enterprise release gates stay open. No payment method, paid service or external provider was added.
