# Reproducible local container and next implementation backlog

> Dependency packaging is superseded by [the hash-lock milestone](98-Hashed-Runtime-Dependencies-and-Advisory-Review.md). The image now also admits two explicit dependency records. Earlier measurements below remain historical.

Inspection date: 21 December 2026. Existing repository:
`shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture`.
Base application: open PR #3, branch `dashboard-development-roadmap-20261219`,
revision `b142fcccdbe1e6bf762a099d48a243b5cd33d4f8`.
This packaging change is stacked on that PR and must be reviewed after it.
No existing working tree was edited: a separate clean clone was used.

## Inspection findings

Main is `084fc8b074abf782491ea2be433c9459bb946044`; PR #3 contains substantial
subsequent work. The feature source has no tracked AGENTS.md. It implements
generated workflows, optional pinned-key bearer access, SQLite persistence,
an optional PostgreSQL adapter, offline AI and cloud comparisons, bounded
local metrics, readiness, recovery rehearsals and a selected-source reviewer ZIP.
Its existing records distinguish generated evidence from enterprise acceptance.

The previous Dockerfile copied only requirements, securecloud and fixtures.
A real build succeeded but importing the application in that image failed with
`ModuleNotFoundError: No module named 'scripts'`. Startup also reads architecture
records outside those copied directories. The old compose file explicitly said
it was unvalidated. This is an actionable reproducibility defect independent of
cloud access or external reviewer availability.

There are no Terraform/Bicep definitions in either inspected tree. Azure/AWS/GCP
inventory and cost figures are fictional planning fixtures, not deployed resources.
No authorized cloud resource inventory, ownership record, state backend or
deployment was supplied or queried. Existing cloud ownership and drift therefore
remain unknown. Model inference, managed identity and human acceptance are pending.
Issues #1 and #2 track independent review and hosted CI. Three latest Actions runs
at the inspected feature revision failed; the sampled local-demo job had no steps.
No fresh hosted success or fresh billing diagnosis is inferred.

## Prioritized acceptance backlog

| Priority | Milestone | Acceptance criteria | Dependency/status |
|---|---|---|---|
| P0 | Repair container runtime boundary | Build image; instantiate app as non-root; exact selected files only; full in-image Python quality gate without network; generated workflow survives restart; loopback smoke and liveness pass | This change; see executed evidence |
| P1 | Reproducible dependency supply | Review complete transitive lock and artifact hashes; clean installs on target platform; establish update procedure and inspect dependency/container scan results | Unblocked engineering work; not established by direct pins or a base digest |
| P1 | Azure reference hosting definition | ADR compares Container Apps/App Service against AKS; define one environment with owner tags, ingress, identity, persistent storage choice, budget and teardown; compile IaC and review plan before any paid operation | Local foundation compiled; workload/database, Azure plan and authorization pending; see [source](../infra/azure/README.md) |
| P1 | Real bounded inference | Select approved provider/dataset; authenticated contract with size/token/concurrency/cost/time limits; cancellation and outage tests; no silent alternate provider | Provider/data authorization needed for live acceptance |
| P1 | Hosted pipeline acceptance | Observe actual executed jobs and artifacts, then resolve findings; no privileged execution of untrusted contributions | Issue #2; this workflow is configuration until executed |
| P2 | Managed identity lifecycle | Separate deploy/runtime roles; federation, short sessions and access removal exercised with disposable authorized identities | Authorized test tenant and independent review |
| P2 | Operational deployment/recovery | Measured representative workload, named service owner, useful alerts, version rollback and separate-target backup restore with consistency checks | Actual approved hosting and storage |
| P2 | Independent and participant acceptance | Named qualified reviewer, recorded findings, consented sessions and manual assistive-technology/device review | Issue #1 and owner appointments |

Azure is the proposed primary cloud because of the owner's experience and
existing Azure-oriented architecture, not because an Azure deployment exists.
Prefer managed container hosting for this single HTTP reference unless later
scheduling/isolation requirements justify AKS. Retain cloud portability as
documented interfaces; do not build three cloud stacks.

## Packaging decision

The existing selected-source catalog admits 189 exact files. The generated
`.dockerignore` admits only those files, excluding unknown descendants, databases, configuration and keys.
The report records the included-byte content ID. Windows checkout newline
conversion differs from the previously recorded raw-source ID; historical
source-bound acceptance is not reused for this image.
Do not add directory-wide exceptions. Run `python -m scripts.container_context`
to detect catalog drift; use `--write` only after reviewing a catalog change.

Runtime scripts, tests and selected architecture/evidence records are intentional
dependencies of this reference: the dashboard can construct a reviewer package
and run a disposable pilot. This is not a minimal production inference image.
The image runs as UID/GID 10001, writes SQLite only under /app/.local, and uses
a digest-pinned Python 3.12 base. Direct pins plus a base digest do not provide a
complete transitive dependency lock or vulnerability attestation.

Compose uses the existing bridge and binds host loopback, makes the root filesystem read-only, drops
capabilities, sets no-new-privileges and declares CPU, memory and PID bounds.
The writable named volume is retained across normal shutdown. /tmp is bounded
tmpfs. The healthcheck calls public liveness, while readiness remains the existing
application check (and retains bearer authorization when enabled).
No tokens, signing keys or host environment file are copied or forwarded.

## Reproduction

From a clean checkout with Docker Linux containers and Python 3.12:

```powershell
python -m scripts.container_context
docker compose config --quiet
docker build --tag securecloud-local:review .
python -m scripts.verify_container --image securecloud-local:review --output evidence/container-replay.json
```

The verifier creates uniquely named disposable containers, one volume on Docker's existing bridge. It exercises exact image contents, non-root execution,
all existing Python quality checks without network, loopback HTTP readiness,
case creation, restart persistence and Docker liveness. It removes only its own
test resources in finally; images are retained. It never reads existing databases.
Build-time package retrieval requires network access; runtime tests do not contact
providers. The bridge smoke has no provider calls but outbound access is not blocked; this
does not establish a production egress policy. No new network is created.

For an interactive synthetic demo:

```powershell
$env:SECURECLOUD_IMAGE_TAG = 'review'
$env:SECURECLOUD_PORT = '8925'
docker compose -p securecloud-review up --build -d
docker compose -p securecloud-review ps
docker compose -p securecloud-review down
```

Open http://127.0.0.1:8925/. The default fixture mode is unauthenticated.
Use a new project name and unused port for isolation. Do not use `down --volumes`
unless intentionally discarding that project's generated data. Existing volumes
created by the old root-running image may require an owner-reviewed offline
ownership migration; do not change production volume permissions automatically.

The new container workflow builds and runs this same verifier with read-only
repository permission and no deployment credentials. On a PR stacked against #3
its main-targeted trigger will not execute until retargeted to main; manual dispatch
also requires the workflow to exist on the default branch. Existing hosted account
limitations still apply. Configuration is not evidence of hosted execution.

## Five-minute demonstration

1. Show the pinned revision, context check and completed image build.
2. Show in-image quality results including local bearer allow/deny tests.
3. Start isolated compose; show readiness and disconnected provider flags.
4. Create a generated case, restart the container and show the preserved case.
5. Show local metrics, retained-volume behavior and remaining cloud/identity gates.

The live fixture smoke is unauthenticated. An authenticated demonstration requires
the existing optional bearer setup and disposable test identities; no SSO is claimed.
Restart availability is one measured local scenario, not an RTO/RPO commitment,
backup restoration, application-image rollback or disaster recovery.

Executed results and limitations: [container verification](../evidence/container-verification.md).

Packaging helpers, workflow, this guide and its evidence remain outside the
selected application/reviewer catalog. Git records their published versions;
the report lists their exact local hashes. Fresh container tests do not extend
earlier source-bound R01/R04 acceptance.
