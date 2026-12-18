# Phase 18 — Architecture governance dashboard

A read-only local register turns the Phase 17 requirements and delivery plan into a navigable dashboard. It uses fixed synthetic portfolio records, not information from real systems.

## Capabilities

- 27 requirements across 11 architecture domains, each with proposed owner, evidence status and evidence/next-gate reference.
- Explicit counts: 9 locally verified, 7 rehearsal only, 11 proposed. These are categories, **not compliance or readiness percentages**.
- Domain breakdown; combined domain/status/text filtering; accessible labels and empty state.
- Six delivery gates, including a production release gate explicitly marked not approved.
- Independent JSON register export: no local case notes, draft decisions or personal data. Exports the complete fixed register, irrespective of active filters.

## Technical implementation

The validated fixture in [architecture-governance.json](../fixtures/architecture-governance.json) is served through a read-only `GET /api/architecture-governance`. Validation rejects duplicate IDs, unknown status values, blank owners, unlabeled data and a production approval state. A contract test checks consistency with the [Phase 17 matrix](architecture/requirements-traceability.md).

The existing local dashboard refresh lifecycle renders the register. A failed refresh clears the architecture register and disables its export. The API does not record new approvals or assess live controls. No database migration is involved.

## Verification

See [Phase 18 verification](../evidence/phase18-local-verification.md). Reproduce the automated tests from the repository with:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The optional [browser runner](../scripts/verify_architecture_browser.py) uses a separate temporary synthetic database and blocks external page requests. It requires Playwright and an installed Chromium-based browser. The application remains local-only; do not publish the unauthenticated demo.
