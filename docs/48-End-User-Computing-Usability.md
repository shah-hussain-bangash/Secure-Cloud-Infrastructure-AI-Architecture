# End-user computing usability enhancement

The local synthetic reference now offers a compact mobile navigation disclosure and keyboard destination focus. This is an incremental user-experience improvement, not a comprehensive accessibility audit or real endpoint deployment.

## Implemented behavior

- On narrow layouts (700 px or less), a clearly labeled native button opens or closes the workspace navigation, with synchronized expanded state.
- On desktop, navigation remains visible. Resizing between layouts updates visibility and avoids leaving focus inside hidden navigation.
- Keyboard Escape closes the open mobile menu and returns focus to its button.
- Selecting a navigation link focuses the destination heading or overview region, while preserving native fragment navigation.
- Navigation links have larger mobile targets; table regions and programmatically focused destinations have explicit focus indicators.
- Without script execution, the navigation remains visible and the disclosure button stays hidden.

No API, case workflow, authentication, data model or connected infrastructure behavior was changed.

## Verification

The Linux suite passed 89/89 Python tests (three added static/markup contracts), and JavaScript syntax validation passed. The optional [real browser runner](../scripts/verify_accessible_navigation.py) samples desktop/compact breakpoints, keyboard interaction, focus and document width using a temporary synthetic database. The Windows Edge rehearsal passed all eight sampled checks; see the [raw browser result](../evidence/euc-usability-browser-results.json) and [mobile capture](../evidence/euc-mobile-navigation.png).

[Verification evidence](../evidence/euc-usability-verification.md)

This is not certification against an accessibility standard, a screen-reader evaluation or a comprehensive browser/device matrix.
