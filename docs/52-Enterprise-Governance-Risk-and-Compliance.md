# Enterprise governance, risk and compliance dashboard

## Objective and boundaries

Provide a fictional executive view of internal risk bookkeeping, control ownership and architecture evidence references without performing a real assessment. The project demonstrates traceable design decisions, not regulatory compliance, certification, actual exposure, or production approval.

## Data flow

```mermaid
flowchart LR
    A[Fixed fictional risk ratings] --> D[Internal GRC report]
    B[Workspace control catalog] --> D
    C[Architecture requirement catalog] --> D
    D --> E[Read-only local API]
    E --> F[Executive summary]
    E --> G[Illustrative heatmap]
    E --> H[Control and evidence register]
```

The report validates eight generated risk identifiers, 1–5 integer ratings and internal references. It preserves the source control and requirement statuses. The eight workspace control references and 17 architecture requirement references use separate namespaces; a workspace GOV-02 is not the same as architecture GOV-02.

## Illustrative rating method

Likelihood × impact gives a score between 1 and 25. The demo-defined bands are low (1–4), moderate (5–9), high (10–16), and very high (17–25). These numbers are invented training inputs, not measured likelihood, calibrated impact, loss estimates or residual risk.

| Band | Fictional records |
|---|---:|
| Low | 1 |
| Moderate | 3 |
| High | 3 |
| Very high | 1 |

The 25-cell heatmap reconciles exactly with the eight records. Each cell includes a count and text band; color is supplementary.

## Traceability

The report links eight existing internal workspace controls to 17 distinct architecture requirements (3 local verified, 5 rehearsal only, 9 proposed). Each risk shows the control owner, source status, architecture status and illustrative review topic. These are internal reference links, not a mapping to an external standard, an audit opinion or proof of effectiveness. Existing requirement and acceptance statuses are unchanged.

Domains include cloud, cybersecurity, facilities, end-user computing, AI, infrastructure and governance. Actual risk workshops, approved criteria, evidence collection, external-framework applicability, independent assessment and remediation approvals would require separate authorized work.

## Use

Start the local demo, open the dashboard and select **GRC dashboard**. The fixed report is read-only at `GET /api/grc`. No live connector, operational action, evidence ingestion or production authentication has been added.

[Local verification](../evidence/grc-dashboard-verification.md).
