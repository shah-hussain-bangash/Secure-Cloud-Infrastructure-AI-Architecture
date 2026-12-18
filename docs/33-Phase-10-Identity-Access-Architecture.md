# Phase 10 — Identity & access governance architecture

## Status and scope

Implemented: a **non-enforcing local policy rehearsal** with six fictional principal records, four role categories, eight hypothetical operations, 18 fixed scenarios and a dashboard decision trace. These are generated examples, not authenticated sessions, genuine access decisions, real role administration, tenant isolation or endpoint authorization. Do not deploy this unauthenticated demo outside loopback.

## Role model

| Role | Illustrative responsibility | Example permissions |
|---|---|---|
| Administrator | Maintain the role catalog, separate from business review | Catalog maintenance only |
| Analyst | Assemble evidence and create work | Read evidence; create case and draft |
| Reviewer | Independently evaluate submitted work | Read evidence; review case and draft |
| Auditor | Inspect governance records without changing them | Read audit; export aggregate |

The rehearsal first resolves a fictional principal and its status, checks the fictional resource scope, then checks the action and role. Review operations also require a known author in the same scope, distinct from the reviewer, with an analyst role. Unknown and out-of-scope inputs deny by default. No operation is performed by the evaluator.

```mermaid
flowchart LR
 S[Fixed fictional scenario] --> I[Resolve fictional principal]
 I --> T[Check active status and scope]
 T --> R[Check role and action]
 R --> D[Review author separation]
 D --> O[Illustrative allow or deny]
 O --> V[Read-only decision trace]
```

## Production architecture proposal (not implemented)

```mermaid
flowchart LR
 U[Enterprise user] --> ID[Approved enterprise identity provider]
 ID --> AP[Authenticated application boundary]
 AP --> P[Server-side access policy enforcement]
 P --> T[Tenant-scoped data service]
 P --> A[Governed access decision records]
 A --> Q[Independent audit review]
```

| Required component | Target design and acceptance prerequisite |
|---|---|
| Identity provider | Organization-approved federation and multifactor policy; independently validate configuration and lifecycle |
| Session assurance | Approved authentication middleware, verified identity and controlled session lifetime |
| Role assignment | Server-managed membership, owner approval, periodic review and timely removal |
| Authorization | Enforcement on every protected server request; UI visibility alone is insufficient |
| Tenant isolation | Tenant-scoped object access and storage; verify with authorized isolated test tenants |
| Separation of duties | Bind authorship and reviewer identities to immutable revisions; prohibit self-approval |
| Audit | Durable attributable decision records, policy version, controlled retention, access review |
| Operational readiness | Independent design review, least-privilege evidence, privacy and recovery validation |

No identity provider, directory, credentials or external tenants are used in this phase. Model tests do not establish that real access is blocked or prove production security.

## Implementation and acceptance

- `securecloud/identity.py`: immutable fictional role and principal catalog, fixed scenarios and deterministic decision report.
- `GET /api/identity`: read-only generated scenario results; no arbitrary request or principal injection interface.
- Dashboard: Identity policy lab section, role-permission matrix, scenario match counts, reasons and non-enforcement notice.
- `tests/test_phase10_identity.py`: eight model/API contract tests.
- Existing local app routes and database are unchanged except for the added read-only route and API version metadata.

Run the local tests and open the Identity policy lab section. Expected: **18/18 scenario contracts matched**, eight illustrative allow and ten illustrative deny examples. Verify the non-enforcement notice is visible. Browser visual acceptance remains pending.

Next: Phase 11 — enterprise database architecture and an isolated migration rehearsal. Real identity enforcement remains a separate release gate.
