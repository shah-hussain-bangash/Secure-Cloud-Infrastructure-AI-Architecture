# Give short viewports room to read

At 320×200 CSS pixels, keyboard navigation focused the technology-standards
heading at y=190.84–242.13. The sticky header occupied the first 156 pixels of a
200-pixel viewport. Most of the focused heading was below the viewport. This was
reproduced in installed hosted Chrome before changing the stylesheet.

At layout viewport heights of 480 CSS pixels or less, the context header now
participates in normal document scrolling. Its controls and destination context
remain available in the document. Section anchors use a 16-pixel top margin
instead of reserving the height of a header that is no longer sticky. Taller
viewports retain the persistent context and measured anchor offset.

The trade-off is deliberate: a short viewport gets reading space instead of a
persistent toolbar. Text and controls are not shrunk, clipped or removed. There
are no new dependencies, network requests, application contracts or permissions.

## Bounded verification

The existing isolated browser runner checks these CSS viewports:

| Width × height | Purpose |
|---|---|
| 320 × 200 | Layout equivalent of a 1280×800 content area at 400% page zoom |
| 640 × 400 | Layout equivalent of that area at 200% page zoom |
| 844 × 390 | Short landscape layout |
| 1280 × 400 | Short desktop layout |

These are viewport equivalents, **not actual browser zoom tests**. They do not
establish text-only zoom, pinch zoom, virtual-keyboard behavior, operating-system
scaling, screen-reader or physical-device acceptance.

At each size, native Enter navigation must leave three module headings fully
visible and unobscured. Tab must reach the evidence search field visibly; filter
and reset must work; the focused case note must be visible; the document must not
require horizontal scrolling. Hit testing checks the focused element's center.
The existing six normal-height viewports retain their own behavior checks.

Implementation `b49b78407c5a11ebe910ff53fc49f06c57bac92e` passed all
610 hosted Chrome checks (582 existing plus 28 short-viewport checks) in
[run 52687152365](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/52687152365).
At 320×200, the same technology heading now fits at y=34.84–86.13.
Local verification passed 392 unit tests and 21 focused tests. There were no page
errors, measured document overflow or owned-server cleanup failures.

The [source-bound receipt](../../evidence/short-viewport-reflow-20261230.json)
records the failed and accepted revisions. The retained failure screenshot shows
the clipped technology heading; the accepted screenshot shows the usable case
note at the same viewport dimensions. These are different task states, not a
pixel-for-pixel visual comparison. All records are generated on a temporary owned
SQLite workspace; external requests are blocked.

Independent manual zoom/reflow and assistive-technology review remain pending.
This is not a complete accessibility audit. PR #43 remains a prerequisite;
cloud/provider ownership and the separate OS release blockers are unchanged.
