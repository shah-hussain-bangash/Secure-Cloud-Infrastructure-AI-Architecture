# Actual NAWA native PostgreSQL logical recovery

The actual synthetic quotation workflow passed a quiesced database-and-originals
restore into a new empty database and file directory. This adds native PostgreSQL
evidence to the existing SQLite recovery checks; it does not qualify the selected container.

[Recovery receipt](../../evidence/nawa-postgres-recovery-20261223.json) ·
[OIDC regression receipt](../../evidence/nawa-postgres-ordering-regression-20261223.json) ·
[Private tests, PR #62](https://github.com/shah-hussain-bangash/nawa-document-intelligence/pull/62) ·
[Source contract](../../workloads/nawa/postgres-recovery-acceptance.json).

| Operator/test action | Observed result |
|---|---|
| Prepare | Existing bilingual quotation exercise creates a reviewed/approved synthetic case, source versions, withdrawals and audit records |
| Capture while app processes are closed | PostgreSQL custom dump plus copied originals; file SHA-256/size manifest and table inventory retained privately |
| Advance the source | All four captured sessions log out through the API; later access, withdrawal and business registers are exported using the existing quarantine CLI |
| Remove generated source | Owned source database is dropped and its original-file directory removed; shared services are untouched |
| Restore | Replacement database has zero public tables; native pg_restore and fresh file copy recover all 17 tables and 63 files, with exact table-data and file hashes |
| Quarantine | Liveness stays 200; readiness/auth/report routes return 503 with no-store. Readiness detects four restored sessions despite unchanged business records |
| Reconcile and reopen | Existing CLI clears restored sessions; administrator-required readiness passes, including 33 active original versions in the operations tenant |
| Verify service behavior | All old cookies return 401; fresh reviewer login retrieves approved report and original bytes; fresh quotations create a new case that survives an application restart |
| Cleanup | Owned cluster stops; dump, source/target originals, session-bearing context, authority registers, password file and temporary application/provider state are removed |

The schema uses UUID identifiers and contains **zero sequences**; sequence inventory
was compared, but no sequence allocation/restoration capability is established.
Full table/file parity is checked before intentionally clearing restored sessions.
The initial rehearsal's new-write fixture reused a historical source version and
received the correct 409; the corrected fixture uploads and reviews fresh sources.
No application defect or runtime-code change is asserted.

## Reproduce

With authorized private-source access, use a clean checkout at
`6657a7e69b658dd466271b66904724342027ebee` and a separate Python 3.12 environment
synchronized from its development lock with required hashes:

```powershell
& "<locked-venv>/Scripts/python.exe" -B -m scripts.verify_nawa_pg_identity --acceptance logical-recovery --source "<clean-private-checkout>" --bin-dir "<reviewed-postgres-18-bin>" --scratch "<private-scratch>" --output .local/postgres-recovery/results.json
```

The existing runner now selects an explicit acceptance mode; identity-ordering
remains its default. Source revision, ancestry, clean checkout, every selected
file blob and the test-only diff must match. It accepts no existing database URL.
Only a UUID-owned loopback cluster is created. Application connections use the
DML role; the observer/migrator uses that disposable cluster's administrator.
The test reuses the established application workflow and recovery CLI.
No private business logic is copied into this infrastructure repository.

## Recorded execution and limits

- Tested verifier: `eaeda38f1b2608f70d7447b2c0aa58885cb5084e`.
- Application remains `3965fd12d1e3aba82e8a95b7e34ea5784fc58bd0`;
  private #62 is a test-only child of #61. Public #30 depends on #29.
- Windows 11 build 26300, Python 3.12.15, PostgreSQL/pg_dump/pg_restore 18.6,
  64 matching platform-locked distributions; offline dependency-edge checks pass.
- 24 visible logical CPUs, 16 MiB PostgreSQL shared buffers, max 24 connections,
  configured application statement/lock bounds 15s/8s. Native CPU/memory quotas
  are not applied; resource performance was not measured.
- Recovery driver elapsed **18.282s**. The **3.609s** logical-recovery interval
  starts immediately before deleting the owned source and ends after restored
  application checks, new writes and application restart. One small local sample,
  not RTO/RPO, sustained throughput or infrastructure-failure recovery.
- The same clean verifier also replays all **six OIDC ordering cases** successfully
  at private test revision `0ee6485`; elapsed 32.234s.
- [Implementation hosting CI](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/51299967616)
  passes 71 public unit checks and separate scanner/proxy fixtures at PR merge
  revision `a3eb246b33d9f730c225f40794dac5eff453d7c8`. Local Windows passes
  63 and skips eight Linux process-group cases. Later receipt-binding checks
  retain their own revision/results. Public CI fetches no private source.

Recovery authentication is **synthetic demo**, model mode extractive and retrieval
lexical. Controlled ASGI requests and TXT extraction are actual application code;
no model provider, external issuer or TLS handshake runs. The restored originals
and source/target databases stay on the same host and cluster. This proves neither
off-host backup, PITR, disk/host loss nor later directory/business-change reconciliation.
Quarantine release is an explicit test/operator setting, not an automated production approval.

Installed binary hashes are recorded without publisher-signature verification.
Raw diagnostics/JUnit remain private; only sanitized summaries/hashes are published.
One existing LangGraph deprecation warning remains. Existing local Docker and
PostgreSQL services stay running; no Docker command, merge or deployment is performed.

Subsequent [worker interruption replay](nawa-native-worker-interruption.md)
qualifies the current source with natural lease expiry on native Windows/PG18;
this prior restore receipt stays unchanged.

Next: replay the selected PostgreSQL 17.12 candidate and private workload restore
on an available isolated container runner. The local engine fault and private
hosted jobs failing before runner steps remain separate blockers. Image advisory/
provenance gates and Azure owner/inventory/plan/cost/deployment approval remain
open in the [prioritized backlog](deployment-readiness.md).
