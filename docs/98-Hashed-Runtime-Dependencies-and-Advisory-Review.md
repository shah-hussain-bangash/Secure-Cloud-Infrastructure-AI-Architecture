# Hashed default runtime dependencies and advisory snapshot

This milestone follows PR #4 at parent revision
`e3071b6a5dcdf1211b13dcd03dbfd4f395584494`. It covers the default SQLite
reference image on **Linux amd64 / CPython 3.12**. Windows, ARM64, the optional
PostgreSQL driver, OS packages and development/audit tooling are outside this lock.

## What changed

The five direct pins previously allowed their transitive packages to resolve
again on every build. The new [runtime lock](../packaging/requirements-linux-amd64-py312.lock)
pins all 20 resolved Python distributions and one compatible wheel hash per package.
The [wheel manifest](../packaging/wheels-linux-amd64-py312.json) records wheel filenames,
hashes and dependency metadata. The normalized direct-input checksum binds the lock
to requirements.txt while tolerating Windows text newline conversion.

The Docker build uses pip's established --require-hashes enforcement,
--only-binary=:all:, an explicit PyPI index and isolated pip settings. It runs
pip check after installation. The existing base-image digest remains pinned.
Compose explicitly selects linux/amd64; other targets require separately generated
and tested locks. No source archives or local package builds are admitted.

The context admits 189 selected application/reviewer files plus exactly these two
dependency records. The image-content assertion and runtime installed-package
comparison reject unexpected source files or distribution/version drift.
Packaging helpers and these records remain outside the reviewer catalog, whose
content ID continues to identify selected application bytes only.
No earlier source-bound enterprise acceptance is extended.

## Verification performed

Executed on 21 December 2026 with Windows Docker Desktop / Linux containers and
the pinned Python 3.12.15 base:

| Gate | Evidence |
|---|---|
| Offline clean installation | Twenty wheels installed into a new venv with Docker networking disabled |
| Dependency consistency | pip check passed; exact installed names/versions matched the manifest |
| Direct requirements including extras | Dry-run against requirements.txt required no additional installation |
| Incorrect artifact hash | pip rejected the altered lock |
| Missing transitive pin | pip rejected the lock with h11 removed under hash enforcement |
| Advisory coverage | pip-audit 2.10.1 assessed all 20 locked distributions through PyPI; zero known vulnerability records in the recorded snapshot |
| Inventory export | pip-audit generated CycloneDX 1.4 JSON with 20 components, matching the lock's distribution set |
| Clean image build | --no-cache build succeeded with hashed wheel installation |
| Application behavior | Fresh in-image Python quality gate, readiness/liveness and generated-case restart replay; see actual counts in the linked report |

Records:
[offline checks](../evidence/dependency-lock-verification.json),
[advisory summary](../evidence/dependency-audit-summary.json),
[raw advisory result](../evidence/dependency-advisories.json),
[CycloneDX inventory](../evidence/runtime-python.cdx.json),
[locked image replay](../evidence/hashed-container-verification.json).

The runtime lock identifies wheel artifacts, not every installed file or an
independently signed publisher identity. Registry/TLS trust and the pinned base
remain assumptions. The SBOM is a Python package inventory; it excludes OS
components. Zero known findings at the recorded time does not establish that
the packages are safe, malware-free or free of undisclosed vulnerabilities.

## Reproduce and update

On the target Linux/Python 3.12 environment, first download the exact locked wheels:

```bash
python -m pip --isolated download --index-url https://pypi.org/simple \
  --only-binary=:all: --require-hashes \
  -r packaging/requirements-linux-amd64-py312.lock --dest /tmp/runtime-wheels
python -m scripts.verify_dependencies --wheels /tmp/runtime-wheels \
  --output evidence/dependency-lock-replay.json
docker build --platform linux/amd64 --no-cache --tag securecloud-local:hashed .
python -m scripts.verify_container --image securecloud-local:hashed \
  --output evidence/hashed-container-replay.json
```

For the strongest local no-network replay, run the verifier inside the pinned
Python container with --network none, the checkout and wheel directory mounted
read-only, and a separate output directory mounted writable. It creates its
temporary venv under /tmp and does not edit the host's Python installation.

For a fresh advisory/SBOM snapshot, create a separate tooling venv, install
pip-audit==2.10.1 there, then use that venv's Python:

```bash
python -m scripts.audit_dependencies --output-directory evidence/dependency-replay
```

Only package identities are queried against the advisory service. The scanner
never applies fixes. Advisory findings, incomplete coverage or tool failures
must fail the gate and be reviewed before publication. The tooling venv's
transitive dependencies are not covered by the application runtime lock.

To update dependencies deliberately:

1. Review direct input changes and their release notes/advisories.
2. In a new target Linux amd64/Python 3.12 environment, use pip download with
   --only-binary=:all: against requirements.txt into an empty directory.
3. Run python -m scripts.lock_dependencies --wheels <that-directory>; inspect
   every version, filename, hash and metadata change.
4. Re-run the offline checks, advisory inventory, clean image build and full
   container quality/restart replay. Preserve historical evidence.
5. Regenerate the exact context only when its admitted paths change; review
   the PR before merging or deploying.

Never edit a hash merely to make an unexpected download pass. There is no
automatic dependency update, environment modification, merge or deployment.

## Automation and remaining work

The container workflow now downloads hash-verified wheels, exercises the offline
checks, generates an advisory snapshot/SBOM, builds the locked image and performs
the container replay. Repository permission remains read-only and there are no
deployment credentials. Advisory access or package-index failure must be treated
as a failed gate, not a clean scan. Hosted execution remains unverified; the
previously recorded account-level Actions blocker is not resolved by configuration.

Completed here: default runtime transitive pins, wheel integrity enforcement,
negative install checks and a scoped known-advisory snapshot.

Remaining: OS/base-image vulnerability review, optional PostgreSQL and tooling
locks, action digest pinning, publisher/provenance policy, license review and
hosted artifact attestation. Actual Azure infrastructure, managed identity,
live inference and independent/human acceptance remain separate milestones.
No cloud account, paid resource, billing setting or integration was enabled.
