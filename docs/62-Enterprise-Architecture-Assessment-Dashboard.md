# Enterprise architecture acceptance assessment dashboard

The author-side assessment register from [the acceptance and governance handoff](61-Enterprise-Architecture-Acceptance-and-Governance.md) is now available as a **read-only local synthetic dashboard**. It does not grant approvals, change requirement categories, introduce authentication or connect to real services.

## Workflow

1. Open **Architecture assessment** in the workspace governance navigation.
2. Review the four summary cards and six decision-gate cards. The current register contains 27 requirements across 11 domains, including 11 proposed requirements; all 27 independent outcomes are unassessed.
3. Filter the queue by evidence category and review gate, or search identifiers, domain, requirement, proposed review owner and criterion. Each row displays existing stored reference paths or the proposed next gate, not a claim of control effectiveness.
4. Export the read-only report as JSON if needed for a fictional portfolio review. The export contains only the fixed register and derived summaries. No actual reviewer or production decision may be entered in this dashboard.

## Data and integrity

The local GET report at `/api/architecture-assessment` loads [the existing pinned register](architecture/current-acceptance-register.json), validates one row for each canonical architecture requirement, and compares identifiers, domain, requirement text and L/R/P evidence category with the architecture catalog. Proposed rows require a next gate and no implementation evidence. The model rejects claimed independent outcomes or production approval. These are local data validation contracts, not authentication or actual assurance.

The six decision dispositions preserve the prior handoff: hypothetical business scope, pending architecture review, prior local verification, partial experience evidence, enterprise evaluation not started, release not approved. A failure to load the workspace clears the assessment summary, cards and rows and disables export.

## Local verification

- [Verification record](../evidence/architecture-assessment-verification.md).
- `python -m unittest discover -s tests -v`
- `python -m scripts.portfolio_overview_snapshot | node scripts/verify_assessment.js` (Node required)

Real browser interaction, physical-device and accessibility assessment, hosted CI, and independent architecture sign-off remain separate pending gates.

## Later sampled browser verification

The subsequent [browser acceptance and executive report](63-Assessment-Browser-Acceptance-and-Executive-Reporting.md) documents an internal-navigation focus finding, its fix, 176/176 Linux and Windows tests, 36/36 sampled final Edge checks, and three actual screenshot crops. Physical-device, comprehensive accessibility and independent acceptance remain pending.
