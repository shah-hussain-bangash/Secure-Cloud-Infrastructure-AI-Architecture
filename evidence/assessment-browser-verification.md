# Assessment browser verification — Windows and Linux

Final revision `ba1a074fa054d1be82fcbb7b2e7ff2e412b7d1f4`. 176/176 Linux tests (3.133s) and 176/176 Windows tests (8.650s) passed. The previous 175-test revision passed Windows regression before the focus fix. Node syntax check passed.

Initial run 1/3 views passed; the frame-focus retry passed 0/3. Diagnostics demonstrated correct navigation fragment and section position with active element BODY. The navigation handler was changed to preserve fragment history and set destination focus in the same click event. The final isolated Edge rehearsal passed 3/3 views, 36/36 checks (12 each).

| View | Actual CSS viewport | Client / scroll width | Checks |
|---|---|---|---|
| desktop | 1440 × 844 | 1425 / 1425 | 12/12 |
| narrow | 390 × 844 | 375 / 375 | 12/12 |
| proposed-queue | 1440 × 844 | 1425 / 1425 | 12/12 |

All samples checked populated summaries, six gates, 27 unassessed rows, destination focus, proposed and combined gate filters, search, empty state, exact export Blob and filename, stale clearing after one simulated local failure, recovery and document horizontal geometry. The screenshot crops were visually inspected. No horizontal document overflow was observed; intentional table scrolling is retained.

[Raw three-run record](assessment-browser-results.json) · [Executive report](../docs/63-Assessment-Browser-Acceptance-and-Executive-Reporting.md) · [Gallery](screenshots/README.md#assessment-dashboard-browser-evidence).

Scope: real desktop browser engine, measured same-origin iframe viewports and programmatic DOM events. Not a real mobile device or a completed file download; full manual browser, physical-device, accessibility, hosted CI and production acceptance remain outstanding.
