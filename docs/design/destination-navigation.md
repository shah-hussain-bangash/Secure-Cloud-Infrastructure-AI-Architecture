# Dashboard destination context

The refreshed dashboard previously kept “Architecture overview” in its header
when another module was selected. The header now uses the selected sidebar
label, or the section heading for destinations outside the sidebar. The browser
title follows the same context. Unknown fragments show “Architecture workspace”
instead of incorrectly identifying the overview.

A return-to-overview link appears outside the overview. The header stays visible
while moving through long reports. Its measured height is used as the anchor
scroll offset, including when a long destination label wraps on a narrow screen.

All local fragment links now share navigation behavior: retain history, close
compact navigation, focus the destination heading and scroll it clear of the
header. This includes overview cards, hero actions, the skip link, dynamically
rendered links and secondary shortcuts. Modified clicks, downloads, named
windows, previously handled events and unknown targets retain native behavior.
Browser Back/Forward updates context without forcibly stealing task focus.

The enhancement reads local markup only. It adds no API requests, browser
storage, tracking, identity or authorization behavior. Without JavaScript, the
native links still work and the persistent-header enhancement is inactive.

## Verification

Use the existing [dashboard browser runner](../../scripts/verify_dashboard_design.py)
and [read-only workflow](../../.github/workflows/dashboard-design.yml). The runner
now checks the stale-header regression, destination/title context at all 30
modules and six viewport widths, heading visibility beneath the persistent
header, hero/return focus, non-sidebar shortcuts, history and unknown-fragment
recovery, alongside the prior layout and refresh checks.

At implementation `64f0cf52ce7e532ab92b9212211cb4ba81ef7c0d`, all 392 existing
unit tests and 21 focused contracts passed locally. After desktop return-link
spacing was refined, implementation `67dba7118258f5f8e64f195f3d26322dddb2ff5a`
passed hosted Chrome
[run 52487926889](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/52487926889)
passed 410 browser checks at executed merge revision
`4849c1c790211acfd384cff746bd128e63de0652`. There were no uncaught page errors;
all six root scroll widths matched their viewport widths and owned cleanup passed.

[Bound results](../../evidence/dashboard-context-20261229.json),
[desktop capture](../../evidence/dashboard-context-20261229/desktop.png) and
[mobile capture](../../evidence/dashboard-context-20261229/mobile.png) retain the
actual test revision and screenshot hashes. Navigation context follows fragment
selection; it does not infer which section is visible during manual scrolling.
This is a generated local workspace test, not production or complete
accessibility acceptance. The release and Azure gates remain separate.
