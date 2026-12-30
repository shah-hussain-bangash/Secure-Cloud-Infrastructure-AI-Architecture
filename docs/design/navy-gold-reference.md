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

The PR remains stacked on #45. Reviewable implementation and genuine hosted
screenshots are published after browser verification; no merge or deployment
is part of this design task.
