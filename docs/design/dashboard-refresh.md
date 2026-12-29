# SecureCloud dashboard design

The overview now leads with a clear architecture entry point, a compact report
summary and three capability groups. The previous large photograph and shortcut
row competed with the report data; the new header uses a lightweight, decorative
architecture illustration. It explicitly represents a conceptual reference, not
connected cloud resources.

- Charcoal navigation, a restrained green accent and consistent line icons.
- Eight existing report counts remain data-bound and link to their source modules.
- Three capability cards group infrastructure, governance and evidence workflows.
- A numbered evidence journey provides a starting point for a new reviewer.
- Secondary shortcuts sit after the overview instead of competing with the header.
- All 30 navigation destinations, forms, exports and report/API bindings remain.

The local synthetic scope, unapproved release status, unavailable/error states and
fixture classifications stay visible. There are no invented uptime, security,
model-quality or deployment metrics. No external font, UI framework, analytics,
model request or new application dependency was added.

## Interaction and responsive behavior

At 850 CSS pixels and below, the existing navigation toggle, Escape behavior and
destination focus handling remain in use. Search still filters native links;
Enter follows a unique match, and Escape clears the query before closing a compact
menu. Decorative SVG icons are hidden from assistive technology, so link names
stay unchanged. The existing no-JavaScript links remain available.

Cards reflow for narrow screens, fields use mobile-friendly text sizes, tables
retain their own scroll containers and focused controls remain outlined. Reduced
motion preferences disable transitions. Forced-colors mode retains a destination
outline and omits the decorative header illustration. These provisions are not a
full accessibility or independent assistive-technology audit.

## Reproduce the checks

```bash
python -m pip install -r requirements.txt 'playwright==1.62.0'
python -m unittest discover -s tests -q
node scripts/verify_navigation_search.js
python -m scripts.verify_dashboard_design \
  --browser /path/to/installed/chrome \
  --output .local/dashboard-design-new-run
```

The optional browser runner creates an owned temporary SQLite fixture and
loopback server, blocks requests outside that server, and uses a disposable
browser context. It checks six widths (1440, 1024, 850, 768, 390 and 320), all 30
navigation destinations at each width, search/focus/Escape, report refresh and
horizontal layout. It saves synthetic desktop/mobile screenshots and JSON.
Use a fresh output directory. The server, browser and generated database are
cleaned up. No normal browser profile, user database, cloud or model is contacted.

The [read-only CI workflow](../../.github/workflows/dashboard-design.yml) uses the
runner's installed Chrome and retains screenshots/results for 14 days. It has no
deployment credentials or write permissions. Browser versions are recorded, not
pinned: this is UI acceptance, not a reproducible browser-image claim.

## Verification record

Local Linux at implementation `8188b685db5a71e52f2eea0fec9f42f78d2dbadb`
(exact tree of local commit `a04ad94`): all 392 existing tests passed, including 17
focused dashboard/report/navigation contracts. The navigation mock also passed
with nested SVG markup. The refined implementation
`066285b9f79ee2722c36074e99f734ed3b76315c` passed 17 focused checks locally and
[hosted Chrome run 52486154187](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/52486154187)
passed **206 browser checks** at executed merge revision
`4fa86b5aff3757b05fd0f331766dfd45d0618272`. All six widths had root scroll width
matching viewport width and no sampled overview component outside the viewport.
There were no uncaught page errors; owned server cleanup completed.

Genuine [desktop](../../evidence/dashboard-ui-20261229/desktop.png) and
[mobile](../../evidence/dashboard-ui-20261229/mobile.png) screenshots were visually
reviewed. The mobile refinement compacts the header and hides the decorative
illustration below 600 pixels. [Bound results](../../evidence/dashboard-ui-20261229.json)
record exact revisions, screenshot hashes, browser and environment boundaries.
Sampled secondary-text contrast is 5.26:1 and 5.43:1 on the solid background;
this is not a complete contrast or accessibility audit.

Runtime image policy and Azure deployment acceptance remain separate gates. This
UI change does not resolve existing OS findings or authorize a cloud deployment.
