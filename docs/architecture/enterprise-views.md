# Enterprise architecture views

All target views describe a hypothetical estate with owner-approved, minimized metadata only. No live systems, credentials, specific facility layouts, personal data or connection details are included. The reference is not a security control plane.

## 1. System context — proposed target

```mermaid
flowchart LR
  Cloud[Cloud service owners] --> E[Approved evidence exchange]
  EUC[End-user computing owners] --> E
  Facilities[Facilities service owners] --> E
  Security[Security governance owners] --> E
  E --> W[Evidence and governance workspace]
  Analysts[Authorized analysts] --> W
  Review[Independent governance reviewers] --> W
  W --> Report[Minimized oversight report]
  Report --> Board[Architecture and service owners]
```

Operational control, access decisions and response remain with each owning service. The workspace has no infrastructure administration or physical access authority.

## 2. Logical view — implemented local reference

```mermaid
flowchart TD
  Fixtures[Generated fixtures] --> Inventory[Evidence inventory]
  Cloud[Generated cloud records] --> Normalize[Connector contract]
  Inventory --> Case[Local case]
  Case --> Draft[Deterministic advisory draft]
  Draft --> Review[Illustrative review]
  Review --> History[(SQLite history)]
  History --> Report[Aggregate report]
  Normalize --> UI[Local dashboard]
  Report --> UI
  Policy[Non-enforcing policy examples] --> UI
```

The reference is loopback-only, unauthenticated and uses synthetic records. It has no trained model or external operational actions. See [integrated validation](../37-Phase-14-Integrated-Release-Validation.md).

## 3. Domain decomposition — proposed target

| Domain | Business capability | Evidence boundary | Owner | Current reference |
|---|---|---|---|---|
| Cybersecurity governance | Risk ownership, control evidence and review | Approved control reference and case metadata | Security governance | Synthetic evidence, risk register and case history |
| Physical security | Facilities service assurance | Non-personal service health/freshness summaries only | Facilities | Generated feed-freshness examples |
| EUC | Device estate governance | Approved aggregate compliance and lifecycle summaries | EUC owner | Generated device examples |
| Cloud infrastructure | Asset ownership, planning and cost oversight | Approved inventory categories and budget summaries | Cloud owners | Fictional multi-cloud planning and normalization |
| AI architecture | Advisory evidence summarization | Minimized approved case context; source references and uncertainty | AI governance owner | Deterministic mock provider with abstention |
| Data governance | Classification, retention and accountable access | Evidence metadata and separately reviewed retention rules | Data owner | Local history and minimized aggregate export |

## 4. Conceptual governance boundary — proposed target

```mermaid
flowchart LR
  A[Source owner approves data scope] --> B[Data owner approves classification]
  B --> C[Evidence intake and ownership]
  C --> D[Analyst prepares case]
  D --> E[Advisory draft or abstention]
  E --> F[Separate reviewer evaluates draft]
  F --> G[Separate case decision]
  G --> H[Accountable owner records disposition]
  H --> I[Aggregate oversight]
```

Design requirements: authenticated independent identity and appropriately scoped access, minimized data, auditability, retention and explicit uncertainty. The local demonstration illustrates review states but does not enforce identity or demonstrate control effectiveness.

## 5. Delivery placement — proposed, not deployed

```mermaid
flowchart TB
  Owners[Independent domain service owners] --> Exchange[Approved evidence exchange]
  Exchange --> Workspace[Approved enterprise workspace]
  Identity[Enterprise identity owner] --> Workspace
  Workspace --> Records[Managed record service]
  Workspace --> Advisory[Approved advisory service]
  Workspace --> Oversight[Governance and operations oversight]
  Records --> Recovery[Managed recovery service]
```

Target platform decisions require a sponsor, data owner approval, independent review and isolated acceptance. No production topology, connection configuration or operational procedures are specified here.

## Data classification assumptions

Use generated data for all demonstrations. For a future authorized evaluation, the privacy owner must define the permitted purpose, classification, retention and disclosure rules before source access. Exclude person-level building access logs, video, secrets, endpoint contents and customer data by default. Report unknown coverage as unknown, never as compliant.
