# Delivery roadmap and cost assumptions

**Illustrative review-planning scenario only.** Dates, staffing, funding, authorized scope and enterprise evaluation have not been agreed. Do not interpret person-days below as implementation duration, procurement pricing, a financial forecast or a production budget.

## Gate-based work packages

Each of the 27 architecture requirements is assigned exactly once according to the [pinned acceptance register](architecture/current-acceptance-register.json). G0 has no assigned requirement ID because business scope is an overarching prerequisite, not a catalog item. The 11 proposed requirements remain proposed. Prior G2 evidence is a local reference result, not independent gate sign-off.

| Work package | Proposed owner | Requirement IDs | Proposed items | Exit artifact | Illustrative review effort (person-days) |
|---|---|---|---:|---|---:|
| G0 Business case | Sponsor | — | 0 | Written scope, purpose, owner, budget envelope and decision authority | 3–5 |
| G1 Architecture and ownership | Architecture lead / domain owners | ENT-02, PHY-02, GOV-01 | 2 | Review rubric, approved boundaries, privacy exclusions and named owners | 5–8 |
| G2 Local reference review | Delivery lead | ENT-01, CYB-01, CYB-02, PHY-01, EUC-01, CLD-01, CLD-02, AI-01, AI-02, IAM-01, DAT-01, DAT-02, DAT-03, UX-01, OPS-01 | 0 | Independent replay of synthetic demo and evidence; document discrepancies | 2–4 |
| G3 Experience review | Product owner | UX-02 | 1 | Representative browser/device/task matrix and accessibility findings | 5–10 |
| G4 Separately authorized evaluation | Sponsor / service owners | CYB-03, EUC-02, CLD-03, AI-03, IAM-02, DAT-04, OPS-02 | 7 | Written non-production scope, approved representative evidence and independent evaluation findings | 10–20 |
| G5 Release decision | Sponsor / governance owner | GOV-02 | 1 | Documented residual risks, service ownership and accountable decision | 3–5 |
| **Total** | | **27** | **11** | | **28–52** |

Effort values are invented solely to illustrate planning arithmetic for review activities, not the cost or time of real technical implementation. G4 is not authorized; the example must not be used to start evaluation. Gate dependencies follow the existing [delivery operating model](architecture/delivery-operating-model.md), with scope/ownership before independent review and separately authorized evaluation before a release decision.

## Cost assumptions and decision controls

The inherited fictional cloud inventory is retained as a transparent example. It is not current cloud pricing or a forecast.

| Provider | Example cost (AED/month) | Example envelope (AED/month) | Envelope minus cost (AED/month) |
|---|---:|---:|---:|
| Azure | 300 | 280 | −20 |
| AWS | 220 | 240 | +20 |
| GCP | 230 | 250 | +20 |
| Total | 750 | 770 | +20 |

Source: [existing FinOps design](57-Enterprise-FinOps-and-Cloud-Cost-Governance.md). The aggregate +20 does not negate the Azure −20 example. No actual spending or savings are measured.

For any future approved plan, request real scope and rates before costing:

- Review labor = approved effort by role × approved rate for that role.
- One-time costs = approved evaluation/design effort + approved setup, licensing and vendor onboarding quotes.
- Recurring costs = approved service charges + support, staffing and license obligations under the selected scope.
- Include documented uncertainty, taxes where applicable, usage assumptions and contingency only when the accountable sponsor approves them.
- Keep recurring and one-time costs separate; do not add the fictional AED 750 to an actual budget.

The editable [planning scenario JSON](architecture/delivery-planning-scenario.json) preserves example quantities, units and source labels. No actual budget or release approval is granted.
