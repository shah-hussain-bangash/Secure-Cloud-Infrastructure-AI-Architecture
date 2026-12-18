# Consolidated portfolio overview — local verification

Date: 2026-12-18. Linux, Python 3.12.16; synthetic fixtures and disposable DB only.

- 163/163 automated Python tests passed (five new integrated overview checks).
- All 20 dashboard GET requests returned HTTP 200 through in-process TestClient.
- Source-derived overview cards reconcile: 11 domains, 27 requirements, 8 fictional risks, 4 ITSM entries, 6 cloud resources, 5 catalog entries, 16/16 deterministic AI checks, 4 continuity examples.
- Static links resolve to current sections; refresh bindings match the 20-report snapshot.
- Node syntax, mock DOM overview, sign-in and map checks passed. Overview mock checks cover cards, links, repeat render and stale clearing.

Reproduce: `python -m unittest discover -s tests -v` and, with Node available, `python -m scripts.portfolio_overview_snapshot | node scripts/verify_portfolio_overview.js`.

No added network integration or operational action. No new browser rendering, mobile layout verification, hosted CI, real model quality, live security assessment or production acceptance is claimed.
