# Keep keyboard review focus at the result

A generated case submitted with Enter was persisted, but its result did not
receive focus after the review editor was replaced. The reviewer had to find the
case again. The previous restoration logic only captured focused rationale inputs;
the activated decision button was about to become disabled and then disappear.

The action now moves focus to its own rationale before disabling both decisions.
The rationale is made read-only in the same synchronous handler. This gives the
existing refresh restoration a stable task anchor: a successful terminal result
receives focus on its record summary and is scrolled into view. Another task
selected while the request is pending keeps focus. A programmatically dispatched
click on an unfocused button does not move focus to the rationale.

This uses native controls and the existing per-record state. No new dependency,
endpoint, storage, authorization rule or deployment behavior is introduced.

## Acceptance

The browser runner adds native Enter case approval, Space draft return, a pending
read-only focus anchor, result visibility under the sticky header and a held
actual API request during which the user moves to another task. It runs at all
six existing widths. These are generated records in an owned temporary SQLite
workspace, with requests restricted to the loopback server. Successful decisions
use the actual API. Existing once-only persistence and stale-read checks remain
in the same suite.

Implementation `3aaf019df500a73ad164e571eea8593e7d7cd132` passed all
582 hosted Chrome checks (552 previous plus 30 keyboard assertions) in
[run 52683785218](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/52683785218),
executed merge `180c6fa73a6374578285f188887f055835617141`. Local validation
passed 392 unit tests and 21 focused tests. No uncaught page errors or root
horizontal overflow occurred; the owned server stopped after verification.

The [bound receipt](../../evidence/review-keyboard-focus-20261230.json) identifies
the failed test-only reproduction and passing implementation runs. Prior
[screenshots](../../evidence/README.md) remain separate visual evidence; this
change is verified through browser focus assertions, not a new visual redesign.

Screen-reader announcements, browser zoom, physical devices and independent
manual acceptance remain pending. This is a bounded keyboard regression check,
not a complete accessibility audit. The buffers still clear on reload.

Depends on PR #42. Nothing is merged or deployed by this change. Cloud ownership,
provider capture and the separate OS release gate remain external blockers.
