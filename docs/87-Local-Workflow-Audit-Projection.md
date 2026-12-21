# Recorded workflow actions and private page export

Current extension: [R01-R10 workbench](89-R01-R10-Delivery-Workbench.md) and [isolated PostgreSQL acceptance](90-Isolated-PostgreSQL-Acceptance-Lab.md) add engine-validated workspace, retry and audit parity. Earlier recorded counts below describe the prior SQLite revision. Dashboard recovery remains SQLite-only.


The Implementation workspace now includes **Recorded workflow actions** at `/#workflow-audit`. It provides a read-only, paginated projection of persisted local case, draft and review data. This adds no workflow writes or new database tables. The default local fixture can use it; bearer mode requires a valid token, including the configured workspace claim when binding is enabled. Existing read roles, including viewer, may read the projection.

## What the records mean

Four action types are included: case creation, draft creation, draft review and case review. Records include their stored timestamp, case identifier, optional draft revision, current state and available structured decision. Current state is not an event-time snapshot; a created case can now be approved and an old draft can now be superseded. Free-text notes, draft bodies, rationale, history detail, subject identifiers and the configured workspace identifier are not selected for this response.

Actor attribution means a subject was stored with that record. Review separation compares the stored reviewer with known author subjects; missing authorship leaves separation unknown. When multiple case-review history rows make reviewer correlation ambiguous, those history rows remain unattributed. Different stored subjects do not establish different human identities: the local test issuer can issue all test identities. Typed draft decisions retain their recorded decision; case-review history does not invent a decision from its rationale or current state.

The projection is not an append-only, immutable or tamper-evident audit ledger. It does not record denied access, sign-ins, external security events or every system action. An operator with direct database access can change source data. No independent approval or production logging acceptance is established.

## Filters, pages and export

`GET /api/workflow-audit` accepts optional `kind` and exact generated case ID, `limit` 1-100 and `offset` 0-10000. Case IDs use the existing CASE-DEMO prefix plus eight hexadecimal characters, normalized to uppercase. Kind and case filters combine; timestamps descending and a unique record key break ordering ties. A read transaction keeps count and page in the same SQLite snapshot. Different page requests can observe intervening workflow changes; this is not a frozen multi-page export.

The UI offers 25, 50 or 100 records per page. Apply filters starts at the first page. Previous/next use the applied filter set. Clear resets filters and returns focus to the action selector. Refresh retains the applied page. Loading and failed requests clear the retained export, and stale responses cannot overwrite a newer request. Empty and unavailable results have distinct messages. The table has explicit headers and a focusable scrolling region.

**Export visible audit page** exports only the loaded page, its filters, pagination counts and scope. Case identifiers remain included, so keep the JSON private. A partial page is never labeled a complete audit log. When further records lie beyond the local offset window, the report states this and directs the operator to narrow filters. Export does not run tests, authorize actions or write back to the database.

SQLite and the opt-in isolated PostgreSQL engine use the same parameterized audit projection. The PostgreSQL lab verifies parity with migrated generated SQLite records; no existing database is connected. The endpoint retains API no-store behavior and uses generic invalid-query errors without echoing supplied values. Selecting a record does not grant authority to review it; existing roles, authorship and workspace checks remain enforced on workflow routes.

## Validation

The audit regression suite covers empty data, full workflow projection, absence of private text/subjects/workspace IDs, unchanged source bytes, unknown legacy attribution, ambiguous history, missing authors, same-subject separation, timestamp ties, filtered pagination, invalid parameters, workspace access, offset-window exhaustion, current-state semantics and portable nullable projection fields.

```powershell
python -m unittest discover -s tests -p test_workflow_audit.py
python scripts/verify_roadmap_ui.py --application --implementation --workflow-audit
python scripts/verify_roadmap_ui.py --application --implementation --workflow-audit --bearer --workspace-bound
```

Browser runs seed 26 generated cases and one draft in an isolated database, then check paging, combined filters, page-only export, omitted private markers, failure clearing, retry and geometry at four CSS widths. No actual user observations, human identity, security certification or live integrations are claimed. Executed results are recorded in `evidence/workflow-audit-verification.md`.
