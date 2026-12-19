# Independent architecture review and real-world evidence preparation

**SecureCloud AI · 19 December 2026 · Author-side preparation · evidence baseline `418a7b698eb56f4b67bc37e4aa0d9b0013068b9e`**

**Status: reviewer not appointed; independent review pending; real-world evaluation not started; production not approved.** This package prepares a qualified reviewer and consenting evaluators to assess a local synthetic reference. It neither authorizes operational access nor records actual business outcomes. Use the existing [portfolio entry point](72-Enterprise-Architecture-Portfolio-Consolidation.md) for the current evidence and scope.

## 1. Appoint the independent reviewer

The project owner should invite a qualified architect or engineering reviewer who did not implement the reviewed work. Verify their permission to access this repository, agree the exact commit and scope, and record the independence declaration privately. A reviewer can assess the design before deciding whether any local replay is appropriate. Do not publish names, employers or private findings without permission.

- [Open review issue #1](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/issues/1) is the existing action tracker; it remains open.
- [Rubric AR-01–AR-10](45-Independent-Architecture-Review-Package.md) and [blank record](46-Independent-Architecture-Review-Record.md) remain authoritative. Use the outcomes supported for local scope / needs clarification / not supported / not assessed.
- Review the exact evidence baseline listed above, not an unspecified moving branch. The recorded 195/195 Linux and Windows tests, 25/25 in-process GETs and 48/48 sampled Edge interactions belong to the published previous application revision `1e49e76`. These are author-side local results, not independent outcomes.
- If replaying, use the [local runbook](29-Local-Deployment-Runbook.md) with only generated records in an isolated local workspace. The visual sign-in is not authentication. Do not expose the demo to a network.

## 2. Reviewer evidence checklist

| Rubric | Reviewer discussion | Current material |
|---|---|---|
| AR-01 Business alignment | Does the stated purpose and review scope address an understandable problem? | [Portfolio](72-Enterprise-Architecture-Portfolio-Consolidation.md) |
| AR-02 Domain architecture | Are conceptual domain boundaries and local-only workflow accurate? | [HLD/LLD reconciliation](64-Enterprise-Solution-Architecture-Delivery-Package.md) |
| AR-03 Data and privacy | Do the data classifications, illustrative ownership and exclusions match the claims? | [Data governance](56-Enterprise-Data-Governance-and-AI-Assurance.md) |
| AR-04 Workflow/accountability | Can the reviewer distinguish fictional decisions and governance records from independently enforced authority? | [GRC](52-Enterprise-Governance-Risk-and-Compliance.md), [synthetic workflow rehearsal](47-Synthetic-Governance-Workload-Pilot.md) |
| AR-05 AI governance | Are deterministic summaries, abstention and absence of actual model inference clear? | [AI integration reference](35-Phase-12-Governed-AI-Integration.md) |
| AR-06 Identity | Are role scenarios explicitly non-enforcing? | [Identity architecture](33-Phase-10-Identity-Access-Architecture.md) |
| AR-07 Data/recovery | What does the disposable database rehearsal establish, and what remains proposed? | [Database architecture](34-Phase-11-Enterprise-Database-Architecture.md) |
| AR-08 Experience | Is the sampled CSS viewport evidence separate from accessibility or physical-device acceptance? | [Responsive design](60-Responsive-UI-UX-Verification.md), [latest browser evidence](../evidence/technology-standards-browser-verification.md) |
| AR-09 Quality | Can an independent reviewer reconcile the recorded results and identify discrepancies? | [Local results](../evidence/technology-standards-verification.md), [portfolio audit](../evidence/enterprise-portfolio-consolidation-2026-12-19.json) |
| AR-10 Delivery readiness | Are the gate prerequisites and hosted CI limitations accurately represented? | [Delivery roadmap](66-Delivery-Roadmap-and-Cost-Assumptions.md), [CI record](../evidence/phase20-hosted-ci-diagnosis.md) |

Keep the [27-requirement register](architecture/current-acceptance-register.json) unchanged until actual review evidence warrants a separately documented decision. Currently 9 local-verified, 7 rehearsal-only and 11 proposed; all independent outcomes unassessed.

## 3. Proposed consented usability and evidence study

The proposed study assesses human task completion and clarity using **fictional scenarios only**. A real volunteer's observed experience is different from synthetic API timing, but it does not establish real infrastructure performance. Any organization-specific evaluation requires separate written authorization. No real customer data, device identifiers, company assets, credentials, surveillance footage or operational records are needed or allowed in this study.

**Suggested initial plan:** 3 consenting evaluators, 4 paired task scenarios each, target 12 paired observations. This is a planning target, not a sample already collected or a statistically representative study. Use a paper/table-only reference sheet containing the same generated information as the comparison baseline; preserve identical expected answers across variants. Alternate order across complete task pairs where feasible, report the order and note carryover/learning effects.

| ID | Fictional task | Success criterion agreed before timing |
|---|---|---|
| T1 | Identify the documented proposed owner and freshness status of one generated facilities/EUC entry | Two fields match the supplied reference |
| T2 | Read a fictional cloud planning amount and its units | Value and period match the reference, and evaluator states it is not real spend |
| T3 | Identify a governance evidence reference and review status | Correct reference and distinction between a proposal and an approval |
| T4 | Locate a technology lifecycle proposal and its exception status | Correct lifecycle category and no inferred approval |

Use comparable fixtures in both conditions, instruct participants equally and allow them to stop at any time without penalty. No screen recording or identifying metadata by default. Record a result for both conditions, including incomplete pairs and corrections; do not discard unfavorable observations.

### Observation protocol

1. Obtain consent and document the approved purpose, private storage location, access owner, retention/deletion decision and publication permissions before collecting anything. Keep the consent record separate and private.
2. Predefine the scenario version, expected answer, task limit and start/stop method. Allow equal practice on a separate fictional task in both conditions.
3. Time active work from task presentation to submitted answer, using the same method and time limit. Record completion, answer correctness and rework count; mark timeout or withdrawal without guessing a duration. Do not score participants as employees.
4. Use the blank [observation CSV template](architecture/evaluation-observation-template.csv) in a private copy. One row per participant code, task, and condition. Use random local study codes without real identity; no free-text notes, asset identifiers, credentials or contact fields. Incomplete or withdrawn rows may have blank time/correctness fields. Do not commit populated rows.
5. Review the results with an independent reviewer before sharing. Any publishable aggregate must receive separate permission; when small cells risk identifying a participant, withhold or combine them appropriately.

### Template field conventions

Use neutral random participant codes; task IDs T1–T4, a predefined scenario version, condition `reference` or `portal`, order 1 or 2, and outcome `completed`, `timeout` or `withdrawn`. Active seconds are nonnegative observed elapsed seconds for completed tasks; correctness is `yes` or `no`; rework is a nonnegative integer. Leave unavailable values blank instead of imputing them. Report any not-started tasks outside the CSV as missing coverage. Keep all filled data private.

### Measures and interpretation

| Measure | Definition |
|---|---|
| Coverage | Number of consenting participants, attempted tasks and complete matched pairs, with missingness counts |
| Completion | Completed tasks / started tasks, by condition; report numerator and denominator |
| Correctness | Correct completed answers / completed answers, by condition; report incomplete counts separately |
| Time | Median active seconds by condition and median paired difference (baseline minus portal) over complete, correct matched pairs only; disclose the inclusion rule and don't infer time saved for incomplete attempts |
| Rework | Number of corrections prior to submission, by condition; report denominators and variation |

Report limitations: small convenience sample, order/learning effects, task selection, fictional dataset, devices and accessibility scope. Do not claim actual cost savings, production capacity, cybersecurity effectiveness, personnel performance, real-world AI accuracy or generalizable causal improvement. No percentage improvement will be published until genuine comparable observations and denominators are available. The earlier [30-case automated rehearsal](47-Synthetic-Governance-Workload-Pilot.md) is distinct evidence and must not be reinterpreted as human task performance.

## 4. Blank aggregate release record

| Field | Current value |
|---|---|
| Reviewer appointment / independence | Not recorded |
| Approved scope and consent | Not recorded |
| Actual number of participants and pairs | Not collected |
| Completion and correctness | Not measured |
| Paired time difference and rework | Not measured |
| Limitations and exceptions | To be documented from observations |
| Approved publishable aggregate | Not available |
| Independent review / production decision | Pending / not approved |

## 5. Next owner action

Invite a qualified independent reviewer and request consent from willing evaluators for the fictional tasks. Establish the study scope before any collection. The reviewer should complete the existing rubric in a private record and identify discrepancies, owners and follow-up. After review and explicit disclosure permission, an aggregate case study may be prepared and linked from the portfolio. Do not upload real records, sensitive information, raw observations, consent forms or participant details to GitHub.

No application, tests, integrations, real operational controls, reviewer appointments or approval decisions were changed in this preparation phase.
