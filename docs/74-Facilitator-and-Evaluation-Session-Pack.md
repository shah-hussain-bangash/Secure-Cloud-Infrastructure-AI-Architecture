# Facilitator and evaluation session pack

**19 December 2026 · SC-EVAL-V1 · Prepared, not executed.** Source baseline: `7267055527a0b86f5f4021eee4e935a9bab70e0c`. This operationalizes the [evaluation preparation](73-Independent-Review-and-Real-World-Evidence-Preparation.md) without creating participant observations. Prior author-side local test and browser evidence are unchanged. No real-world or independent outcome is claimed.

## Materials

- [Participant task cards](evaluation/participant-task-cards.md): distribute to consenting participants.
- [Fictional reference tables](evaluation/fictional-reference-tables.md): provide only during the document condition.
- [Blank observation CSV](architecture/evaluation-observation-template.csv): copy privately before filling; leave repository copy empty.
- [Local runbook](29-Local-Deployment-Runbook.md): keep the fictional portal isolated on a loopback address.
- [Independent review record](46-Independent-Architecture-Review-Record.md): reviewer completes privately after actual assessment.

## Session sequence

1. Owner confirms written purpose, approvals, consent, secure private storage, disclosure permission and a reviewer independent of the work. Do not collect identifying information, use real devices/assets as data, or inspect any external system. Stop if authorization is absent.
2. Use the pinned local application and verify the fictional labels in the reference against the portal before inviting participants. If they differ, stop and revise both conditions under a new scenario version. Keep the visual sign-in explanation explicit; it is not authentication.
3. Provide the same four task cards for both conditions, not this answer key. Give equal practice on a different generated row in each condition (e.g. locate owner of EUC-DEMO-LIFE-01). Do not reveal answers or provide hints during timing. Use one device/input method and a consistent start position (reference document beginning vs portal overview), with browser search allowed consistently if available.
4. Suggested predeclared task cap: 120 seconds per attempt, chosen for this small pilot, not a benchmark. Time from task presentation to submitted answer. Record completion, correctness and corrections using the existing CSV conventions. For timeout or withdrawal leave active seconds and answer correctness blank under the agreed protocol. Stop on participant request.
5. Alternate conditions as shown below; complete both variants of each task where consent permits. No repeat after seeing the answer; no coaching. Record missing observations rather than guessing. Recall/carryover cannot be removed with identical questions; state that limitation.
6. Keep all filled rows and consent records private. Only release approved nonidentifying aggregate results; suppress small cells when necessary. Review the findings before making any public claim.

### Suggested counterbalancing schedule (not actual assignments)

R = reference document first; P = portal first, followed by the other condition. Codes shown are planning slots only, not participant identities.

| Slot | T1 | T2 | T3 | T4 |
|---|---|---|---|---|
| A | R | P | R | P |
| B | P | R | P | R |
| C | R | P | R | P |

Three planned volunteers × four paired tasks = 12 pairs / 24 attempts if all complete. Six pairs start in each condition. This balances starting condition overall, not within each task or participant population. A small convenience sample is descriptive only.

## Facilitator-only answer key

Do not open this section during participant tasks. A completed answer is correct only if all requested elements are present. Ignore case and equivalent wording without changing meaning.

| Task | Expected answer |
| --- | --- |
| T1 | Facilities service owner; Stale |
| T2 | 60 AED/month; no, a fictional planning input |
| T3 | Organization-specific assessment and accountable approvals; Proposed; no |
| T4 | Modernize; exception requested, pending review, not approved |

T1 freshness is independent of declared evidence. T2 must state the units and fictional basis. T3 must retain proposed status and non-approval. T4 must distinguish an exception request from an approval.

## Recorded reconciliation (preparation only)

The published service-lifecycle fixture, cloud fixture, architecture register fixture, technology standards fixture, lifecycle summarizer, portal JavaScript and HTML were matched by seven Git blob hashes to the local preparation baseline. The deterministic service-lifecycle summarizer was run locally; its ten records are reproduced in the reference. The other three tables are direct field projections from the retrieved fixtures, with the portal's displayed labels. The four answer-key entries were reconciled to these records. No browser task replay, new application regression test, independent validation or participant session occurred.

| Source path | Pinned blob SHA |
| --- | --- |
| fixtures/service-lifecycle-demo.json | e7f3532c04a1be7fc69d04973ee65264e24dc306 |
| fixtures/cloud-demo.json | b28401f2e3969a580d01f94e7c6e6b3be8d3bf1c |
| fixtures/architecture-governance.json | 526358e4ada79572efeb68d0baeb2ab7a4dd3faa |
| fixtures/technology-standards-demo.json | f3e39a21af291838b1cddeae1e3e206569d3ebd4 |
| scripts/rehearse_service_lifecycle.py | d93a1ea4688ee2f2ec59259393432e8e35d199f9 |
| securecloud/static/app.js | d6326d02ee282fe8f689eba604b4a90c87170c46 |
| securecloud/static/index.html | 90c0d9f36c9e570beee9c73381a571f046641b22 |

| Collection | Reference rows |
|---|---:|
| Service lifecycle | 10 |
| Cloud resources | 6 |
| Architecture requirements | 27 |
| Technology standards | 7 |
| Total | 50 |

## Owner-side local data dry run

The running local Windows demonstration subsequently returned 6/6 expected report-level checks across the four fictional task sources. [Observed dry-run evidence](../evidence/evaluation-task-report-dry-run.md). No fresh browser interaction or volunteer session was performed.

## Owner handoff

Actual participants: **0**. Actual paired observations: **0**. Completion, correctness, effort and paired time: **not measured**. Independent reviewer: **not appointed in the verified prior record**. Enterprise evaluation: **not started**. Production release: **not approved**.

The next step requires a real human decision: appoint the reviewer, invite willing volunteers, obtain permission, and conduct the session. Do not fabricate results or treat synthetic timings as user productivity. This document is not an enterprise security evaluation.
