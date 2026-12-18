# Enterprise service lifecycle dashboard

## Objective

Extend the fictional campus architecture workspace with a shared, read-only view of physical security (facilities) and end-user computing (EUC) evidence. Keep evidence age, source availability, retirement and declared evidence separate from operational health or approval.

## Design and data flow

```mermaid
flowchart LR
    F[Fixed fictional fixture] --> V[Existing lifecycle rehearsal rules]
    V --> R[Read-only lifecycle report]
    R --> A[GET /api/service-lifecycle]
    A --> D[Service lifecycle dashboard]
    D --> H[Illustrative owner review visibility]
```

The application builds the report from the bundled fixture at startup using the same summarizer as the offline script. Refresh displays the report again; it does not collect data or change cases, assets, or governance decisions. No network connectors, user-supplied inventory or control operations are introduced.

## Dashboard

- Workspace navigation includes **Service lifecycle**.
- Summary cards show 10 records, 7 active, 2 retired, 1 lifecycle unknown, and 6 suggested owner reviews.
- The domain table distinguishes fresh, stale, unavailable, unknown and not applicable. Each domain has five fictional records and three suggested reviews.
- The record table distinguishes declared evidence from calculated record freshness and displays fictional owner groups.
- The fixed reference timestamp and illustrative 24-hour window are visible. Neither is an SLA.
- Tables use labelled, keyboard-focusable regions and text status labels; the existing responsive layout is reused.

## Architect acceptance boundaries

The report is synthetic, has no production approval and provides no remediation, live monitoring, authentication, device administration, physical access control, incident classification or compliance determination. An owner-review suggestion is a bookkeeping indicator, not a real ticket or authorization. Existing architecture requirement and release acceptance states remain unchanged.

## Local verification

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m uvicorn securecloud.app:create_app --factory --host 127.0.0.1 --port 8918
```

Open the local URL, choose Service lifecycle, and compare its summary to the fixed JSON report. Use a free loopback port if necessary. This remains an unauthenticated synthetic demo; do not expose it publicly.

See [verification evidence](../evidence/service-lifecycle-dashboard-verification.md). Actual desktop/mobile rendering, independent review, hosted CI and production requirements remain distinct acceptance activities.
