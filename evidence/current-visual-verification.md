# Current Windows Edge visual verification — 18 December 2026

Captured from application commit `79f2eee`, with capture-only commit `8eb293f`. The capture runner started a disposable loopback workspace and isolated Edge profiles. It generated four PNG files with the requested dimensions. The original PNGs were visually inspected; the linked JPEGs are re-encoded copies at unchanged dimensions. No normal browser profile, real infrastructure data or existing application database was used.

| View | Screenshot | Observation |
|---|---|---|
| Sign-in, 1440 × 1000 | [Desktop](screenshots/current/signin-desktop.jpg) | Data-center image, typography and fictional credential panel visible. Visual demo only. |
| Overview, 1440 × 1000 | [Desktop](screenshots/current/overview-desktop.jpg) | Populated eight-card summary, navigation, hero and scope warning visible. |
| Sign-in, 390 × 844 | [Diagnostic](screenshots/current/signin-narrow.jpg) | Right-edge text and form clipping. Not accepted. |
| Overview, 390 × 844 | [Diagnostic](screenshots/current/overview-narrow.jpg) | Right-edge text and panel clipping. Not accepted. |

The headless window-size option does not prove the effective CSS layout viewport matched the PNG width. Reproduce on a true device-size viewport and check horizontal overflow, sign-in fields, navigation and data cards before accepting narrow layout. These captures do not test interactions, authentication, accessibility or production security.

The preceding owner-reported Windows test result was 163/163 tests passed and local startup. Earlier Linux evidence includes 163/163 tests and 20/20 in-process report GETs. These are distinct from current visual observations.

Reproduction: `python -m scripts.capture_current_portfolio` (installed Edge/Chrome required), inspect each output, and retain only synthetic information.
