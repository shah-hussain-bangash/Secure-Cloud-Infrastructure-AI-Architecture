# PostgreSQL callback/logout ordering acceptance

Six actual NAWA request-ordering cases passed without skips on a new native
PostgreSQL 18.6 cluster: three callback-first and three logout-first. This closes
a verification gap; no runtime application defect or production acceptance is asserted.

[Sanitized receipt](../../evidence/nawa-postgres-identity-20261223.json) ·
[Reviewed contract](../../workloads/nawa/postgres-identity-acceptance.json) ·
[Verifier](../../scripts/verify_nawa_pg_identity.py) ·
[Private application tests, PR #61](https://github.com/shah-hussain-bangash/nawa-document-intelligence/pull/61).

| Controlled ordering | Database observation and final application state |
|---|---|
| Callback holds its ordering row first | Concurrent logout waits on a PostgreSQL transaction lock; responses 303 then 204; matching stored session removed and cookie rejected |
| Logout holds its ordering row first | Concurrent callback waits on a PostgreSQL transaction lock; responses 204 then 403; no matching session survives or is issued |
| Both, repeated three times | Unrelated Alice and Bob sessions still authenticate; a fresh provider session signs in successfully |

The test gates the first valid application transaction after its real row lock,
then starts the second valid request. An administrator connection polls
`pg_stat_activity` for a server-reported Lock wait before releasing the gate.
Every recorded wait was `transactionid`. Timing alone is not used to establish
overlap. This exercises two controlled orderings, not exhaustive concurrent behavior.

Each case starts in a fresh database migrated by the actual Alembic chain to
`c12500000004`. Application connections use a DML role with no superuser,
database/role-creation, replication or public-schema CREATE privilege. Statement
and lock limits are verified at 15s and 8s. These are configured test limits,
not measured timeout cancellation or production recommendations.
The observer/migrator credentials belong only to this disposable cluster;
separate production credential delivery is not established.

## Reproduce

Use authorized access to a clean private checkout at
`0ee6485d0b4bed9db13305bd6f1380fa20a2c720`. Install a separate Python 3.12
environment from its development lock using `uv pip sync --require-hashes`.
Do not change the existing shared services.

```powershell
$privateSource = "<clean-private-checkout-at-0ee6485>"
$lockedPython = "<dedicated-locked-environment>/Scripts/python.exe"
& $lockedPython -B -m scripts.verify_nawa_pg_identity --source $privateSource --bin-dir "<reviewed-postgres-18-bin>" --scratch "<private-scratch>" --output .local/postgres-identity/results.json
```

The runner accepts no existing database URL. It creates a UUID-owned loopback
cluster with generated passwords, restricts the Windows scratch ACL, verifies
database ownership through PostgreSQL's shared catalog and supplies the checked
runtime role. It scrubs inherited cloud/model configuration. Only its owned
cluster is stopped; cluster data, temporary application/provider state and the
initialization password file are removed. Private diagnostic logs and JUnit stay
in restricted scratch with passwords redacted. No dump, credentials or private
application source is published. This is not an OS sandbox against arbitrary code.

## Revision and environment

- Infrastructure verifier: `1851ee5850a4be33c709ed3f49e9fb4786f4760f` (clean checkout).
- Application revision remains `3965fd12d1e3aba82e8a95b7e34ea5784fc58bd0`.
- Test-only candidate: `0ee6485d0b4bed9db13305bd6f1380fa20a2c720`, stacked on private #60.
  Public #29 depends on #28. Application code, migrations and dependency pins are unchanged.
- Windows 11 build 26300, Python 3.12.15, PostgreSQL 18.6, PyJWT 2.15.1,
  pytest 8.4.2, SQLAlchemy 2.0.44; all 64 platform lock versions match and offline dependency checks passed.
- 24 visible logical CPUs; PostgreSQL shared buffers 16 MiB and max connections 24.
  Native CPU/memory quotas are not configured; throughput, memory and storage performance were not measured.
- Driver elapsed **35.344 seconds**, including migrations, six test processes
  and cluster cleanup. This is neither request latency nor recovery RTO.

The initial rehearsal exposed a Windows launcher quoting error and the new test's
incorrect database-comment catalog lookup. Both test-harness issues were corrected
before this clean committed replay. The failed owned clusters were removed.
One existing LangGraph deprecation warning remains unsuppressed.

At implementation head `1851ee5`, the public hosting workflow passed
[64 unit tests and its separate scanner/proxy fixture checks](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/51296099176)
on PR merge revision `ba81d76a9f6ff68b0beafacda91e67b3cf18e59c`.
The local Windows run passed 56 of those unit checks and skipped eight Linux
process-group cases. Public CI retrieves no private source and does not run this
private PostgreSQL acceptance. Later evidence-binding tests retain their own results.

## Limits and next acceptance

The identity provider remains an in-process HTTPX fixture; requests use synthetic
identities and valid fixture tokens. No external issuer, browser TLS handshake,
provider notification delivery, enterprise directory workflow, key rotation,
cluster failover or in-flight request revocation is verified.

Native PostgreSQL **18.6** does not qualify the selected PostgreSQL **17.12**
container/database candidate. Installed binary hashes are recorded, not
authenticated against publisher signatures. Existing local Docker/PostgreSQL
services were not controlled, and no Docker command, merge or cloud deployment
was performed by this native milestone.

Subsequent [native PostgreSQL recovery acceptance](nawa-native-postgres-recovery.md)
verifies the actual logical restore under synthetic demo authentication and replays
these six OIDC orderings with the extended runner. Selected-container acceptance
remains pending.

Next acceptance is the actual private NAWA database-candidate/restore journey on
an available isolated container runner, followed by approved issuer/TLS lifecycle
acceptance. Local Docker remains unavailable without the operator's service work;
the requested shared services stay running. Image advisory/provenance gates,
Azure ownership, inventory, reviewed plan, cost and deployment authorization
remain open in the [prioritized backlog](deployment-readiness.md).
