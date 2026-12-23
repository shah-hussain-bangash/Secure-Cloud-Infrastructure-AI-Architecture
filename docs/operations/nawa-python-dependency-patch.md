# NAWA paired Python dependency patch

This local candidate updates **only PyJWT 2.13.0 -> 2.15.1** in the selected API
and worker images. The actual workflow/recovery rehearsal passed **22 checks**.
A same-database comparison reduces each image from **161 -> 154 blocking matches**,
including **3 -> 2 critical matches**. The overall release remains blocked.

[Exact runtime receipt](../../evidence/nawa-python-patch-runtime-20261223.json) ·
[Advisory/baseline comparison](../../evidence/nawa-python-patch-advisories-20261223.json) ·
[All remaining blockers](../../evidence/nawa-python-patch-advisories-20261223-blockers.jsonl).

## Patch choice and integrity

The selected images report a critical PyJWT advisory with a 2.14.0 fixed-version
string. On 23 December 2026 the [official 2.15.1 release metadata](https://pypi.org/project/PyJWT/2.15.1/)
showed a non-yanked Python 3 wheel requiring Python >=3.9, compatible with this
Python 3.12 application. The candidate stays within major version 2 and is tested
rather than treated as safe from a version number alone.

[The patch lock](../../workloads/nawa/patches/pyjwt-2.15.1.lock) pins the exact
files.pythonhosted.org wheel URL and PyPI SHA-256. The
[dependency-patch Dockerfile](../../workloads/nawa/Dockerfile.python-patch)
uses pip isolation, no index, no dependency resolution, wheels only and required
hashes. It installs no other distribution, runs pip check, removes its temporary
lock copy, and restores USER 10001:10001. The host build context admits only the
public patch lock, not source, diagnostics, credentials or private documents.
PyPI publisher attestations were not independently verified by this review.

API and worker are patched as a pair, each inheriting its own exact baseline
image and role command. Before startup the harness verifies root-layer ancestry;
USER, command, entrypoint, environment and working directory; and application file
hashes. API has 65 checked files; worker has 66 including its existing supervisor.
All other importlib.metadata-visible Python distribution versions must match.
The compiled web/proxy manifest and web/DB image IDs remain unchanged.

Both candidates passed installed dependency checks and a valid synthetic-token
encode/decode roundtrip using the established PyJWT API, with explicit algorithm,
issuer and audience. A separate offline import confirmed module version 2.15.1.
Tokens and disposable keys are never published. This establishes bounded library
functional compatibility, not real OIDC, issuer/JWKS integration, revocation or
authentication acceptance.

## Actual workload and recovery

Runtime/scan revision: `9815dc7b946399145b28d341f6bea9a012584faa`.
Private NAWA source: `ed97ec91c1a4149f67137cad6dc1e8f6ae8b7d10`.
31 helper tests passed before building; committed evidence checks also validate
the runtime receipt hash, unchanged-role IDs, patch scope and every blocker count.

The actual authenticated English/Arabic quotation workflow, asynchronous worker,
approval simulation, original/report reads during worker outage, heartbeat
failure/recovery, child-exit supervision, new processing, graceful stop and replica
restart passed. New verified work after worker failure took **16.368 s**; restart
through verified original report took **48.405 s**; driver elapsed **142.844 s**.
These are one small synthetic local run, demo sessions and idle fault injection,
not RTO/RPO, production performance or in-flight job recovery.

## Same-database advisory result

All six image scans used the same unchanged advisory DB, also used for the prior
web candidate. Its SHA-256 is
`670cf58eb36a8b61669ff83914538857f945e8b1200e4c11bd706ddb25a754fb`.

| Role / snapshot | Critical | High | Unknown | Blocking |
|---|---:|---:|---:|---:|
| Original API | 3 | 134 | 24 | 161 |
| Patched API | 2 | 128 | 24 | 154 |
| Original worker | 3 | 134 | 24 | 161 |
| Patched worker | 2 | 128 | 24 | 154 |
| Retained web | 0 | 0 | 0 | 0 |
| Retained database | 1 | 32 | 1 | 34 |

These are package/advisory matches, not unique CVEs or exploitability findings.
All 342 remaining blocking-role matches are retained in 188 normalized JSONL rows.
No exception, severity suppression or ignore-unfixed filter was added.
Lower-severity counts, complete raw-report hashes and baseline summaries remain
available; raw inventories/logs/cache stay private. The web retains its previously
recorded medium finding. Unsigned source declarations match the role-specific
build revisions; builder identity and signatures are not authenticated.

## Reproduce in the isolated reference lab

This historical recipe requires public revision `9815dc7b946399145b28d341f6bea9a012584faa` and private revision `ed97ec91c1a4149f67137cad6dc1e8f6ae8b7d10`. For the current contract use the [native source-alignment procedure](nawa-native-source-alignment.md).

Use authorized access to the exact private source and retained baseline images
from the [successful web candidate receipt](../../evidence/nawa-web-refresh-runtime-20261223.json):

```powershell
$receipt = "evidence/nawa-web-refresh-runtime-20261223.json"
$r = Get-Content $receipt -Raw | ConvertFrom-Json
docker tag $r.images.api.image_id nawa-python-api-source:review
docker tag $r.images.worker.image_id nawa-python-worker-source:review
docker build --platform linux/amd64 --pull=false --build-arg NAWA_PYTHON_IMAGE=nawa-python-api-source:review -f workloads/nawa/Dockerfile.python-patch -t nawa-python-api:review .
docker build --platform linux/amd64 --pull=false --build-arg NAWA_PYTHON_IMAGE=nawa-python-worker-source:review -f workloads/nawa/Dockerfile.python-patch -t nawa-python-worker:review .
$api = docker image inspect nawa-python-api:review --format '{{.Id}}'
$worker = docker image inspect nawa-python-worker:review --format '{{.Id}}'
python -m scripts.verify_nawa_source_build --hosting-overlays --reuse-images $receipt --api-image $api --worker-image $worker --source <private-checkout> --output .local/nawa-python/runtime.json
python -m scripts.scan_nawa_images --receipt .local/nawa-python/runtime.json --compare-baseline-apps --output .local/nawa-python/scan.json
python -m scripts.scan_nawa_images --publish-existing .local/nawa-python/scan.json --output .local/nawa-python/public.json
```

Use new output names. Optional --database-cache copies only a fresh advisory DB
into owned private scratch; all target scans have no network or Docker socket.
The scan exits 2 while policy is red; publication success is not release approval.
Runtime and scan cleanup passed. Local candidate images/build cache remain for review.
The native runtime receipt is preserved without reserializing its numbers or
adding operator metadata; its canonical checksum must match the scan.

Host: Windows 11 build 26300, Python 3.14.8, Docker 29.8.2/Compose 5.6.0; Linux amd64
application containers. App limits remain 1 CPU/1 GiB API and worker, 0.25 CPU/256 MiB
web and 0.5 CPU/512 MiB DB; each service has 128 PIDs. Scanner limits are 2 CPU/2 GiB.
App UIDs remain 10001/101/10001. No cloud service, registry push or merge occurred.

## Remaining acceptance

Historical source-pin assessment for this image-only trial: [the subsequent native rebuild](nawa-native-source-alignment.md) now aligns the selected owning source and both locks at 2.15.1. The earlier receipt remains bound to its original source and images.

This patch is deliberately a platform review candidate. The private application's
declaration still pins PyJWT[crypto]==2.13.0 and the lockfiles still pin pyjwt==2.13.0.
Installed-metadata pip check does not validate those source files. Align the owning
source declaration/locks and rebuild before release; runtime success does not waive
that contract. No private application source was modified.
The libxml2/orjson critical matches remain, with no fixed-version strings in this
snapshot; verify their actual vendor/candidate status next rather than infer no fix.
Database findings, web MEDIUM, production OIDC/TLS, trusted provenance, registry
promotion, cloud owner/plan/cost and independent acceptance remain pending.
