# Phase 6 — Multi-cloud infrastructure architecture planning

Status: implemented synthetic local planning reference. No live account, vendor service, price feed, security control or real resource provisioning is connected.

## Architecture reference
| Layer | Azure design candidate | AWS design candidate | GCP design candidate |
|---|---|---|---|
| Application | Managed application hosting | Managed application hosting | Managed application hosting |
| Data | Managed relational or object storage | Managed relational or object storage | Managed relational or object storage |
| Identity | Approved provider identity | Approved provider identity | Approved provider identity |
| Operations | Provider health and cost evidence | Provider health and cost evidence | Provider health and cost evidence |

The logical design treats service owners, approved read-only source contracts and environment boundaries separately. Vendor-specific products, permissions, regions, pricing and actual deployment require a subsequent authorized decision. No provider clients or infrastructure-changing functionality are included.

```mermaid
flowchart LR
  A[Azure fictional records] --> C[Local planning catalogue]
  B[AWS fictional records] --> C
  G[GCP fictional records] --> C
  C --> D[Inventory and planning totals]
  D --> E[Human architecture and cost review]
  C --> R[Recovery plan references]
```

## Implemented demonstration
- Six generated resource examples, two per provider, with ownership, type and example health.
- Provider and resource search filters.
- AED/month arithmetic using arbitrary fixture inputs: Azure 300, AWS 220, GCP 230; total 750. Not an actual quote, current price, forecast, or bill.
- Three planned recovery targets with owner, target RTO/RPO and unrehearsed evidence status.
- Governance design references and aggregate report integration.

## Acceptance
Use local synthetic fixture validation and test reporting. Real source integration requires explicit owner authorization and reviewed data fields, privacy, scope, budget and release approval. Real recovery claims require measured rehearsals. No new dependencies are needed.

See [local verification](../evidence/phase6-local-verification.md).
