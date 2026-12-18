# Phase 4 — Core local application development

**Status:** Implemented and tested on the synthetic local reference app. No real security monitoring, cloud access, physical access control, endpoint administration, identity enforcement or AI inference.

## New capabilities
| Module | Demonstrated behavior |
|---|---|
| Infrastructure domains | Three generated cloud, endpoint and facilities profiles linked to existing evidence and owner references |
| Evidence inventory | Category filter and search by generated event/asset reference |
| Case workspace | Existing illustrative case and review workflow preserved |
| Risk register | Four fictional risk examples and control links |
| Governance | Eight proposed control references, explicitly labeled with evidence status |
| Reporting | Aggregate JSON export derived from generated inventory and local demo history, excluding free-text notes and review rationale |

## API changes
`GET /api/workspace` returns the fixed synthetic catalog. `GET /api/report` returns aggregate counts from the local database and fixture. No third-party integrations or administrative actions were added.

## Startup
On a machine already running Phase 3, stop its terminal with Ctrl+C, pull the latest changes using `git pull --ff-only`, and restart using the same Python virtual environment and `python -m securecloud`. Open http://127.0.0.1:8915/ locally. No new packages are needed. The existing local case database is retained.

## Validation
See [Phase 4 verification](../evidence/phase4-local-verification.md). Programmatic tests and JS syntax passed; browser visual/interaction validation on the user's computer is pending.

## Remaining work
Real identity, tenant authorization, independent decision enforcement, PostgreSQL, Next.js, model evaluation, approved integrations, measured recovery and production review remain pending. The dashboard is a lab reference, not a real security management platform.
