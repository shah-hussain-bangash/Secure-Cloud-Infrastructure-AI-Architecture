# Enterprise architecture map

## Objective

Help solution architect reviewers understand the relationships among SecureCloud's conceptual areas of responsibility. This map describes a fictional portfolio workspace and does not represent a live network, data path, physical layout, service deployment or trust boundary.

## Conceptual grouping

```mermaid
flowchart TB
    A[Enterprise architecture scope]
    A --- B[Service domains]
    A --- C[Governance and assurance]
    A --- D[Delivery and operations]
    B --- B1[Cloud / facilities / EUC]
    C --- C1[Cyber / identity / AI / data / GRC]
    D --- D1[Architecture / recovery / experience]
```

Lines denote conceptual grouping only, not communication, access, connectivity or infrastructure dependencies.

The read-only map reuses the architecture governance catalog without changing requirement statuses. It groups exactly 11 domains and 27 requirements into three responsibility layers. Each selectable card displays the requirement count and original evidence category counts. The detail panel lists the selected requirements, proposed owners, status and evidence or next gate. A related-workspace link navigates to an existing local section.

| Category | Count |
|---|---:|
| Local verified references | 9 |
| Rehearsal only references | 7 |
| Proposed references | 11 |

These are historical evidence labels, not a readiness score or independent assurance.

## Interaction and boundaries

Native buttons with selected-state text semantics and keyboard focus open the relevant detail. The selected domain is retained across refresh; a failed refresh clears map content and displays an unavailable state. Responsive CSS is supplied, but actual new browser and accessibility acceptance are separate.

Open the dashboard and select **Architecture map**. GET `/api/architecture-map` returns fixed fictional responsibility groups. No network scanner, connector, deployment, remote data or operational control is added.

[Verification evidence](../evidence/architecture-map-verification.md).
