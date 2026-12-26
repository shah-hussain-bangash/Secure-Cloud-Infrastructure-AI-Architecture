# Deployment readiness and next acceptance

26 December checkpoint: [fresh revision-bound results](../../evidence/runtime-vendor-recheck-20261226.json)
record 53 HIGH and 29 UNKNOWN blocking matches per runtime profile (82 total),
132 open vendor source/advisory groups and all 23 reviewed APT binaries at the same
installed/candidate version. Both OS gates remain red. The [official Python base
observer](python-base-drift.md) passed nine hosted tests and a real registry check:
the tag index changed but the selected Linux/amd64 manifest did not. No image pin,
package, policy exception or deployment approval changed. Earlier dated receipts
below retain their own revisions; the private NAWA images were not rescanned.

Database TLS checkpoint (23 December): [actual native NAWA transport](nawa-native-database-tls.md) verifies libpq verify-full, explicit lab CA, application-observed TLS, restricted DML permissions and session removal/fresh login. Six identity cases and three restore stages also pass at the recorded verifier revision. Inbound/API TLS, external issuer, Azure endpoint, certificate lifecycle and selected-container acceptance remain pending.

Azure intake checkpoint (23 December): [offline bootstrap scope intake](nawa-plan-intake.md) binds captures to clean source, exact artifact bytes and target metadata, and checks the six create-only bootstrap scopes. Synthetic checks pass; no live provider capture or approval is claimed. Diagnostics, partial/unknown results and mutable scope changes block intake; all external ownership, cost, image and human gates remain pending.

Worker checkpoint (23 December): [current-source native interruption replay](nawa-native-worker-interruption.md) preserves the earlier Linux/PostgreSQL proof at 6ab697b and separately verifies the current worker/schema on owned Windows/PG18 resources. Current replay passes with 301.156s crash-to-ready under the unchanged five-minute lease; source-pinned actual replacement/parser, persisted data and cleanup evidence remain distinct from selected-container or cloud acceptance. Fresh read-only preflight passes scratch checks and times out Docker version at ten seconds; no current internal-storage diagnosis or service control is claimed.

Recovery checkpoint (23 December): [actual native NAWA PostgreSQL restore](nawa-native-postgres-recovery.md) removes the generated source database/originals, restores into empty targets, compares 17 tables and 63 files, enforces quarantine, clears four restored sessions and verifies authenticated reports/new writes. This is same-host PG18.6 with synthetic demo authentication, not selected-container PG17.12 or cloud recovery.

Identity checkpoint (23 December): [native PostgreSQL ordering](nawa-postgres-identity.md) passes six actual private NAWA cases on clean source, with database-observed lock waits, DML-role checks and owned-cluster removal. Application code and locks are unchanged. This verifies native PG18 behavior with a controlled issuer, not the PG17.12 image, real IdP/TLS or deployment.

NAWA checkpoint (23 December): [database helper/OS candidate](nawa-database-runtime-refresh.md) passes 17 hosted checks and reduces the same-DB baseline's 34 blockers to zero (one LOW). Source-volume deletion, empty-target restore, table/sequence parity, restricted SQL roles, new writes and restart are verified in a public fixture. The actual private NAWA candidate/restore path is implemented but unverified; the local Docker filesystem failed read-only. API/worker retain 154 blockers each in the prior complete workload receipt, and global release/cloud gates remain pending.

Legacy CI checkpoint: [one-artifact hosted replay](legacy-container-replay.md) at `5d7935d` passed nine binding/cleanup tests, 392 in-image application tests, six local-reference criteria and 14 runtime/lifecycle checks plus aggregate. Runtime/provenance/scan identities matched; owned resources were removed. Execution completed; the OS policy still rejects 72 matches and no release approval is claimed.

Candidate checkpoint: [signed APT availability review](signed-apt-candidate-review.md) passed 12 candidate tests plus live index/version checks for both profiles at `c31f6a0`. All 23 selected binary packages matched their candidates; no newer candidate or live dependency simulation was observed. Installed status remained unchanged; no remediation or release approval is claimed.

Vendor checkpoint: [fresh OCI/vendor review](fresh-oci-vendor-review.md) passed 27 vendor/intake/lifecycle/schema tests per profile, collected exact dpkg source versions and replayed the normalized snapshots. All 112 source/advisory records per profile are open in the retrieved snapshot; 72 blockers map to 35 records across ten sources. PR #18 now checks supported signed APT candidates/version ordering; all 23 selected packages matched their candidates. No remediation or exception is claimed.

Release checkpoint: [profile-specific hosted OS gates](runtime-profile-os-gates.md) passed 18 assurance tests per profile and completed both fresh scans at revision `3968044`. Each scan recorded 53 HIGH / 19 UNKNOWN blocking matches; OS gates remain red. Current vendor/fix review and accountable release review are pending.

Recovery checkpoint: [fresh-container PostgreSQL image restore](postgres-image-recovery.md) passes 37 hosted image checks with nine-table/audit/receipt parity and new writes. This is a quiesced synthetic logical restore; off-host durable backup and cloud recovery remain pending.

Metadata checkpoint: [read-only Azure preflight](azure-metadata-preflight.md) passes 16 hosted offline tests. Live targets/ownership and actual Azure transport remain unverified; the tool never grants deployment approval.

Azure configuration checkpoint: [compiled workload definitions and static acceptance](../../infra/azure/workloads/nawa/README.md).
Contract v2 fixes provider-invalid probe counts; cloud inventory/what-if and deployment remain pending.

NAWA hosting checkpoint: [source-pinned contract and tested adapters](../../workloads/nawa/README.md).
Controlled adapter fixtures and the separate actual upstream image/local workflow passed; local application-overlay integration now passes; production identity and Azure acceptance remain pending.

Current packaging checkpoint: [PostgreSQL container profile](postgres-container-profile.md)
with [hosted image evidence](../../evidence/postgres-image-profile-acceptance.json).
This adds image-level acceptance; the dated records below retain their tested revisions.

Inspection date: 22 December 2026. Inspected parent:
`afd5bbc62a27e56927441185018d760863054344` (PR #9).
This is a focused source inspection, not a new operational acceptance.

## Current boundaries

| Area | Observed repository state | Evidence limit |
|---|---|---|
| Branches | Open stacked PRs #3 -> #4 -> #5 -> #6 -> #7 -> #8 -> #9 -> #10 -> #11 -> #12 -> #13 -> #14 -> #15 -> #16 -> #17 -> #18 -> #19 -> #20 -> #21 -> #22 -> #23 -> #24 -> #25 -> #26 -> #27 -> #28 -> #29 -> #30 -> #31 -> #32 -> #33 -> #34 -> #35 -> #36 -> #37; #3 targets main | No merge authorized; preserve prerequisite order |
| Working tree | Isolated public infrastructure and exact private NAWA checkouts inspected on the connected Windows host; private checkout clean before/after | Original user worktrees were not inspected or altered; their cleanliness is not inferred |
| Instructions | No AGENTS.md entry in the inspected recursive Git tree | Untracked local instructions cannot be inspected |
| Runtime | FastAPI, SQLite default, opt-in PostgreSQL adapter; optional pinned-key bearer access | Local/synthetic reference, not enterprise identity lifecycle |
| PostgreSQL | Isolated lab implements generated case/review, migration, concurrency and dump/restore checks; stored prior acceptance exists | Prior results bind prior source and environment, not this change |
| Packaging | Exact selected-source context, hashed Linux wheel inventory, non-root container and restart verifier | Default SQLite profile remains; PR #11 adds a separately hash-locked and hosted-verified PostgreSQL image |
| Azure | Foundation plus PR #13's seven workload/IAM/manual-job leaf definitions and contract-v2 hosted compilation | No provider validation or deployment; existing database/storage prerequisites remain external |
| Cloud inventory | PR #14 adds a bounded read-only collector with 16 hosted fixture/process tests; no authenticated Azure collection | Existing resources, subscription, geography and accountable deployment owner remain unknown; do not infer an empty account |
| AI | Deterministic/mock contracts in this reference | No live model, token/cost measurements or model-quality acceptance |
| NAWA database transport | PR #33 verifies actual application verify-full on an owned PG18.6 loopback lab with explicit CA, restricted DML identity and cleanup | Local database transport only; inbound/API TLS, real issuer, Azure endpoint/PKI and selected-container acceptance remain pending |
| Identity/networking | Offline bearer and workspace boundaries; Azure identity/registry role definitions | Federation, revocation, secret rotation, runtime connectivity, DNS/TLS and actual role enforcement remain unverified |
| Observability | Readiness and bounded app-instance metrics implemented | Counters reset on restart; no durable cloud telemetry or exercised alerts |
| Release | PR #16 freshly scans both runtime profiles: 53 HIGH / 19 UNKNOWN matches each; provenance/rule checks pass but OS gates fail | Current scanner snapshot, no exception; PR #17 vendor snapshot records all 112 source/advisory groups open; required-check enforcement remains unverified; actual NAWA images are outside scope |
| Hosted CI | PR #19 completes the legacy same-artifact pipeline; the matrix separately executes current vendor/candidate checks at recorded revisions | OS jobs remain red due to completed policy rejection; other job results retain their own revisions; issue #2 remains open and account/billing settings are not inferred |
| Independent review | Issue #1 remains open | No reviewer appointment or sign-off inferred |

Older architecture/acceptance documents explicitly bind earlier revisions. They
are historical records and must not override newer source or be silently relabeled
as a fresh evaluation.

## Selected correctness milestone: bound PostgreSQL work

Source inspection found `connect_timeout=5` in `Database.connect`, with no default
statement or lock-wait limit in that adapter. The readiness probe already has a
narrower one-second statement timeout; it did not protect ordinary workflow SQL.

The adapter now applies transaction-local `statement_timeout=5000ms` and
`lock_timeout=2000ms` before exposing the connection. A failure to install either
limit fails the connection scope. Existing driver-error sanitization and driver
transaction rollback remain in place. SQLite behavior is unchanged.

These are initial bounds for this small synthetic workflow, not measured production
settings. They bound each statement / lock acquisition, not an entire request,
all statements in a transaction, network stalls or connection establishment.
The connect-timeout parameter is not an end-to-end deadline (for example,
multi-host connection strings may entail multiple attempts). No automatic retry
is added: callers must resolve ambiguous writes through existing idempotency
receipts rather than blindly repeat operations.

SET LOCAL is used instead of a preliminary SELECT set_config call so that the
adapter's later SET TRANSACTION REPEATABLE READ occurs before any data query.
The readiness probe may retain its narrower one-second statement limit.

## Acceptance and reproduction

Six offline checks in `scripts/test_postgres_timeouts.py` cover setup before
application work, fail-closed setup, sanitized driver/connection failures,
preserved business exceptions and SQLite independence. The existing unprivileged
demo workflow invokes them separately. They use a fake driver and cannot establish
server timeout behavior.

The existing isolated lab now additionally checks real PostgreSQL behavior:

1. REPEATABLE READ still works after limit setup.
2. SHOW reports the expected statement and lock limits.
3. A ten-second pg_sleep is cancelled with SQLSTATE 57014.
4. Public failure text stays sanitized.
5. A write preceding cancellation is rolled back.
6. A blocked writer is cancelled with SQLSTATE 55P03.
7. The cancelled waiter does not overwrite the lock holder's value.
8. A new transaction writes and reads successfully after both failures.

Elapsed cancellation observations are recorded only after execution. They are not
RTO, request-latency objectives or proof of production recovery. The probe table
exists only inside the fresh password-protected loopback cluster created by the
lab, is dropped in finally, and is never directed at an operator-supplied database.

With the documented Python 3.12 environment and dependencies installed:

```powershell
py -3.12 -m unittest scripts.test_postgres_timeouts -v
py -3.12 -m unittest discover -s tests -q
py -3.12 -m scripts.verify_postgres_lab --bin-dir <reviewed-local-postgres-bin> --output .local/postgres-timeouts/results.json
```

The lab requires the optional PostgreSQL driver and local PostgreSQL tools from
[the existing lab guide](../90-Isolated-PostgreSQL-Acceptance-Lab.md).
Use a new output path. Do not publish its temporary cluster, credentials, backups
or raw diagnostic logs.

## Observed hosted acceptance

[Tested revision d30ddd7](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/commit/d30ddd77c3f76d0f87f140b9f807b79ea2d3e157)
passed [run 50986649536](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/50986649536):
392 application tests, six offline adapter tests and 38 isolated PostgreSQL checks
(including the eight new timeout checks). Environment: Ubuntu 26.04.1 x64,
Python 3.12.16, PostgreSQL 18.7 and psycopg 3.3.6 on an ephemeral GitHub runner.
vCPU/RAM and disk performance were not measured.

Statement cancellation was observed at **5.005 seconds** and lock cancellation at
**2.005 seconds** in this one run. SQLSTATE, rollback, isolation, preserved lock-holder
data and successful new writes were checked. These are cancellation observations,
not end-to-end recovery times or service objectives. The broader lab also verified
migration, authenticated workflow restrictions, concurrent request receipts and
dump/restore parity across nine tables. The owned temporary cluster was removed;
no existing database or cloud/model provider was contacted.

[Sanitized revision-bound results](../../evidence/postgres-timeout-hosted-acceptance.json)
record the generated workload, operator actions, runner identity and limitations.
The first added hosted lab attempt failed at PostgreSQL startup. Explicitly disabling
Unix sockets removed reliance on the runner's system socket directory; the final
TCP-only lab passed. No raw server diagnostics or database backups are published.

No image rebuild, fresh OS scan, actionlint, Bicep replay or six-criterion quality
gate is claimed here. Local Windows execution and its uncommitted files remain
unavailable, but the demo workflow is demonstrably executing. Other workflows and
issue #2 still require their own acceptance. The selected application source changed;
older content-ID-bound evidence must not be reused for this revision.

## Reference workload inspection

The original inspection compared older main/portal snapshots. PR #12 subsequently
selected private NAWA PR #50 at `ed97ec91c1a4149f67137cad6dc1e8f6ae8b7d10`
and defined its hosting contract. PR #13 added compiled Azure definitions.
PR #20 now builds that exact clean source and verifies the actual upstream local
API/web/worker/PostgreSQL quotation and restart workflow. See
[revision-bound results](nawa-actual-source-local.md).

The local configuration uses demo authentication and extractive processing.
It does not establish the proposed production/OIDC contract or actual Azure
overlay integration. Keep application business logic in NAWA and hosting
patterns/evidence here; do not publish the local demo configuration to Azure.

The current contract selects private dependency-alignment PR #57 at
`3965fd12d1e3aba82e8a95b7e34ea5784fc58bd0`, a three-file child of PR #50.
Prior NAWA receipts retain their original source revisions. No earlier acceptance
is silently relabeled as evidence for this source.

Runner checkpoint (23 December): [bounded readiness and scanner ownership](nawa-runner-readiness.md) records a local Docker timeout despite sufficient scratch space, plus a successful six-check hosted pinned-scanner mount probe and 53 hosted unit/process tests. The operator chose to keep shared services running; Docker restart is not authorized. This does not update application deployment or recovery acceptance.

Identity checkpoint (23 December): [native actual-source lifecycle acceptance](nawa-native-identity.md) passes 19 selected checks with a controlled issuer and disposable SQLite at public `6d58253` / private test `577a7ea`; the selected runtime source remains `3965fd1`. Private PR #60 adds only tests. No Docker service was touched. Real IdP/TLS, PostgreSQL concurrency and complete private-suite/container/cloud acceptance remain pending.

## Prioritized backlog

| Priority / scope | Acceptance criteria | Dependency / state |
|---|---|---|
| P0 Bound database work | Execute six offline checks, full suite and extended isolated lab; confirm SQLSTATE, rollback, isolation and post-failure writes; publish revision-bound sanitized results | Complete for the pinned hosted synthetic run; independent review pending |
| P0 Restore reproducible execution | Working local Python/Docker runner or actually executing hosted jobs; record tool versions, source revision and observed results | Hosted demo and PR #19 legacy replay execute; local Windows/Docker runner is now online and actual NAWA rehearsal passed. Original offline-host assessment is historical |
| P0 Observe supported base changes | Compare official tag/pinned roots by verified Linux/amd64 manifests; reject malformed/ambiguous metadata; record revision-bound live results without automatic updates | PR #37 passes nine hosted tests and actual registry observation; same platform manifest despite changed index. Complete as observation only; no remediation identified |
| P0 Resolve release gate | Rebuild from reviewed inputs, rescan fresh image, handle all blocking findings through reviewed remediation or explicit accountable acceptance; preserve original findings | PR #37 refreshes both public profiles on 26 December: 82 blockers each (53 HIGH, 29 UNKNOWN), all 132 vendor groups open, all 23 APT binaries at installed candidate versions. No supported fix established in reviewed scope; no exception granted. Earlier private NAWA 154-per-image results remain historical |
| P0 Review current OS remediation | Join fresh image/package/source versions to current vendor records; assess supported base/package changes; rerun functional/recovery and OS gates after justified remediation | PR #17 joined exact installed source versions to newly retrieved trixie records and retained a v2 offline checkpoint; all records open. PR #18 used signed main/updates/security indexes and dpkg ordering: all 23 selected binary packages match candidates. No newer selected candidate or remediation identified in that scope; changed-package image/functional acceptance was not exercised |
| P1 PostgreSQL image profile | Separate exact/hash-locked driver profile; binary-only offline installation; exact package/context checks; authenticated disposable DB connectivity, restart, dump/restore and failure recovery | Image/inventory/authentication/restart/outage verified in PR #11; PR #15 verifies owned-source removal and fresh-container logical restore with all nine tables, audit/receipt parity and new writes. Native-engine evidence remains separate; durable off-host backup, PITR and cloud recovery are pending |
| P1 Fresh-container image recovery | Private logical backup, owned-source removal, empty target, exact image, nine-table parity, authorization, receipt/audit replay, new write and cleanup; measured intervals bound to revision | PR #15 passed 37 hosted image checks; 2.788s from before source DB removal to verified recovery for one quiesced generated case; no RTO/RPO or off-host recovery claim |
| P1 Select reference workload | Inspect NAWA's actual deployable API/image/auth/model contracts in its existing repository; choose bounded synthetic journey and pin workload revision/image | PR #12 pins consolidated NAWA #50 at ed97ec9 and verifies portable adapters with controlled fixtures; PR #20 verifies actual upstream images/workflow; PR #21 verifies actual web/worker overlays in a shared local network. Production OIDC and registry promotion remain pending |
| P1 Native identity lifecycle verification | Clean test-only source pin, locked installed metadata, actual callback/logout/expiry/access checks, no skipped cases and owned temporary-data cleanup | PR #28 / private #60 pass 19 local ASGI/SQLite checks. PR #29 / private #61 additionally pass six native PostgreSQL 18.6 orderings with real lock waits, runtime DML-role checks and cleanup. Next: actual PG17.12 candidate/restore integration and approved real issuer/TLS/provisioning; private hosted execution remains blocked before steps |
| P1 Native NAWA PostgreSQL recovery | Clean test-only source; quiesced paired capture; generated-source removal; empty-target restore; table/file parity; quarantine/session reconciliation; approved report/originals and new writes after restart; private-material cleanup | PR #30 / private #62 pass all three native stages at eaeda38 / 6657a7e; 17 tables, 63 files, four old sessions cleared and 33 operations-tenant active originals checked. Same-host logical recovery only; zero schema sequences. The separate six OIDC ordering cases also replay successfully. Next: actual selected PG17.12 container integration/restore on an available isolated runner; shared local services stay running |
| P1 Current-source worker interruption | Reuse historical fixture; committed claim and forced owned-process stop; live-lease preservation; unchanged natural expiry; actual replacement/parser; queue/audit/original consistency; owned process/data cleanup | PR #31 / private #63 replay current source and dependencies on Windows/PG18 after the earlier 6ab697b Linux/PG proof. Current application remains 3965fd1. Native result does not qualify selected-container/cloud scheduling or a mid-parser crash; identity and restore modes also replay at the same verifier |
| P1 Actual workload overlay acceptance | Build existing web/worker overlays against the actual private images; exercise routing, real worker heartbeat/failure/recovery, graceful termination and owned cleanup; retain source/image-bound sanitized evidence | PR #21 passes actual local demo-mode overlays with idle worker pause, child exit, new processing, graceful stop and replica rejoin; production/OIDC and selected-container in-flight recovery remain pending; PR #31 separately replays current-source native interruption |
| P1 Actual NAWA image release review | Exact source/context and promoted-image identities, provenance, fresh dependency/OS scans with unsuppressed findings; accountable review before registry publication or release | PR #22 completed exact-image offline scans and unsigned source binding: all four gates blocked, 293 distinct normalized blocking rows. Complete blocking-role evidence published; builder trust, remediation and registry promotion remain pending |
| P1 Remediate actual NAWA image blockers | Review critical Debian/Alpine/Python/Go findings against relevant vendor status and supported candidates; preserve unresolved findings; rebuild through owning source and rerun actual workflow/recovery plus scans | PR #23 clears the web local advisory gate. PR #24 trials PyJWT; PR #25 selects owning-source PR #57, aligns the declaration/both locks at 2.15.1, rebuilds native API/worker and passes 22 actual workflow/recovery checks plus a same-DB rescan. API/worker retain 154 blockers each, web zero and DB 34. PR #26 rebuilds the same gosu source with current pinned Go and selects four Alpine fixes; the public PostgreSQL candidate passes 17 hosted checks and clears 34 -> 0 blockers, retaining one LOW. orjson has no newer PyPI release and selected trixie libxml2 remains vendor-affected; both critical policy findings stay open. Next: operator-controlled local Docker recovery, then actual private NAWA integration/fresh-restore and complete-image rescan. Web MEDIUM, candidate LOW, source review, trusted provenance and private hosted jobs failing before runner steps remain unresolved |
| P1 Complete workload/IaC contract | Authenticated managed container service, explicit identity/runtime roles, database secret/rotation and connectivity, ingress/TLS, limits, retention and rollback interfaces; local positive/negative validation | PR #13 compiles seven workload/IAM/manual-job definitions against contract v2; actual image integration, runtime enforcement and provider validation remain pending |
| P1 Legacy container workflow acceptance | Replay the existing main-target workflow on current hosted tools; verify same-OCI runtime behavior, provenance and OS scan; distinguish policy rejection from execution failure | PR #19 completed this separate hosted replay with pinned BuildKit, verified OCI runtime binding, 392 in-image tests and cleanup. Scan completed and retained the red 53 HIGH / 19 UNKNOWN gate; no release acceptance |
| P1 Enforce CLI stream bounds | Stop the owned process group on output overflow or deadline; bound accumulated bytes; cover inherited/closed stdout and preserve an unrelated controlled process | PR #35: all 22 hosted checks pass, including seven actual controlled subprocess cases. Windows combined suite: 52 passes / seven POSIX skips. No new Azure operation or authentication path |
| P1 Collect bounded Azure metadata | Explicit dev/test target, tenant/subscription/region/tag checks, scoped inventory, create-only collision checks, selected identity/registry/vault flags, sanitized report | PR #14 passes offline acceptance; actual Azure transport and target/owner confirmation pending |
| P1 Offline provider-plan intake | Clean source and exact template/parameter/result/target binding; fresh unfiltered result; expected bootstrap scopes; no diagnostics, payload leakage or deployment approval | PR #32 implements offline scope intake with synthetic fixtures and current compiled Bicep artifacts. Native initial 19 intake checks pass; require-deployable stays blocked. No provider-origin/coverage or IAM-property acceptance inferred |
| P1 Exact bootstrap role names | Match all six resource IDs to compiled declarations and deterministic guid inputs; reject same-scope substituted UUIDs/roles/identities; preserve privacy and all external approval gates | PR #34: 33 intake tests pass; combined local Windows suite has 50 passes / three Linux-only skips. Sanitized source-bound evidence is published. Does not establish returned IAM properties, provider origin or effective permissions |
| P1 Capture source-bound provider preview | Pinned fresh compilation; matching metadata/account/target; fixed bootstrap what-if vector; source/byte rechecks; private exclusive packet; no approval | PR #36: all 19 capture and 33 intake tests pass in Linux CI, including controlled CLI and actual pinned compiler. Live execution remains blocked on target/owner/account context |
| P1 Review real cloud plan | Authorized read-only subscription/resource inventory, confirmed ownership/region/quota/policy, current prices and budget, exact artifact and what-if reviewed | Cloud access, accountable owner and cost/deployment approval unavailable |
| P1 Execute deployment journey | Authorized deployment -> authenticated request -> correlated telemetry -> isolated failure -> recovery/rollback with consistent data; measured timings, pinned revisions | Requires preceding gates and explicit deployment authorization; never create paid services implicitly |
| P2 Operational adoption | Exercised alerts and runbooks, access removal/rotation, approved data retention, reproducible five-minute walkthrough and independent review | Depends on actual runtime; no invented adoption, uptime or leadership claims |

Public/private endpoint choices must follow the selected workload's data and
connectivity requirements. Private networking alone is not security acceptance.
Do not publish numerical cost estimates before checking current regional pricing.
No Azure resources, deployment identity, paid service, production changes, merges
or destructive cleanup are included in this milestone.

References: PostgreSQL
[SET LOCAL](https://www.postgresql.org/docs/18/sql-set.html),
[transaction isolation](https://www.postgresql.org/docs/18/sql-set-transaction.html)
and [statement/lock timeouts](https://www.postgresql.org/docs/18/runtime-config-client.html).
