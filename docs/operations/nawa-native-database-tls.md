# Native application database TLS acceptance

The actual NAWA application passed its owned PostgreSQL database test using
libpq `verify-full`, an explicit lab CA file and encrypted loopback connections.
This verifies the local database transport configuration and application/library
interoperability. It does not qualify an Azure database endpoint.

[Sanitized receipt](../../evidence/nawa-native-database-tls-20261223.json) ·
[Private application test, PR #64](https://github.com/shah-hussain-bangash/nawa-document-intelligence/pull/64) ·
[Reviewed contract](../../workloads/nawa/postgres-tls-acceptance.json) ·
[Owned TLS profile](../../scripts/nawa_pg_tls.py).

| Boundary | Observed scope |
|---|---|
| Client/database | Application SQLAlchemy connection uses verify-full and the explicit lab trust anchor; pg_stat_ssl reports TLSv1.3 |
| Server | Owned loopback cluster accepts hostssl connections; its administrator verifies SSL and minimum-protocol settings |
| Runtime identity | DML role retains no superuser, database/role-creation, replication, public-schema CREATE or pg_read_all_settings membership |
| Application behavior | Valid controlled OIDC sign-in, authenticated request, committed session, logout/removal and fresh sign-in pass |
| Inbound/API and issuer | In-process ASGI/issuer fixtures; no inbound TLS handshake or real IdP/provider delivery verified |
| Cloud/PKI | No Azure endpoint, private DNS, production certificate issuer, renewal, revocation or failover acceptance |

## Reproduce

Use a clean authorized private checkout at
`f31583af7eb3ec2ccaf169aab50e5741f8110320` and its existing Python 3.12
environment synchronized from the development lock with required hashes.

```powershell
& "<locked-venv>/Scripts/python.exe" -B -m scripts.verify_nawa_pg_identity --acceptance database-tls --source "<clean-private-checkout>" --bin-dir "<reviewed-postgres-18-bin>" --scratch "<private-scratch>" --output .local/database-tls/results.json
```

The runner creates its own fresh loopback cluster and migrated database. It
accepts no existing database URL. A lab-only CA and server certificate are
generated with the already installed cryptography library. The certificate
covers localhost/127.0.0.1, is backdated one minute for clock tolerance and expires
one hour after creation. The CA signing key is never serialized. The server's
unencrypted private-key file remains in the restricted owned lab directory,
with mode 0600 requested, and is removed after the cluster stops.
The system trust store is never modified. This is not a production PKI procedure.

Administrative migration/observation and application connections both use the
explicit trust anchor. The runtime receives the DML database URL. The native test
observer can access this disposable cluster's administrator URL to verify its
ownership marker; that is not production credential-delivery isolation or an OS sandbox.
No certificate/key, database, credentials or raw diagnostic log is published.

The source revision, ancestry, test-only diff, selected source blobs and clean
checkout must match the separate TLS acceptance contract. Application business
logic, migrations and dependency pins stay in their owning repository.
Public #33 depends on #32; private #64 depends on #63. The receipt predates PR
creation and binds the tested commit/blob rather than relying on a PR number.

## Recorded evidence

- Verifier: `4c365ef3024fe1b1fe4001702bea292745e83029`, clean checkout.
- Application remains `3965fd12d1e3aba82e8a95b7e34ea5784fc58bd0`.
- Windows 11 build 26300, Python 3.12.15, PostgreSQL 18.6, psycopg 3.2.12,
  SQLAlchemy 2.0.44 and cryptography 50.0.2; all 64 platform lock versions match.
- Negotiated protocol TLSv1.3; cipher name is recorded as an interoperability
  observation, not an assessment of cryptographic strength.
- 24 visible logical CPUs, 16 MiB PostgreSQL shared buffers, max 24 connections.
  Runtime statement/lock bounds remain 15s/8s. Native CPU/memory quotas are absent.
- Driver elapsed **8.406s**, including setup, migration, the application test and
  cleanup; not handshake latency, throughput, RTO or a production objective.
- The [six OIDC ordering cases](../../evidence/nawa-database-tls-identity-regression-20261223.json)
  and [three restore stages](../../evidence/nawa-database-tls-restore-regression-20261223.json)
  also replay with the same verifier. Their historical loopback profiles remain
  distinct and do not gain TLS acceptance from this result.

Two initial harness issues were corrected: the URI guard first rejected the
owned administrator's control database, and a test tried to read a restricted
server setting through the DML role. The latter remains restricted; the lab
administrator performs that observation. No application defect is asserted.
All failed and successful owned clusters/certificate material were cleaned up.

The original local project folder had missing Git HEAD/config metadata. It was
preserved; fresh isolated checkouts at the recorded public/private revisions were
used for this work. The original folder and shared services were not repaired,
stopped or replaced.

Public CI exercises source/configuration/result guards without private source or
certificate generation; the actual application TLS check is the separate native
result above. Initial local public checks: 78 passes, eight Linux-only skips.
Final local evidence-binding suite: 87 tests run, 79 passed and eight Linux-only
checks skipped on Windows. The implementation hosting workflow passed at
4c365ef (run 51352471245); subsequent hosted results retain their own revisions.

This closes a native transport-verification gap only. Existing image policy,
selected-container, authenticated Azure inventory/plan, owner/cost, real issuer/TLS
and independent release approvals remain in the [backlog](deployment-readiness.md).
