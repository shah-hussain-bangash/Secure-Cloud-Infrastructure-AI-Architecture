# PostgreSQL container profile

Current release checkpoint: [profile-specific OS assurance](runtime-profile-os-gates.md) now scans this profile's verified OCI image. The 22 December run recorded 53 HIGH and 19 UNKNOWN package/advisory matches; the OS gate remains blocked. This does not scan actual NAWA images.

The default [Dockerfile](../../Dockerfile), its 20-distribution lock and loopback
SQLite fixture remain the default. [Dockerfile.postgres](../../Dockerfile.postgres)
is an explicit alternative for the SecureCloud synthetic reference. This image
is not NAWA's application image or an authorized Azure deployment.

## Profile contract

| Boundary | Implementation |
|---|---|
| Python dependencies | Exact baseline wheel records plus psycopg 3.3.6 and psycopg-binary 3.3.6; 22 distributions, one Linux amd64 / CPython 3.12 wheel hash each |
| Baseline integrity | New manifest binds the baseline lock, baseline manifest and normalized optional-requirements input; generator rejects changes to inherited wheel records |
| Image filesystem | Dedicated default-deny Dockerfile ignore file; selected catalog plus exact profile metadata and entrypoint; no whole-directory exceptions |
| Startup identity | Requires bearer mode, pinned public key/issuer/audience via existing access settings and an explicit workspace binding |
| Database selection | Requires explicit connection opt-in and a mounted URL file; rejects an inline URL environment value or silent SQLite fallback |
| Secret handling | URL read is bounded to 8192 characters; invalid/missing files produce a generic error; no password or private signing key is built into the image |
| Runtime | UID/GID 10001; same pinned Python base and health check; lab additionally enforces read-only root, dropped capabilities, no-new-privileges and resource limits |
| SQL work | Inherits transaction-local five-second statement and two-second lock-wait bounds from PR #10 |
| Data ownership | Dedicated database/workspace; this is not shared-table tenant isolation |
| Release | Python wheel and functional checks do not clear historical OS findings, authorize deployment or establish enterprise acceptance |

The guard is `scripts/postgres_runtime.py`, used only by the PostgreSQL image's
factory command. It does not change the default application factory. Unknown or
incomplete configuration fails startup instead of exposing the fixture.

The entrypoint and packaging metadata are intentionally outside the selected
application/reviewer ZIP catalog. Review their Git revision and image-verification
input hashes as well as the selected application's content ID.

## Reproduce on Linux amd64 with Python 3.12 and Docker

Download only the committed wheel hashes, verify the inherited profile and its
offline installation, then install the local verification dependencies:

```bash
python -m pip download --index-url https://pypi.org/simple --only-binary=:all: --no-deps --require-hashes -r packaging/requirements-postgres-linux-amd64-py312.lock -d .local/postgres-wheels
python -m scripts.lock_postgres_profile --wheels .local/postgres-wheels
python -m scripts.verify_dependencies --profile postgresql --wheels .local/postgres-wheels --output .local/postgres-profile/dependency-verification.json
python -m pip install --no-index --find-links .local/postgres-wheels --require-hashes -r packaging/requirements-postgres-linux-amd64-py312.lock
python -m unittest scripts.test_postgres_runtime scripts.test_postgres_timeouts -v
python -m scripts.container_context
python -m scripts.container_context --profile postgresql
docker build --platform linux/amd64 -t securecloud-sqlite:check .
docker build --platform linux/amd64 -f Dockerfile.postgres -t securecloud-postgres:check .
python -m scripts.verify_container --image securecloud-sqlite:check --output .local/postgres-profile/sqlite-image.json
python -m scripts.verify_postgres_container --image securecloud-postgres:check --output .local/postgres-profile/postgres-image.json
```

Use new result paths. The PostgreSQL verifier requires the local Docker engine and
pulls only the digest-pinned official database image in
[the lab image record](../../packaging/postgres-lab-image.json). That image is a
disposable test dependency, not a deployment choice or an OS security clearance.

The existing dependency verifier defaults to SQLite. Its `--profile postgresql`
mode adds baseline/optional-input bindings while retaining offline hash enforcement,
exact inventory, pip check, extras-satisfied, wrong-hash and missing-transitive-pin
checks. The advisory script similarly accepts an explicit profile; audit tooling
is installed separately, never into either application image.

For an intentional dependency update, download and review candidate wheels into a
fresh ignored directory, then explicitly run
`python -m scripts.lock_postgres_profile --wheels <directory> --write`.
Review lock/manifest changes and rerun normal verification without --write.
Generation records artifact integrity; it does not certify package safety.
The regular CI workflow never regenerates or accepts a changed lock implicitly.

## Disposable authenticated workload

The verifier creates a fresh database container and application container with
unique owned identities and configured limits of one CPU, 512 MiB and 128 PIDs each.
Database state is tmpfs. It creates a database login without superuser, CREATEDB or
CREATEROLE; that login can create tables in its dedicated application schema.

Only HTTP is published, to a random loopback port. The application shares the
owned database container's network namespace; PostgreSQL is not published to a
host port. This is a test topology, not a production networking recommendation.
SQL transport TLS is disabled within this namespace only.

A generated private key stays in the verifier process. Passwords and the URL file
exist only in a private temporary host directory; exact files are mounted read-only.
No credential values are passed as Docker environment values or printed. The
application receives only a public verification key and five-minute synthetic
role tokens. This does not exercise an enterprise IdP, revocation or managed identity.

The lab checks exact image source/package inventory, missing-auth startup rejection,
authenticated PostgreSQL readiness, anonymous and viewer-write denial, synthetic case
creation and idempotent replay. It restarts the application, verifies retained case
receipts, pauses the database, requires readiness failure, unpauses it and verifies
readiness and the original receipt again. Only created container IDs are removed,
including their owned anonymous volumes if any. No unrelated Docker object is pruned.
The report fails acceptance on incomplete execution or cleanup failure.

## Fresh-container logical recovery

The extended verifier now includes a generated draft/review/audit workload, a private
logical backup, removal of the owned source containers and restore into a fresh
database container. It compares all nine tables, checks original retry/audit parity,
then creates and retries a new case using the exact same application image ID.
See the [recovery exercise and acceptance criteria](postgres-image-recovery.md).
This extends image-level functional evidence; off-host durable backup, persistent
storage, PITR and cloud recovery remain pending. Earlier results below retain their
original scope and revisions.

## Earlier image acceptance

[Tested revision 34a262e](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/commit/34a262ed4749a947acda2306d237410db9ec21fe)
passed [hosted run 50988981784](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/50988981784):
11 dependency checks, 12 offline startup/adapter tests, both builds, the existing
SQLite image verifier and all 15 PostgreSQL image checks. The separate Python
advisory scan assessed all 22 locked distributions and returned zero known records
at scan time. This does not clear OS or bundled-native-library findings.

The generated case receipt survived an app restart and a database pause/unpause.
Observed restart-to-authenticated-readiness was **1.273 seconds**; after database
unpause, readiness returned in **0.022 seconds** in this one run. Outage detection
time and end-to-end request recovery were not measured. These are not service
objectives, RPO or RTO.

Environment: Ubuntu 26.04.1 x64, Python 3.12.16, PostgreSQL 18.7 and psycopg 3.3.6.
Each lab container was configured for one CPU, 512 MiB and 128 PIDs; underlying
runner hardware performance was not measured. All owned containers were removed.
The first image-lab attempt failed during role setup; final TCP readiness avoids
accepting the image's temporary Unix-socket-only initialization server.

[Sanitized revision-bound evidence](../../evidence/postgres-image-profile-acceptance.json)
retains inputs, checks, resources, observations, cleanup and limits. The selected
application content ID remains the PR #10 value; profile files are bound separately.
No merge, cloud deployment, OS gate clearance or independent acceptance occurred.

## Operational limits and next gate

This is a bounded synthetic test. Application restart and pause/unpause remain
separate scenarios from the new logical backup/owned-source removal/fresh-container
restore. None exercises a network partition, failed image rollout, host loss or
managed database recovery. The earlier native-engine dump/restore proof remains
separate and is not relabeled as image-level acceptance.

The runtime login still performs schema initialization; separating migration and
ordinary runtime privileges remains future deployment work. Database hosting,
durable storage/restore, TLS with verified server identity, scoped connectivity,
OIDC lifecycle, deployment federation and accountable cloud ownership are pending.
For any external database use established TLS verification and the approved CA;
the lab's sslmode=disable must not be copied into an external deployment.

Database-secret rotation requires a new secret file and container recreation with
the new read-only bind mount. Direct file mounts can retain the old inode after a
host-side atomic file replacement. No automatic rotation or multi-key overlap is
implemented. Enterprise-managed secret lifecycle must be designed and tested for
the eventual cloud runtime.

The 22-package advisory snapshot covers known Python package records; it is not a
complete assessment of bundled libpq/OpenSSL, the database image, OS packages or
audit tooling. The earlier image-profile milestone rebuilt the pinned base without a fresh OS
scan. The current profile-specific OS checkpoint above adds that scan; signed
provenance and release acceptance remain unestablished. Older 51 HIGH / 20 UNKNOWN
records retain their historical scope.

Current NAWA [hosting contract](../../workloads/nawa/README.md),
[compiled workload configuration](../../infra/azure/workloads/nawa/README.md) and
[read-only metadata preflight](azure-metadata-preflight.md) are now available.
Actual NAWA image integration, cloud inventory, provider validation, reviewed plan,
cost/ownership and deployment authorization remain separate gates. No cloud
resources or paid services are created here.
