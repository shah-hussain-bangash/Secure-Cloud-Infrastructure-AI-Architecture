# Secure Cloud Infrastructure & AI Architecture

[Dashboard design & verification](docs/design/navy-gold-reference.md) | [Mobile preview](evidence/reference-dashboard-20261230/mobile.png) | [Capability evidence & remaining work](docs/design/capability-evidence.md)

![SecureCloud dashboard: actual local synthetic workspace, desktop Chrome](evidence/reference-dashboard-20261230/desktop.png)

> NAWA database TLS checkpoint (23 December 2026): [actual application connection on native PostgreSQL](docs/operations/nawa-native-database-tls.md) passes verify-full with an explicit lab CA, restricted runtime role and session lifecycle checks. Six identity cases and three restore stages also pass. Inbound/API TLS, real IdP, Azure endpoint and production PKI acceptance remain pending.

> Azure plan intake: [source-bound offline scope review](docs/operations/nawa-plan-intake.md) checks exact capture/artifact/target bindings, six create-only bootstrap scopes and [deterministic role-assignment identities](evidence/nawa-plan-exact-identities-20261224.json). The [bounded capture command](docs/operations/nawa-plan-capture.md) is tested with controlled CLI/compiler fixtures. Actual Azure collection, IAM, owner/cost review and deployment authorization remain pending.

> NAWA worker checkpoint (23 December 2026): [current-source interruption replay](docs/operations/nawa-native-worker-interruption.md) verifies natural lease expiry, the actual replacement worker/parser, consistent originals and one persisted success audit on native PostgreSQL. Historical Linux evidence is preserved; selected-container and cloud acceptance remain pending.

> NAWA recovery checkpoint (23 December 2026): [actual native PostgreSQL restore](docs/operations/nawa-native-postgres-recovery.md) recovers 17 tables and 63 original files, clears four restored sessions under quarantine and verifies fresh sign-in plus persistent new writes. Selected-container, production identity and Azure acceptance remain pending.

> NAWA identity checkpoint (23 December 2026): [six actual callback/logout orderings on native PostgreSQL](docs/operations/nawa-postgres-identity.md) passed with database-observed lock waits, revoked-session removal and preserved unrelated sessions. Controlled issuer only; real IdP/TLS, selected-container integration and cloud acceptance remain pending.

> NAWA database candidate (23 December 2026): [same-engine helper/OS remediation and fresh-volume restore](docs/operations/nawa-database-runtime-refresh.md) pass 17 hosted checks and reduce database blockers **34 -> 0** (one LOW remains). This is a public SQL fixture; integration with the private NAWA workload is pending local Docker recovery. The prior [native API/worker journey](docs/operations/nawa-native-source-alignment.md) passed 22 checks and retains 154 blockers per API/worker. Release and Azure deployment remain blocked.

> Vendor checkpoint (22 December 2026): [fresh OCI-bound source-package review](docs/operations/fresh-oci-vendor-review.md) retrieved 112 vendor-open source/advisory records per profile. The 72 blocking matches span 35 records across ten source packages. A reduced public snapshot supports durable offline replay; no finding or exception was cleared. [Signed APT candidate review](docs/operations/signed-apt-candidate-review.md) found all 23 selected binary packages already at their configured candidates.

> Recorded OS gate (26 December 2026): [fresh scans and vendor/base review](docs/operations/python-base-drift.md) record **53 HIGH and 29 UNKNOWN matches per profile**. All 23 reviewed APT packages match installed versions; the official tag selects the same Linux/amd64 image. Both gates remain blocked. NAWA has a separate exact-image review linked above.

> Native observer platforms (30 December): [30/30 Windows and 30/30 Linux tests](docs/operations/native-readiness-platforms.md) pass on real hosted OS runners, including writer exclusion, killed-process lock release and CLI recovery. Windows ACL isolation, the user PC, full Windows app/container behavior and release/cloud acceptance remain pending.

> Observer restart (30 December): [private target-bound checkpoints](docs/operations/readiness-checkpoints.md) retain active incidents and discard stale recovery streaks. Killed-writer/CLI restart tests and the PostgreSQL reconstruction path pass; 80 image checks, 423 application tests and 686 browser checks pass. This is local state recovery; external incident delivery and release/cloud acceptance remain pending.

> Local alerts (30 December): [finite readiness observer and recovery transitions](docs/operations/local-readiness-alerts.md) pass 77 container checks, including exactly two opened/two resolved incidents across 15 controlled samples. 419 application tests and 686 browser checks pass. This is local observation; notification delivery, durable incident lifecycle and cloud/release acceptance remain pending.

> Request observation (30 December): [server correlation IDs and content-free JSON events](docs/operations/request-observation.md) pass 68 image checks with 30 response/log matches across outage, configuration recovery and fresh-container restore. 411 unit tests and 686 browser checks pass. Logging is opt-in for local Python and enabled by both reference images; external telemetry and release acceptance remain pending.

> Configuration rollback (30 December): [wrong-workspace replacement and verified recovery](docs/operations/postgres-config-rollback.md) pass 57 PostgreSQL image checks, including all nine tables, sequence state, authenticated behavior and subsequent fresh-container restore. This disposable same-image configuration lab does not grant release or cloud acceptance.

> Runtime evidence: [one-artifact legacy CI replay](docs/operations/legacy-container-replay.md) · [verified PostgreSQL image](docs/operations/postgres-container-profile.md) · [fresh-container restore evidence](docs/operations/postgres-image-recovery.md) · [NAWA hosting contract and tested adapters](workloads/nawa/README.md) · [native identity evidence](docs/operations/nawa-native-identity.md) · [compiled Azure definitions](infra/azure/workloads/nawa/README.md) · [read-only Azure preflight](docs/operations/azure-metadata-preflight.md) · [Acceptance backlog](docs/operations/deployment-readiness.md). Actual NAWA overlays pass the separate local rehearsal; their fresh image advisory gates remain blocked. Production identity and cloud deployment acceptance remain pending.

> Historical vendor review (21 December): [Debian triage](docs/100-Debian-Vendor-Status-Triage.md) groups the 71 OS blockers into 35 source/advisory records across nine source packages. All remain vendor-open in the recorded snapshot; the release gate is unchanged.

> Historical OS image review (21 December): [base refresh and unsigned provenance checks](docs/99-Local-Image-Scan-and-Unsigned-Provenance.md) removed 92 reported package/advisory matches. That snapshot recorded 51 high and 20 unknown matches; see [measured evidence](evidence/image-assurance/verification.md).

> Hashed runtime dependencies: [Linux/Python 3.12 lock, offline verification and advisory snapshot](docs/98-Hashed-Runtime-Dependencies-and-Advisory-Review.md).

> Container reproducibility: [verified local image and engineering backlog](docs/97-Container-Packaging-and-Implementation-Backlog.md). See [executed results](evidence/container-verification.md); cloud deployment remains pending.

**SecureCloud AI** — an enterprise architecture reference project demonstrating a local synthetic inventory, evidence management, human-reviewed draft workflow, governance reporting and multi-cloud planning.

> **Scope:** Local portfolio reference, not production security software. Uses generated records and deterministic summaries. No real cloud accounts, LLM inference, external identity-provider sign-in, enterprise acceptance, external administration or compliance certification. Optional local bearer mode enforces API roles and separate-subject review; default fixture mode remains unauthenticated.

[Engineering case study](docs/28-Engineering-Case-Study.md) · [Architecture](docs/03-Enterprise-Solution-Architecture.md) · [Run locally](#run-locally) · [Verification evidence](evidence/README.md) · [Final readiness assessment](docs/37-Phase-14-Integrated-Release-Validation.md) · [CI action revisions](docs/101-CI-Action-Revisions-and-Runtime-Migration.md) · [Azure foundation (local)](infra/azure/README.md)

**Windows local startup:** Double-click [Start-SecureCloud.cmd](Start-SecureCloud.cmd) in the repository to check the existing pinned environment, start on loopback and open the dashboard. Occupied/blocked ports fall back to an available local port. [Instructions and limits](docs/95-Local-Windows-Dashboard-Startup.md). No installation or paid service; optional repository-only helper.

## Recruiter and architecture reviewer start here

**Microsoft Edge replay:** [368/368 keyboard and layout assertions](docs/96-Microsoft-Edge-Keyboard-and-Layout-Replay.md) passed at four CSS widths against the unchanged selected application. Edge and Chrome share Chromium; manual accessibility, device and independent-engine acceptance remain pending.

**Offline cloud snapshot comparison:** [Completeness, freshness and private exports](docs/94-Offline-Cloud-Snapshot-Comparison.md). Import bounded fictional provider snapshots, distinguish complete/partial/stale evidence, inspect known generated resources and export counts without exposing uploaded values or unknown identifiers. No provider connects and no resource deletion is established.

**Local operations dashboard:** [Readiness and bounded API observations](docs/93-Local-Readiness-and-API-Observations.md). Inspect configured-database/reference-version checks and admin-only in-memory route aggregates. Readiness can return 503 while liveness stays available; exports omit request content and raw paths. No hosted monitoring or release approval is established.

**Offline AI response comparison:** [Import, scoring and limits](docs/92-Offline-AI-Response-Evaluation.md). Compare up to four candidate reply sets against six generated evidence-gate cases, inspect missing/errors and declared latency/cost, and export a private aggregate without saving replies. No model executes; real-model acceptance remains open.

**R01–R10 keyboard and async focus:** [Workbench refinement and replay](docs/91-Delivery-Workbench-Keyboard-and-Async-Focus.md). Phase boundaries return focus to the native selector, concise status messages replace full-panel announcements, and pilot completion preserves the user's selected phase and focus. Automated browser keyboard evidence remains separate from human accessibility acceptance.

**R01-R10 delivery and improved dashboard:** [Current workbench](docs/89-R01-R10-Delivery-Workbench.md) and [isolated PostgreSQL lab](docs/90-Isolated-PostgreSQL-Acceptance-Lab.md). Inspect each work package, acceptance requirement, owner and evidence; export a complete handoff or run a disposable generated pilot. Source-bound local proofs verify R01/R04 only. Independent review, real providers/participants, hosted deployment and enterprise release remain pending. The reports below are historical snapshots at their recorded revisions.


**Retry-safe local case creation:** [Receipt behavior, recovery and limits](docs/88-Idempotent-Local-Case-Creation.md). The case form reuses an opaque request key after an uncertain outcome, so an unchanged retry recovers the original case rather than creating a duplicate. Keys are scoped to the authenticated subject; SQLite receipts survive application restarts. Reloaded browser sessions and external operations are outside this guarantee.

**Recorded workflow actions:** [Read-only projection and private page export](docs/87-Local-Workflow-Audit-Projection.md). Filter persisted case/draft/review records, inspect stored-attribution flags and export a clearly bounded page. Notes, draft text, rationale and subject IDs are omitted; this is not an immutable security ledger.

**Local workspace boundary:** [Token claims, persistent database binding and limits](docs/86-Local-Workspace-Token-and-Database-Binding.md). Optional bearer mode requires the configured workspace claim and prevents a bound SQLite database from reopening under another workspace or unbound mode. One workspace per deployment; enterprise tenant lifecycle remains pending.

**Browser-driven keyboard replay:** [Paths, reproduction and limits](docs/85-Browser-Driven-Keyboard-Verification.md). 104/104 automated assertions passed across four CSS widths using browser keyboard input. Manual keyboard, screen-reader and device acceptance remain pending.

**Runtime environment dashboard:** [Comparison, refresh, JSON export and limits](docs/84-Runtime-Environment-Dashboard.md). Inspect installed versus reference versions directly in the Implementation workspace. This read-only panel runs no tests and makes no external calls.

**Free local validation:** [Environment audit and strict replay](docs/83-Free-Local-Validation-and-Environment-Audit.md). Quality reports now compare installed direct dependency versions and Python against the reference environment. Strict mode refuses mismatches before test discovery. Local results remain separate from hosted CI and production acceptance.

**Independent reviewer package:** [Download workflow, scope and limits](docs/82-Independent-Reviewer-Package.md) · [Executed verification](evidence/review-package-verification.md). The dashboard prepares a selected-source ZIP with 148 allowlisted files, exact file checksums and six unassessed review gates. Changed source selections are rejected; bearer mode requires a reviewer/admin role. **252/252 tests passed both locally and after fresh package extraction.** Dependencies are not bundled; independent review and release approval remain pending.


**Accessibility baseline and focus refinement:** [Scope, findings and verification](docs/81-Accessibility-Baseline-and-Focus-Refinement.md). Corrected the shared focus-ring contrast on light and dark surfaces and added an explicit seven-area manual review checklist. **52/52 bounded automated categories passed** across four CSS widths; **239/239 Windows tests passed**. This is custom local checking, not WCAG conformance or screen-reader/device acceptance.


**Local recovery verification:** [Dashboard and execution guide](docs/79-Local-Recovery-Workspace.md) · [Recorded acceptance](evidence/recovery-workspace-verification.md). Disposable SQLite snapshot/restore now compares all seven workflow tables, including authorship and reviewer attribution, plus schema and sequence state. **239/239 Windows tests and all six local quality criteria passed.** The active workspace is opened read-only. PostgreSQL recovery, retained operational backups and production acceptance remain pending.


**Disconnected implementation workspace:** [Local capabilities, configuration and limits](docs/78-Disconnected-Implementation-and-Local-Acceptance.md) · [Executed acceptance](evidence/disconnected-implementation-verification.md). Optional local bearer access, server-side roles, persistent author/reviewer attribution, database abstraction with an unverified PostgreSQL adapter, and private dashboard CSV analysis are implemented. **229/229 Windows tests and all six local quality criteria passed.** Sampled fixture and bearer browser suites passed at four CSS widths; integrations remain disconnected. No SSO, PostgreSQL runtime, external provider or enterprise acceptance is claimed.


**Overall development roadmap and dashboard UX:** [30-phase view and verification](docs/77-Development-Roadmap-and-Dashboard-UX.md) · [Recorded results](evidence/development-roadmap-verification.md). The dashboard now presents 20 documented local milestones and 10 remaining work packages, with search, status filters, dependencies, completion criteria, evidence links and full JSON export. Includes responsive summary cards and quick destinations. **211/211 Windows tests passed at the roadmap revision; the subsequent disconnected implementation passed 229/229.** Remaining work retains its pending status; this does not complete enterprise implementation or authorize release.

**Workspace navigation search:** [Module search and keyboard workflow](docs/76-Workspace-Navigation-Search.md). **211/211 local Linux tests** at the prior revision; **239/239 Windows tests** after the recovery update, with 30-module mock DOM checks. The current dedicated navigation browser replay passed 188/188 automated checks, including all 30 destinations across four measured CSS widths. [Recorded navigation acceptance](docs/80-Navigation-Browser-Acceptance.md). Manual keyboard, screen-reader and physical-device acceptance remain pending.

**Offline evaluation analysis:** [Analyzer and verification](docs/75-Offline-Evaluation-Analysis-and-Reporting.md) · [Generated-data regression tests](tests/test_evaluation_analysis.py). **207/207 local Linux and Windows tests** including 12 new offline analyzer tests; [Windows verification](evidence/evaluation-analysis-windows-verification.md). Existing browser and API evidence remains historical. No volunteer observations or business results yet.

**Evaluation facilitator pack:** [Ready-to-run fictional study materials](docs/74-Facilitator-and-Evaluation-Session-Pack.md) · [Participant task cards](docs/evaluation/participant-task-cards.md) · [Reference tables](docs/evaluation/fictional-reference-tables.md). Four tasks, 50 catalog rows and a blank capture template; [6/6 local report dry-run checks](evidence/evaluation-task-report-dry-run.md) passed. No participant sessions or observations yet.

**Independent review and evidence preparation:** [Reviewer checklist and consented fictional-task study protocol](docs/73-Independent-Review-and-Real-World-Evidence-Preparation.md) · [Blank observation template](docs/architecture/evaluation-observation-template.csv) · [Independent review issue #1](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/issues/1). Reviewer appointment, consent and actual observations are pending; no new runtime or business results claimed.

**[Latest enterprise architecture portfolio and demo guide](docs/72-Enterprise-Architecture-Portfolio-Consolidation.md)** · [27-requirement capability and evidence reconciliation](evidence/enterprise-portfolio-consolidation-2026-12-19.json)

The consolidated guide covers 11 domains, a seven-minute demonstration, role competency mapping and six review gates. Consolidation snapshot recorded **195/195 Linux and Windows tests; 25/25 local report GETs; 48/48 sampled Edge checks**; the subsequent offline analyzer release passed 207/207 on Linux and Windows. The document-only update reconciled 39 selected source artifacts and passed 10/10 consistency checks. Independent review, hosted CI, enterprise evaluation and production approval are not established.

## Current enterprise portfolio overview

**11 conceptual domains · 27 architecture requirements · 211/211 latest local Linux tests; 207/207 Windows tests at the prior revision.** The earlier consolidated release verified 20 local GET report requests and 163/163 tests. Previous FinOps release: [158/158 owner-reported Windows tests](evidence/finops-windows-verification.md). The consolidated overview links existing service, GRC, cloud, AI, data and executive views without adding external integration. [Guided recruiter demonstration and capability matrix](docs/58-Consolidated-Architecture-Portfolio-and-Demo.md) · [Current verification](evidence/portfolio-consolidation-verification.md). Sampled browser verification is documented below; comprehensive acceptance and production approval remain pending.

### Current visual portfolio — 18 December 2026

[SecureCloud-AI-Enterprise-Portfolio-2026-12-18.pdf](docs/SecureCloud-AI-Enterprise-Portfolio-2026-12-18.pdf) · [Desktop visual verification and diagnostic narrow captures](evidence/current-visual-verification.md) · [Role competency mapping](docs/59-Current-Visual-Verification-and-Portfolio.md) · [163/163 owner-reported Windows tests](evidence/portfolio-consolidation-windows-verification.md).

![Current SecureCloud AI overview, actual Windows Edge capture with generated records](evidence/screenshots/current/overview-desktop.jpg)

![Current SecureCloud AI visual demo sign-in, actual Windows Edge capture](evidence/screenshots/current/signin-desktop.jpg)

Both historical desktop captures show populated content. Earlier narrow command-line captures clipped; the later measured CSS viewport results below show no observed horizontal document overflow. Physical-device, comprehensive interaction, accessibility and production acceptance remain pending.

### Responsive UI/UX refinement

Tablet navigation now collapses at 850 CSS pixels; small-screen sign-in, card spacing, touch targets, flexible form controls and table containment are refined. **167/167 local Python tests passed** (including four static/runner contracts). [Responsive design and measured browser runner](docs/60-Responsive-UI-UX-Verification.md). **167/167 Windows tests passed** and **8/8 measured Edge frame checks passed** at 320, 390, 768 and 1440 CSS pixels. [Responsive screenshots](evidence/screenshots/README.md#responsive-uiux-refinement) · [Measured results](evidence/responsive-frame-results.json) · [Verification scope](evidence/responsive-ui-verification.md). These are desktop-browser CSS viewports, not physical-device or full accessibility acceptance.

### Enterprise architecture acceptance and governance

[Current review handoff](docs/61-Enterprise-Architecture-Acceptance-and-Governance.md) · [27-item machine-readable acceptance register](docs/architecture/current-acceptance-register.json) · [Reference audit](evidence/current-acceptance-reference-audit.json). All 27 requirement IDs and 20 selected evidence/governance references reconciled at the pinned revision. Independent review remains pending, with 11 requirements proposed and all independent outcomes unassessed. Enterprise evaluation has not started; production release is not approved. [Open reviewer appointment issue #1](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/issues/1).

### Architecture acceptance assessment dashboard

A read-only local assessment workspace shows six decision gates, four summary cards, 27 requirement rows with proposed owners, combined filters, search and JSON export. The report validates the pinned register against the canonical architecture catalog; all independent outcomes remain unassessed. **175/175 Linux tests; 21/21 local report GETs.** [Dashboard design](docs/62-Enterprise-Architecture-Assessment-Dashboard.md) · [Verification](evidence/architecture-assessment-verification.md) · [Recorded results](evidence/architecture-assessment-results.json). The later navigation-focus fix and sampled browser acceptance passed 176/176 Linux and Windows tests and 36/36 programmatic Edge checks across three measured frames. [Executive report and actual screenshots](docs/63-Assessment-Browser-Acceptance-and-Executive-Reporting.md) · [Full browser evidence](evidence/assessment-browser-verification.md). No independent, physical-device or production acceptance.

### Enterprise solution architecture delivery package

[Consolidated high/low-level reference](docs/64-Enterprise-Solution-Architecture-Delivery-Package.md) · [12 ADR reconciliation and technology selection](docs/65-Architecture-Decision-and-Technology-Selection.md) · [Six-gate implementation review roadmap and cost assumptions](docs/66-Delivery-Roadmap-and-Cost-Assumptions.md) · [Executive stakeholder briefing](docs/67-Executive-Stakeholder-Briefing.md). All 27 requirement IDs mapped exactly once and 18 source files verified. This is document-only planning; illustrative review effort and fictional cloud costs are not actual budgets. No new runtime checks, independent approval or production authorization.

### Enterprise delivery management dashboard

The read-only local delivery plan reconciles the six review gates, 27 requirements, 11 proposed items, 28–52 illustrative person-days and AED 750 / 770 fictional monthly cost / envelope. Includes proposed workstream owners, review ordering, exit artifacts, search and JSON export. **180/180 Linux tests and 22/22 in-process GET reports passed.** [Delivery dashboard](docs/68-Enterprise-Delivery-Management-Dashboard.md) · [Verification](evidence/delivery-dashboard-verification.md). Owner-reported Windows replay: 180/180 tests passed, successful local server startup. **48/48 sampled Windows Edge checks (4/4 measured CSS frames) passed.** [Browser evidence and screenshots](evidence/delivery-browser-verification.md). No independent review, real-device acceptance, approved budget or production release.

### Enterprise architecture business value & executive decisions

Five business objectives, proposed KPI targets, measurement plans, review owners, requirement/gate references and fictional risk associations. Three one-year examples reconcile executive workstream costs with separately invented operating costs and gross benefits to show TCO, net value and simple ROI arithmetic. **185/185 Linux tests and 23/23 in-process report GETs passed.** [Dashboard documentation](docs/69-Enterprise-Business-Value-and-Executive-Decisions.md) · [Local evidence](evidence/business-value-verification.md). No actual performance measurements, approved service levels, investment recommendations or budget authorization; Owner-reported Windows replay passed 185/185 tests and local server startup; **48/48 sampled Windows Edge checks across four measured CSS views passed.** [Browser evidence and screenshots](evidence/business-value-browser-verification.md). Physical-device and independent acceptance remain pending.

### Enterprise architecture service performance & operational excellence

Four fictional catalog services reconcile illustrative availability, demand/capacity ratios, acknowledgement examples and recovery tabletop references. Unknown inputs remain unknown; proposed improvements and exact threshold comparisons are read-only. **190/190 Linux tests and 24/24 in-process GET reports passed.** [Dashboard documentation](docs/70-Service-Performance-and-Operational-Excellence.md) · [Verification](evidence/service-performance-verification.md). No actual service measurements, SLA compliance, live monitoring or authorized changes. Owner-reported Windows replay passed 190/190 tests and local server startup. **48/48 sampled Windows Edge checks across four measured CSS views passed.** [Browser evidence and captures](evidence/service-performance-browser-verification.md). Physical-device testing and independent acceptance remain pending.

### Enterprise architecture standards & technology lifecycle

Seven hypothetical internal technology review proposals linked to documented ADRs, requirements and review gates; includes lifecycle filtering, proposed debt impact/effort, exception requests and local JSON export. **195/195 Linux tests and 25/25 in-process GET reports passed.** [Dashboard documentation](docs/71-Enterprise-Technology-Standards-and-Lifecycle.md) · [Verification](evidence/technology-standards-verification.md). Windows replay passed 195/195; **48/48 sampled Windows Edge checks across four measured CSS views passed.** [Browser evidence and captures](evidence/technology-standards-browser-verification.md). Physical-device and independent review remain pending. No actual vendor lifecycle data, certification, exception approval or modernization authorization.

## Historical local portfolio handover (Phase 20)

**20-phase local portfolio roadmap documented. 86/86 tests on each of Linux and Windows, 16/16 integrated checks, 58/58 fixed generated scenarios, 6/6 local quality criteria, 720 sequential API samples across the two environments, 18 sampled browser checks across two verified suites and nine actual screenshots.** Hosted CI is blocked: GitHub reports that the job did not start due to an account payment or spending-limit condition. Production release is not approved.

[Final enterprise portfolio handover](docs/43-Phase-20-Enterprise-Portfolio-Handover.md) · [Recruiter and interview case study](docs/44-Interview-Architecture-Case-Study.md) · [Target-role evidence map](docs/44-Interview-Architecture-Case-Study.md#target-role-competency-and-evidence-map) · [Confirmed hosted CI diagnosis](evidence/phase20-hosted-ci-diagnosis.md)

### Recruiter-ready PDF

[SecureCloud-AI-Enterprise-Architecture-Portfolio.pdf](docs/SecureCloud-AI-Enterprise-Architecture-Portfolio.pdf) — four-page portfolio brief with actual screenshots, architecture view, tested results and release limitations. This supplements the 20-phase local roadmap without claiming additional implementation or production readiness.

### Independent architecture review preparation

[Review package](docs/45-Independent-Architecture-Review-Package.md) · [Reviewer record template](docs/46-Independent-Architecture-Review-Record.md) · [Saved-evidence consistency check](evidence/portfolio-review-consistency.md). **17/17 stored-evidence consistency checks passed**; independent review itself remains pending. [Review acceptance task #1](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/issues/1) is open and awaiting reviewer appointment. The check reconciles prior records and PNG headers, not new application or production tests.

### Synthetic governance workload rehearsal

A bounded sequential local rehearsal processed 30 fictional cases, 36 draft revisions and 21 illustrative case decisions. **9/9 reconciliation checks passed**, including aggregate text exclusion and disposable database reopen. [Workload report](docs/47-Synthetic-Governance-Workload-Pilot.md) · [Raw results](evidence/governance-workload-rehearsal.json). No company pilot, actual business outcomes or production capacity is claimed.

### Latest end-user computing usability enhancement

Compact mobile navigation, synchronized expanded state, keyboard Escape and destination focus. **89/89 Python tests and 6/6 local quality criteria passed** in Linux. [Implementation](docs/48-End-User-Computing-Usability.md) · [Verification](evidence/euc-usability-verification.md). **8/8 sampled Windows Edge keyboard and responsive interaction checks passed.** [Mobile navigation screenshot](evidence/euc-mobile-navigation.png) · [Browser results](evidence/euc-usability-browser-results.json). Earlier Phase 19 results and the recruiter PDF describe their historical 86-test snapshot.

### Physical security and EUC service lifecycle rehearsal

A standalone offline fictional lifecycle report separates source freshness, availability and retirement from declared evidence status. Ten generated records, six suggested owner reviews, **13/13 new unit tests; 102/102 total local tests passed**. [Design and verification](docs/49-Physical-Security-EUC-Service-Lifecycle.md) · [Raw report](evidence/service-lifecycle-rehearsal.json). No API change, live connection, service monitoring or production acceptance.

### Enterprise service lifecycle dashboard

The existing lifecycle rehearsal is now visible in the local workspace through a new read-only `GET /api/service-lifecycle` report. Five facilities and five EUC records, five freshness categories, and six suggested owner reviews; **108/108 local Python tests passed**, including six new API and static UI contracts. [Dashboard design](docs/50-Enterprise-Service-Lifecycle-Dashboard.md) · [Verification](evidence/service-lifecycle-dashboard-verification.md). No new browser or hosted CI verification; no live monitoring or production approval.

### Business continuity and enterprise experience

A fictional continuity planning workspace adds four service impact profiles, dependency review, RTO/RPO targets, stated backup evidence and invented tabletop outcomes. Refined typography, responsive enterprise design, two original generated local WebP images and a dedicated [demo sign-in](securecloud/static/signin.html) are included. **115/115 local Python tests passed**; Node syntax and mock DOM sign-in checks passed. Previous lifecycle release: owner-reported 108/108 Windows tests. [Design and demo credentials](docs/51-Business-Continuity-and-Enterprise-Experience.md) · [Verification](evidence/continuity-enterprise-experience-verification.md). No real authentication, browser acceptance, actual recovery or production approval.

**Windows compatibility follow-up:** owner reported one WebP Content-Type failure on the prior release. Explicit media types and a regression check were added; **116/116 local Linux tests pass**. [Compatibility evidence](evidence/continuity-webp-compatibility.md). Windows retest pending.

### Enterprise governance, risk and compliance dashboard

Executive view of eight fictional risks, a 25-cell illustrative heatmap, eight internal control links and 17 architecture requirement references. **124/124 local Python tests passed**, including eight new GRC checks. [Design and scope](docs/52-Enterprise-Governance-Risk-and-Compliance.md) · [Verification](evidence/grc-dashboard-verification.md). Prior WebP release: [116/116 owner-reported Windows tests](evidence/continuity-webp-windows-verification.md). This is internal traceability, not a real risk assessment, external-standard compliance mapping or production approval.

### Enterprise architecture map

A conceptual responsibility map groups 11 domains and all 27 architecture requirements into three layers, with selectable evidence detail and related-workspace navigation. **129/129 local Python tests passed**; mock DOM selection and refresh checks passed. [Architecture map design](docs/53-Enterprise-Architecture-Map.md) · [Verification](evidence/architecture-map-verification.md). Prior GRC release: [124/124 owner-reported Windows tests](evidence/grc-windows-verification.md). The map is not actual network connectivity, deployment or production assurance.

### Executive architecture planning dashboard

Five proposed workstreams in three planning windows, three overlapping fictional cost scenarios and preserved requirement/gate evidence links. **136/136 local Python tests passed**. [Executive planning design](docs/54-Executive-Architecture-Planning.md) · [Verification](evidence/executive-planning-verification.md). Prior architecture map release: [129/129 owner-reported Windows tests](evidence/architecture-map-windows-verification.md). Invented amounts are not quotes, benefits, budget or release approval.

### Enterprise service management dashboard

Four fictional service catalog entries, six illustrative acknowledgement/review records, three unapproved change packages and preserved continuity ownership and architecture gate references. **143/143 local Python tests passed**. [Service management design](docs/55-Enterprise-Service-Management.md) · [Verification](evidence/itsm-dashboard-verification.md). Prior executive release: [136/136 owner-reported Windows tests](evidence/executive-planning-windows-verification.md). No live ticketing, measured SLA, incident response or change authorization.

### Enterprise data governance and AI assurance

Five fictional catalog entries, illustrative sample-quality checks, four retention proposals, five conceptual lineage associations and the existing 16/16 deterministic AI contract checks. **151/151 local Python tests passed**. [Data governance design](docs/56-Enterprise-Data-Governance-and-AI-Assurance.md) · [Verification](evidence/data-governance-verification.md). Prior ITSM release: [143/143 owner-reported Windows tests](evidence/itsm-windows-verification.md). No real data profiling, retention enforcement, lineage discovery or trained-model quality claim.

### Enterprise FinOps and cloud cost governance

Provider budget comparisons and owner allocations reconcile the six original fictional cloud resources, with invented utilization review examples and explicit unknown outcomes. **158/158 local Python tests passed**. [FinOps design](docs/57-Enterprise-FinOps-and-Cloud-Cost-Governance.md) · [Verification](evidence/finops-verification.md). Previous data governance release: [151/151 owner-reported Windows tests](evidence/data-governance-windows-verification.md). No actual bills, measured utilization, optimization, savings or budget authorization.

### Consolidated architecture portfolio

The updated overview provides eight source-derived metrics, grouped capability links and a four-step guided demonstration. [Recruiter walkthrough](docs/58-Consolidated-Architecture-Portfolio-and-Demo.md) · [Verification](evidence/portfolio-consolidation-verification.md). No new endpoints, external data or operations.

## Historical local reference validation (Phase 14)

**14/14 reference milestones documented** · **71/71 automated tests** · **16/16 integrated checks** · **58/58 fixed scenarios** · **330 local API samples**. All eleven API payloads matched after disposable recovery. Production release is not approved. Phase 16 extends this evidence with **12/12 sampled real-browser checks passed**; external integrations and comprehensive acceptance remain outstanding.

[Final architecture handoff](docs/38-Portfolio-Architecture-Handoff.md) · [Integrated verification](evidence/phase14-local-verification.md) · [Raw Linux release results](evidence/phase14-release-results.json) · [Windows owner-reported verification](evidence/phase14-windows-verification.md)

## Quality assurance and release governance (Phase 19)

**86/86 automated tests, 16/16 integrated checks, 58/58 fixed scenarios, 360 sequential local API samples across 12 endpoints and 6/6 local quality criteria passed.** All 12 read API payloads matched after disposable SQLite recovery. Both Linux and Windows local gates passed with 360 samples per platform. The initial hosted CI run lacked diagnostics. Phase 20 confirmed a billing/spending-limit blocker in the second run's GitHub UI; hosted acceptance remains open. Production release remains not approved.

[Quality gate documentation](docs/42-Phase-19-Quality-Assurance-and-Release-Governance.md) · [Raw results](evidence/phase19-quality-results.json) · [Executed local evidence](evidence/phase19-local-verification.md) · [Windows raw results](evidence/phase19-windows-quality-results.json) · [Hosted CI status](evidence/phase19-hosted-ci-status.md) · [CI workflow](.github/workflows/phase19-reference-quality.yml)

## Architecture governance dashboard (Phase 18)

**80/80 Python tests passed; 6/6 sampled Phase 18 Edge checks passed**. The new read-only dashboard shows 27 requirements across 11 architecture domains, proposed owners, 9 local-verified / 7 rehearsal-only / 11 proposed evidence statuses, six delivery gates and a complete fixed-register JSON export. Production release remains not approved. [Implementation](docs/41-Phase-18-Architecture-Governance-Dashboard.md) · [Verification](evidence/phase18-local-verification.md) · [Actual architecture dashboard screenshot](evidence/screenshots/09-architecture-governance.png).

## Enterprise architecture portfolio (Phase 17)

[Architecture review package](docs/40-Phase-17-Enterprise-Architecture-Portfolio.md) · [Enterprise and domain views](docs/architecture/enterprise-views.md) · [27 requirements and evidence links](docs/architecture/requirements-traceability.md) · [Technology decisions](docs/architecture/technology-decisions.md) · [Delivery gates and operating model](docs/architecture/delivery-operating-model.md)

Four conceptual architecture views, eight architecture decisions and a requirements matrix distinguish locally verified behavior, synthetic rehearsals and proposed enterprise capabilities. This documentation-only milestone does not add production integrations or acceptance.

## Actual application screenshots

![Actual Windows screenshot of the populated synthetic SecureCloud AI overview](evidence/screenshots/01-overview.png)

Actual browser rendering of the isolated synthetic workspace, not live infrastructure. Eight inspected Windows browser screenshots now cover desktop and mobile views. A sampled Edge browser rehearsal passed all 12 interaction checks.

[Full screenshot gallery (8 views)](evidence/screenshots/README.md) · [Browser verification](evidence/browser-acceptance-verification.md) · [Raw browser results](evidence/browser-acceptance-results.json) · [Five-minute recruiter demonstration](docs/39-Recruiter-Demo-and-Visual-Evidence.md)

## Why this project exists

Enterprise security, cloud, endpoint and facility teams often hold evidence separately. This reference project demonstrates a coherent workflow for reviewing authorized metadata, preserving decisions and reporting limitations without turning an AI system into an infrastructure administrator.

## Implemented local workflow

```mermaid
flowchart LR
  F[Generated asset and event fixtures] --> V[Validation and inventory]
  V --> C[Local analyst case]
  C --> D[Deterministic evidence draft]
  D --> R[Illustrative revision-bound review]
  R --> H[SQLite history]
  H --> E[Aggregate report]
  P[Generated cloud planning data] --> E
```

| Capability | Current evidence |
|---|---|
| Enterprise dashboard | Responsive grouped navigation, API-backed intake chart, case queue, explicit empty/error states |
| Infrastructure inventory | Generated cloud, device and facility metadata |
| Case management | Persistent local notes and illustrative case decisions |
| Governed response boundary | Structured mock provider, evidence gate, abstention and policy trace; no trained-model inference |
| Evidence assistant | Deterministic source-backed summaries and abstention |
| Identity policy rehearsal | Four generated role categories and 18 deterministic least-privilege scenarios; non-enforcing |
| Governance | Draft revisions, superseded draft rejection, decision history, design control register |
| Cloud connector contract | Three fictional providers, normalized metadata, freshness and reconciliation; no live cloud accounts |
| Multi-cloud planning | Six fictional resource records and illustrative budget arithmetic |
| Reporting | Aggregate export excluding free-text notes and rationale |
| Database target architecture | Portable constrained relational schema and disposable migration rehearsal; PostgreSQL runtime pending |
| Recovery | Disposable snapshot restored and case/draft/report records matched |

## Historical measured verification (Phase 7 baseline)

| Evidence | Linux lab | Windows owner-reported run |
|---|---:|---:|
| Automated tests | 27/27 | 27/27 |
| Deterministic contract scenarios | 10/10 | 10/10 |
| In-process API samples | 210 | 210 |
| Highest measured endpoint p95 | 2.404 ms | 1.693 ms |
| Restore and comparison | 10.455 ms | 23.192 ms |
| Snapshot record equality | Matched | Matched |

Phase 9 adds 4 dashboard markup/API contracts: **31/31 automated Python tests passed** in the Linux lab. Browser interaction and visual verification were pending at that milestone; see the later Phase 16 evidence above. [Phase 9 verification](evidence/phase9-local-verification.md) · [Windows owner report](evidence/phase9-windows-verification.md).

Phase 10 adds 8 identity-policy tests: **39/39 automated Python tests passed**, plus **18/18 fixed policy scenarios matched** (8 illustrative allow, 10 deny). This does not implement authentication or enforce endpoint authorization. [Phase 10 evidence](evidence/phase10-local-verification.md).

Phase 11 adds 9 database contract tests: **48/48 tests passed**. Four tables and 14 fictional records migrated and restored with 6/6 checks passed. PostgreSQL runtime has not been verified; the app remains SQLite. [Phase 11 evidence](evidence/phase11-local-verification.md).

Phase 12 adds 10 governed response contract tests: **58/58 tests passed**, with **16/16 fixed mock-provider scenarios matched** (3 admitted, 13 abstentions). No live model inference or operational action. [Phase 12 evidence](evidence/phase12-local-verification.md).

Phase 13 adds 10 connector contract tests: **68/68 tests passed** and **14/14 fixed connector scenarios matched** (3 admitted fictional batches, 6 records). No live cloud connections. [Phase 13 evidence](evidence/phase13-local-verification.md).

Phase 14: **71/71 tests, 16/16 integrated checks, 58/58 fixed scenarios**. 330 sequential in-process samples on 11 GET APIs; highest endpoint p95 3.634 ms. Synthetic restore and comparison 21.062 ms, all payloads matched. The owner also reported 71/71 Windows tests passed, 16/16 integrated checks, 58/58 fixed scenarios and 330 samples with highest endpoint p95 2.444 ms; restored payloads matched. [Final verification](evidence/phase14-local-verification.md).

These are sequential in-process timings using tiny synthetic data, not network/load or production performance. Windows evidence is transcribed from the owner's supplied terminal output. [Linux results](evidence/phase7-local-verification.md) · [Windows results](evidence/phase7-windows-verification.md).

## Run locally

Python 3.12 is required. Clone this repository. Private NAWA access is required only for its separate application rehearsals. Windows PowerShell inside the repository:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn securecloud.app:create_app --factory --host 127.0.0.1 --port 8918
```

Open http://127.0.0.1:8918/. Keep the server local; do not publish or forward the unauthenticated demo. Use fictional notes only. Stop with Ctrl+C. [Local runbook](docs/29-Local-Deployment-Runbook.md).

## Reproduce evidence

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m scripts.verify_local
.\.venv\Scripts\python.exe -m scripts.rehearse_database
.\.venv\Scripts\python.exe -m scripts.verify_release
```

The measurement runner uses a temporary synthetic database and does not touch your existing workspace.

## Technology and engineering trade-offs

FastAPI, Pydantic, SQLite and responsive HTML/CSS/JavaScript. Next.js and OIDC integration remain future work. The new PostgreSQL adapter is implemented but has not been validated against a PostgreSQL engine; SQLite remains the default. Deterministic summaries were selected to establish a reproducible contract before evaluating an approved model. The Docker definition has not been executed in this evidence package. Hosted CI is configured but the second quality job did not start because of an account billing/spending-limit condition.

## Architecture and delivery portfolio

- [19-page project blueprint](docs/Secure-Cloud-Infrastructure-AI-Architecture-Project-Blueprint.pdf)
- [Foundation and detailed engineering documentation](docs/README.md)
- [Local source code](securecloud/)
- [Automated tests](tests/)
- [Engineering case study](docs/28-Engineering-Case-Study.md)
- [Local deployment runbook](docs/29-Local-Deployment-Runbook.md)
- [Production readiness and gaps (Phase 8 baseline)](docs/30-Production-Readiness-Assessment.md)
- [Final release-readiness assessment](docs/37-Phase-14-Integrated-Release-Validation.md)
- [Portfolio architecture handoff](docs/38-Portfolio-Architecture-Handoff.md)
- [Local release notes](docs/31-Local-Release-Notes.md)
- [Evidence index](evidence/README.md)

## Delivery milestones

| Phase | Result | Link |
|---|---|---|
| 1 | 12 proposed foundation documents | [Index](docs/README.md) |
| 2 | 10 detailed designs plus static concept and fixture | [Index](docs/README.md#phase-2--detailed-engineering-design) |
| 3 | Local software foundation | [Implementation](docs/23-Phase-3-Implementation.md) |
| 4 | Core workspace | [Implementation](docs/24-Phase-4-Core-Application.md) |
| 5 | Deterministic assistant and review history | [Implementation](docs/25-Phase-5-Assistant-Governance.md) |
| 6 | Synthetic multi-cloud planning | [Implementation](docs/26-Phase-6-Multi-Cloud-Planning.md) |
| 7 | Measured local quality and recovery | [Evaluation](docs/27-Phase-7-Testing-Evaluation.md) |
| 8 | Release documentation and portfolio evidence | [Case study](docs/28-Engineering-Case-Study.md) |
| 9 | Enterprise dashboard and workflow usability | [Dashboard design & acceptance](docs/32-Phase-9-Enterprise-Dashboard.md) |
| 10 | Identity access architecture and policy rehearsal | [Identity architecture](docs/33-Phase-10-Identity-Access-Architecture.md) |
| 11 | Enterprise database architecture and portable migration rehearsal | [Database architecture](docs/34-Phase-11-Enterprise-Database-Architecture.md) |
| 12 | Governed AI integration reference and contract evaluation | [Governed AI architecture](docs/35-Phase-12-Governed-AI-Integration.md) |
| 13 | Multi-cloud integration architecture and connector contract | [Connector architecture](docs/36-Phase-13-Multi-Cloud-Integration-Architecture.md) |
| 14 | Integrated local validation and release-readiness assessment | [Final validation](docs/37-Phase-14-Integrated-Release-Validation.md) |
| 15 | Actual Windows overview screenshot and recruiter walkthrough | [Walkthrough](docs/39-Recruiter-Demo-and-Visual-Evidence.md) |
| 16 | Sampled browser interaction acceptance and screenshot gallery | [Browser results](evidence/browser-acceptance-verification.md) |
| 17 | Enterprise architect review package and traceability | [Architecture portfolio](docs/40-Phase-17-Enterprise-Architecture-Portfolio.md) |
| 18 | Read-only architecture governance register and dashboard | [Implementation](docs/41-Phase-18-Architecture-Governance-Dashboard.md) |
| 19 | Repeatable local quality gate and CI workflow | [Quality governance](docs/42-Phase-19-Quality-Assurance-and-Release-Governance.md) |
| 20 | Final local portfolio handover and confirmed hosted CI blocker | [Handover](docs/43-Phase-20-Enterprise-Portfolio-Handover.md) |

## Related portfolio foundations

The following projects inform the design; actual integrations have not been established.
- [NEXUS AI Control](https://github.com/shah-hussain-bangash/nexus-ai-control)
- [NAWA Document Intelligence portfolio](https://github.com/shah-hussain-bangash/nawa-document-intelligence-portfolio)
- [Private GPU Inference Platform](https://github.com/shah-hussain-bangash/private-gpu-inference-platform)
- [AI Security & Governance](https://github.com/shah-hussain-bangash/ai-security-governance)

## Production acceptance backlog

The current dashboard's **Implementation -> Capability evidence & remaining work** view separates recorded local verification, simulations, the failed OS release gate and pending cloud acceptance. Each entry includes revision-bound evidence, a limitation and a next step. It is an author-maintained snapshot; refreshing it does not run tests or query GitHub/Azure. See [the evidence register contract](docs/design/capability-evidence.md) and [deployment acceptance backlog](docs/operations/deployment-readiness.md).

Earlier phase reports describe their recorded revisions. PostgreSQL and broader browser labs have since been exercised; their passing lab evidence does not establish cloud recovery, identity lifecycle or production acceptance. Independent review, real provider/model evaluation and authorized Azure deployment remain pending. The OS release gate remains blocked.
