# Navy and gold reference dashboard

The user supplied a ZTIN dashboard screenshot and requested the same visual
language for SecureCloud. This implementation follows its navy sidebar, blue
active navigation, gold accent, broad hero, inset workspace-status panel, four
shortcut cards and white metric grid. SecureCloud keeps its own domain content,
30 navigation destinations and existing workflows.

The city photograph is reused, without editing, from the user's existing
[ZTIN asset](https://github.com/shah-hussain-bangash/Zenith-Traffic-Intelligence-Nexus/blob/96acd067914282c0e2090b38a0b1693d18a85b67/ztin-mvp/ztin/static/hero-city.jpg).
Original Git blob: `0f11539d690a1cf97f048daae1c7f1fd314bffa4`.
It is served locally as `images/workspace-city.jpg`; no external image/font
request is introduced. The photograph is decorative, not deployment evidence.

The hero status panel reads actual generated asset/event/case counts. Loading
and unavailable states are explicit; a failed report clears the numbers. The
workspace label is informational rather than a pretend environment selector.
Fixture authentication and scope limitations remain visible. Buttons navigate
to real SecureCloud destinations. No traffic analytics, live cloud health,
production readiness or new authentication capability is implied by this design.

## Responsive behavior and verification

The hero is two columns on desktop and stacks below the existing 850px
navigation breakpoint. Its photograph stays outside the text column and is
hidden in compact layouts. Shortcut cards become two columns, then one; metric
cards follow the existing responsive grid. Short-viewports retain the scrolling
header fallback. Keyboard navigation, focused fields and report-failure recovery
remain in the existing browser suite.

The contrast guard now checks six text/control styles. Transparent text uses the
bounded navy gradient; opaque control backgrounds are checked directly. A
geometry check rejects photograph overlap with the text column. Controlled
negative model checks remain active. This bounded check is not a complete
accessibility audit or general photographic-background contrast scanner.

## Container and review-package asset selection

A final packaging inspection found the new JPEG absent from the exact selected
source catalog. A focused regression reproduced the omission. Add only
`securecloud/static/images/workspace-city.jpg` to the supported exact asset set
and catalog, then regenerate both SQLite and PostgreSQL Docker allowlists using
`python -m scripts.container_context --write` (and `--profile postgresql`).
No whole image directory or general JPEG suffix is admitted. The runtime regression checks byte preservation and rejection of other existing
JPEG paths. Separate host-side context commands verify both generated allowlists;
the host-only generator is intentionally excluded from runtime images. Archive access roles, path/link/size protections and image pins stay
unchanged. Manifest validation is separate from actual cloud deployment.

## Observed result

Implementation `c6087598a9e9cf90f82229e5cef0705359a27541` passed 650 browser
checks in [run 52692801719](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/52692801719),
executed merge `df987ef6263b847882fb7079ff3123f2a667b1ec`. Hosted unit validation
passed 392 tests. There were no page errors or owned-server cleanup failures.
All normal layouts fit their document widths; all 20 sampled short-viewport
focus targets were unobscured. The 48 hero text/control samples and photo bounds
passed the bounded palette guard.

[Desktop capture](../../evidence/reference-dashboard-20261230/desktop.png)
(1920×934) and [mobile detail](../../evidence/reference-dashboard-20261230/mobile.png)
(390×1300) are unedited original browser captures, visually inspected. Their
source binding and hashes are in the [receipt](../../evidence/reference-dashboard-20261230.json).
Mobile detail is a tall CSS viewport, not physical-device acceptance.

The PR remains stacked on #45. No merge or deployment is part of this task.
