# NAWA hosting contract and platform adapters

[Native identity lifecycle evidence](../../docs/operations/nawa-native-identity.md): 19 selected actual-source checks pass with a controlled issuer and disposable SQLite. Real IdP/TLS, PostgreSQL concurrency and container identity acceptance remain pending.

Current evidence: the [public database candidate](../../docs/operations/nawa-database-runtime-refresh.md) preserves PostgreSQL 17.12 and passes 17 hosted privilege/restore/restart/scan/cleanup checks, reducing DB blockers 34 -> 0 with one LOW remaining. Private NAWA integration with that candidate is implemented but unverified while local Docker storage recovery is pending. The prior [complete native API/worker journey](../../docs/operations/nawa-native-source-alignment.md) passed 22 checks with 154 blockers per API/worker, zero web and the original DB's 34. Private source PR #57, registry promotion, trusted provenance, production identity and Azure acceptance remain pending.

Current Azure definitions and contract v2 checks are in the
[compiled workload guide](../../infra/azure/workloads/nawa/README.md).
Version 2 corrects the earlier review contract's provider-invalid startup counts;
older acceptance below remains bound to its recorded revision.

This directory owns hosting integration, not NAWA business logic. The selected
source is [NAWA PR #57](https://github.com/shah-hussain-bangash/nawa-document-intelligence/pull/57)
at `3965fd12d1e3aba82e8a95b7e34ea5784fc58bd0`, a three-file dependency alignment
on top of unmerged consolidated PR #50. Its source repository is private.
[contract.json](contract.json) records the reviewed source-file Git blob identities,
environment/secret interfaces, processes, storage, probes and pending decisions.
No source integration or deployment approval is inferred from that selection.

## Hosting decision

| Choice | Reason and limit |
|---|---|
| Regular Azure Container Apps | Existing Bicep foundation and a bounded container workload; no AKS requirement established |
| One revision, web/API/worker | Localhost between closely coupled containers avoids Docker-specific DNS; shared lifecycle is accepted for this reference |
| Exactly one running replica | The DB-backed worker polls without HTTP traffic; no scale-to-zero or HTTP-driven worker scaling is assumed |
| Shared persistent evidence storage | API writes originals and worker reads version-pinned files under /app/.data; ephemeral storage would lose that contract |
| External PostgreSQL | A database process is not embedded in the app; managed hosting, TLS, permissions and restoration remain to be accepted |
| Extractive + lexical modes | No model/embedding provider or fallback is connected; OCR and model-quality acceptance stay separate |

The web/API/worker share scaling, revision and availability fate. Worker readiness
can affect replica availability; this is not high availability or independently
scalable processing. Split the worker into another Container App if availability,
scaling or identity requirements justify that extra boundary.

A Container App identity is an application-level trust boundary. Omitting the OIDC
client secret from the worker's configured environment is useful minimization; it
does not establish independent per-container managed-identity permissions.
No live identity role or secret store has been configured.

Azure Files is a candidate for the application's existing filesystem interface.
UID/GID mount behavior, concurrent access, durable restore and access reconciliation
must be tested against the chosen share. This contract does not pretend Blob
Storage is a drop-in filesystem replacement or that storage isolation proves compliance.

Proposed bindings only; these are not running Azure resources. Only web ingress
is intended to be exposed; API and worker probe ports stay inside the replica.

```mermaid
flowchart TD
    User["Synthetic user"] -->|"TLS ingress pending"| Web
    subgraph Replica["Proposed Container App replica"]
        Web["Web :8080"] -->|"localhost :8000"| API["API"]
        Worker["Worker + HTTP probes :8001"]
    end
    API -->|"OIDC pending"| Identity["Approved identity provider"]
    API --> DB["External PostgreSQL"]
    Worker --> DB
    API --> Files["Shared persistent evidence"]
    Worker --> Files
```

## Implemented adapters

### Web proxy overlay

The reviewed upstream Nginx config resolves api:8000 via Docker's 127.0.0.11 DNS.
[nginx.conf](nginx.conf) instead targets 127.0.0.1:8000 for the shared replica network.
The existing same-origin /api, /auth and /health routes, SPA fallback, upload size,
timeouts, security headers and rollback include remain represented.

The common header include is applied in each proxy location, avoiding Nginx's
all-or-none proxy-header inheritance. It preserves the host and fixes forwarded
scheme to HTTPS for the contract's trusted TLS-only ingress. It replaces caller-
supplied forwarded client chains with the observed proxy peer. The actual Azure
client-IP/rate-limit policy must be verified; per-user IP attribution is not claimed.
The adapter itself does not terminate or verify TLS.

[Dockerfile.web](Dockerfile.web) overlays the proxy/header/global configuration files onto an
explicitly supplied reviewed NAWA web image. Its dedicated Docker ignore file admits
only those exact files, not the repository or any secret directory.

### Worker process and HTTP probe overlay

Container Apps supports HTTP/TCP probes, not the upstream Docker exec health check.
[worker_supervisor.py](worker_supervisor.py) starts the existing
`python -m uae_ai.worker` process and exposes /health/live and /health/ready on 8001.
It implements no parsing, SQL, extraction, model calls or application authorization.

Readiness requires a running child and a regular heartbeat file aged 0–300 seconds.
Liveness also allows a 300-second startup grace. A dead child cannot be masked by
a fresh heartbeat. Responses contain only process/heartbeat status. HTTP socket
reads have a timeout and no request-path logging.

The adapter forwards termination to its owned process group, waits up to 20 seconds
and escalates for remaining processes. An unexpected child exit, even exit zero,
makes the supervisor exit nonzero. It does not drain an OCR job to completion.
Interrupted processing relies on NAWA's existing 300-second lease and token checks;
that actual application recovery path has not been rerun through this overlay.

[Dockerfile.worker](Dockerfile.worker) adds only this adapter to the explicitly
supplied API/worker image. Python stdlib is sufficient; no new application dependency
or process manager is introduced. Overlay build arguments must be registry image
references pinned to immutable digests before any deployment review.

## Contract checks and controlled reproduction

On Linux with Python 3.12 and Docker:

```bash
python -m scripts.verify_nawa_contract --output .local/nawa-hosting/contract.json
python -m unittest scripts.test_nawa_hosting -v
python -m scripts.verify_nawa_proxy --output .local/nawa-hosting/proxy-adapters.json
```

The contract checker validates structure and rejection boundaries, not Azure API
semantics. It performs no Azure or private-source API call. The explicit
`--require-deployable` mode exits 2: this milestone never authorizes deployment.
Source pin syntax checks do not replay the separately recorded source inspection.

The tests mutate 23 unsafe settings, including demo identity, provider connection,
scale-to-zero, exposed API ingress, mutable images, inline credentials, ephemeral
evidence storage, unsupported probe ranges and deployment authorization. Real subprocess tests cover missing,
stale and future heartbeat data, child exit, startup grace, signal forwarding and
supervisor exit status.

The Docker harness builds the actual overlay Dockerfiles using digest-pinned public
test bases. It runs real Nginx with a synthetic HTTP backend, generic static index
and synthetic heartbeat worker. It checks routing, trusted headers, upstream errors,
correlation headers, readiness failure/recovery and worker termination. Only random
loopback HTTP is published; owned fixture containers are removed. No NAWA application,
OIDC service, PostgreSQL server, OCR engine or real quotation runs in this harness.
The test-base image pins are not registry promotion or NAWA release digests.

## Historical adapter acceptance

[Tested infrastructure revision ef60a0f](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/commit/ef60a0f8fc2ff2b37a7283203fe273642214edb5)
passed [hosted run 50992721792](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/50992721792):
**28 contract checks, 11 unit/process tests (including 19 unsafe mutations), and
22 controlled Docker/HTTP checks**. Environment: Ubuntu 26.04.1 x64 and runner
Python 3.12.16; Docker fixture containers were limited to 0.25 CPU and 128 MiB each.

Both overlay Dockerfiles were built with public test bases. Non-root web routing,
status/header preservation, worker HTTP readiness and clean SIGTERM exit passed.
Readiness changed from 503 to 200 after the controlled backend flag was removed.
The observed 0.421-second transition is not application recovery or a service objective.
All owned fixture containers were removed.

The first non-root check found an unreadable new include-directory path in the
overlay. Moving the include and worker script into existing readable image
directories resolved it; earlier failures are retained in the
[revision-bound evidence](../../evidence/nawa-hosting-adapter-acceptance.json).
**Actual NAWA application images, identity/OCR/data workflows and Azure remain
untested in this milestone.** Structural validity deliberately leaves deployment blocked.

## Remaining deployment blockers

1. Review the chosen NAWA candidate and promote/verify actual API, web-overlay and
   worker-overlay registry images. The current contract deliberately leaves all
   three image references null. No private-repository credential is injected into CI.
2. Review the [compiled Azure workload definitions](../../infra/azure/workloads/nawa/README.md)
   against actual provider state. Compilation is recorded; provider validate, what-if
   and approved deployment planning remain pending.
3. Provide an authorized cloud inventory and accountable owner; choose region, network,
   durable PostgreSQL/filesystem, approved OIDC registration and secret lifecycle.
4. Run schema migration separately before API/worker startup, review expected schema
   c12500000004 and verify runtime privileges. Production startup does not perform
   the local/test migration automatically.
5. Verify PostgreSQL failure bounds and pool behavior. The inspected NAWA factory
   enables pool_pre_ping but does not set driver/server timeouts there; DSN/server
   policy is unknown. SecureCloud PR #10 timeout settings do not transfer to NAWA.
6. Exercise actual OIDC membership/access removal, storage mounts, worker interruption,
   restored originals and revocations under recovery quarantine; reopen only after
   access reconciliation. Existing NAWA records are historical evidence.
7. Scan the actual promoted NAWA and overlay images and review their provenance.
   Historical SecureCloud OS blockers remain unresolved and are not a scan of NAWA.
8. Verify current pricing, cost/retention decisions, provider plan and independent
   acceptance, then obtain explicit deployment authorization.

Deployment gates remain pending. Source changes are confined to the owning NAWA
PR #57; existing PR dependencies are preserved. No cloud resources, paid services,
DNS records or production environments were changed.

Primary platform references:
[Container lifecycle and shared networking](https://learn.microsoft.com/azure/container-apps/containers),
[Supported probe types](https://learn.microsoft.com/azure/container-apps/health-probes),
[Storage mounts](https://learn.microsoft.com/azure/container-apps/storage-mounts).
