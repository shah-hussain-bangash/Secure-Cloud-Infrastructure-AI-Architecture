# Development roadmap and dashboard UX

The current dashboard includes an overall development roadmap at `/#development-roadmap`. It presents the 20 documented local reference milestones and 10 proposed remaining work packages. Later portfolio, evaluation and navigation enhancements supplement that historical baseline.

Each phase has a status, owner or proposed owner, dependency, completion evidence, workspace link and repository evidence link. Search and status filtering combine; clearing restores the full list and keyboard focus. Expand a phase to inspect details. JSON export always includes the full snapshot, independently of the current filters.

Statuses distinguish local milestones documented, review pending, planned and blocked. This is a dated local planning snapshot, not an editable task system or a production-readiness percentage. The hosted CI blocker is historical and requires fresh confirmation before treating the account condition as resolved. Real identity, PostgreSQL, model and cloud integration, participant evaluation and accountable release acceptance remain outstanding.

The interface adds quick destinations, summary cards, a next-step callout, native expandable phase details, responsive controls, explicit empty results and visible focus. Existing report and case workflows remain available. The module search now includes 29 destinations.

## Verification

`python scripts/verify_roadmap_ui.py` runs standalone static UI checks using installed Chrome and a disposable profile. It intentionally serves no application APIs to verify that roadmap interaction is independent of API availability. Four measured CSS frames (1440, 768, 390 and 320 px) each passed 15 sampled checks: 60/60 total. No horizontal document overflow was observed in those samples.

See `evidence/roadmap-ui/results.json` for raw results. Programmatic browser events do not establish manual keyboard, screen-reader, physical-device, full accessibility or production acceptance. Application regression results are recorded separately in `evidence/development-roadmap-verification.md`.

`python scripts/verify_roadmap_ui.py --application` also passed 64/64 checks across the same four widths with real local application APIs and an isolated disposable database. This variant adds a loaded-application-data assertion in each frame. The two suites overlap and are reported separately.
