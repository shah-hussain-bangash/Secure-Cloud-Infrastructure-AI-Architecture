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

Local and hosted results are recorded with exact revisions after execution.
This is a generated local workspace test, not production or complete
accessibility acceptance. The release and Azure gates remain separate.
