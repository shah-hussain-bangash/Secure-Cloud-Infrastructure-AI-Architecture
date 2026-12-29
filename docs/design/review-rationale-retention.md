# Preserve rationale text during report refresh

A hosted browser regression reproduced an unsent case-review rationale becoming
empty after Refresh data. Review inputs were recreated from report data without
retaining their local text. Case and draft review editors now keep an in-page
buffer keyed by case ID or by case ID plus exact draft revision.

A successful refresh restores the same pending editor's text. If that input still
had focus when rendering began, its replacement gets focus and caret selection;
focus moved to another task during the request is respected. If the server has
closed that editor, focus moves to the now-visible record summary instead.

Both decision buttons are paused while one request for that record is pending,
and its submitted rationale is read-only. A refresh cannot recreate enabled
opposing controls during that request. Unrelated pending records keep separate
text and action state. Case-review messages are shown in the review panel with
the case ID, separately from case-creation feedback. A confirmed response
remains guarded while the matching report state refreshes.

An unconfirmed decision keeps the rationale and requires a new successful report
before another decision. A read begun before that failure cannot unlock retry,
even if it finishes later: each read has a monotonically increasing local ID and
the failed action requires a later read. The server's terminal-state, role and
separate-reviewer rules remain the actual authority.

## Scope

Buffers contain unsent local text only: no browser storage, new endpoint, telemetry
or external provider. They clear on reload and are removed after a successful
report no longer presents that record/revision as editable. Superseded revision
text never becomes a rationale for a new revision. This is not durable draft
storage, independent human approval or production identity acceptance.

## Reproduction

The existing [isolated browser runner](../../scripts/verify_dashboard_design.py)
uses generated case/draft records on an owned temporary SQLite workspace. It
checks rationale isolation, refresh and focus behavior, held case and draft
requests, conflicting-button guards after rerender, an older read arriving after
a controlled failure, a fresh-read retry and persisted decision/history parity.
It also exercises revision isolation, blank-input rejection and narrow layouts.
The unconfirmed case-write response is simulated at the in-page request adapter
while a real report response is held. This avoids overlapping paused browser
interceptors. Successful case and draft decisions still use the actual local API,
and persisted history/decision rows are checked. All requests remain loopback-only.

## Verified result

The [source-bound receipt](../../evidence/review-rationale-20261229.json) records
552 passing hosted Chrome checks across six widths (320–1440px), source head
`c195d45895a65c53928244522fa6441b00873f7c`, executed merge
`58f112e116827b508632f1cd5e708224c95e7c63` and
[accepted run 52505792839](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/52505792839).
The earlier test-only run reproduced the empty rationale. Local validation passed
392 existing unit tests; 21 focused tests passed after feedback placement changed.
No uncaught page errors or measured horizontal overflow occurred.

[Reviewed mobile capture](../../evidence/review-rationale-20261229/mobile.png)
shows the generated revision-2 editor. The desktop review capture was blank on
inspection and was rejected as visual evidence; passing desktop behavior checks
are distinct from a useful screenshot. Earlier dashboard captures remain indexed.
Two intermediate runs failed because two paused browser interceptors conflicted;
the corrected adapter-level failure injection retained all behavioral assertions.

No real user database, external service or production environment was accessed.
Existing image and deployment gates stay separate. This builds on PR #41 and
must preserve that dependency; nothing is merged or deployed by this milestone.
