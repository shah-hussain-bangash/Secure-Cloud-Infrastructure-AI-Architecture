# NAWA native dependency rebuild

The selected owning source now declares and locks PyJWT **2.15.1** consistently.
[Private NAWA PR #57](https://github.com/shah-hussain-bangash/nawa-document-intelligence/pull/57)
changes exactly three dependency files on top of unmerged PR #50; application
business logic is unchanged. Private PRs #55/#56 remain separate and unmerged.

[Native runtime receipt](../../evidence/nawa-native-alignment-runtime-20261223.json) ·
[Exact-image advisory review](../../evidence/nawa-native-alignment-advisories-20261223.json) ·
[Remaining blockers](../../evidence/nawa-native-alignment-advisories-20261223-blockers.jsonl).

## Acceptance boundary

| Check | Observed result |
|---|---|
| Owning source | `3965fd12d1e3aba82e8a95b7e34ea5784fc58bd0`; only project declaration and runtime/development locks changed from `ed97ec9` |
| Artifact hashes | Both locks use the official non-yanked [PyPI 2.15.1 artifacts](https://pypi.org/pypi/PyJWT/2.15.1/json); all other lines, including markers and hashes, are preserved |
| Existing lock tests | Eight passed on CPython 3.12 in an isolated uv environment; marker projections cover Windows Python 3.12/3.13, not native Windows application acceptance |
| Native build | Existing private Dockerfile installs its own hash-required runtime lock; public worker adapter is rebuilt on that API image |
| Baked lock | Old/new image lock digests match their respective owning source; only this declared metadata file is excluded from application comparison |
| Application/dependency scope | API 64 files, worker 65 files including supervisor unchanged; every other metadata-visible Python distribution version unchanged |
| Runtime contract | USER, command, entrypoint, environment and working directory preserved; installed dependency checks and valid synthetic-token roundtrip passed |
| Actual workload | All 22 workflow, recovery and cleanup checks passed at public `253cd8a3e2ec800e1bc32551635bd3751461422b` |
| Retained roles | Exact previously tested web and database image IDs; compiled frontend/proxy manifest unchanged |
| Azure source output | CI exposed a stale hard-coded revision; Bicep now reads the same versioned deployment contract, with a rejection regression for stale output |

The native API image is
`sha256:4f017163038ca47db9fa856c95f1e8fcf9a8921cc06ed1941475c5410b6cc153`;
worker is
`sha256:5e41b3d08d5631ade118a133b6339b6c9bf2c80401545fe2f2f25ff8b5cdfee3`.
These are local OCI index identities, not promoted registry references.
The scanner separately checks selected manifest/config/layer bytes and the
unsigned role-specific source declarations. It does not authenticate the builder.

The authenticated English/Arabic quotation journey, queued processing,
approval simulation and report/original reads passed. The operator paused the
idle worker and made its heartbeat stale, resumed it, then killed its direct
child after a fresh heartbeat. The supervisor exited; reads stayed available;
a restarted worker completed new work. Graceful stop and API-anchor restart
with sidecar rejoin preserved the original report, document hashes and access
withdrawal behavior. New verified work after worker failure took **17.563 s**;
restart through verified report took **49.012 s**; driver elapsed **144.452 s**.
These are one synthetic demo-mode local run, not RTO/RPO, production performance
or in-flight lease recovery.

## Exact-image advisory result

All six scans used the same unchanged advisory DB SHA-256
`sha256:670cf58eb36a8b61669ff83914538857f945e8b1200e4c11bd706ddb25a754fb`.
The scan completed with policy exit 2; execution and owned archive/container
cleanup passed. The normalized evidence retains all 342 blocking-role matches
in 188 JSONL rows, with no suppression or ignore-unfixed filter.

| Role / snapshot | Critical | High | Unknown | Blocking |
|---|---:|---:|---:|---:|
| Original API / worker, each | 3 | 134 | 24 | 161 |
| Native API / worker, each | 2 | 128 | 24 | 154 |
| Retained web | 0 | 0 | 0 | 0 |
| Retained database | 1 | 32 | 1 | 34 |

Counts are detected package/advisory matches, not unique CVEs or an
exploitability assessment. Web retains one MEDIUM finding. libxml2/orjson
critical matches, database remediation and remaining blockers need vendor and
supported-candidate review. No finding or release gate was waived.

[Local static Azure receipt](../../evidence/nawa-native-alignment-azure-static-20261223.json)
at public `6281dfef656af9916c932f49b76e1bd36423922d` records repeat compilation,
39 static checks, both environment parameter sets and six invalid
compiler cases. Four boundary tests, including stale-source rejection, passed.
This is compiler acceptance, not a provider deployment plan or cloud validation.

Hosted checks for public head `6281dfe` passed:
[NAWA hosting](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/51271281965)
and [Azure static acceptance](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/51271281903).
The hosting job executes 47 helper tests plus controlled proxy adapters; Azure
adds the four compiled-boundary tests. The added publication-binding test also
passed locally: 48 helper tests ran, with eight Windows-inapplicable process
tests skipped; the hosted Linux lifecycle checks above passed separately.
The unrelated legacy runtime OS matrix remains red.

## Reproduce

Use a clean authorized private checkout at the exact source SHA and a clean
public checkout at the tested implementation revision. Retain the baseline
images from the successful web-candidate receipt; these local IDs are not
downloadable registry release references.

```powershell
# Run the API build from the selected private portal directory.
docker buildx build --load --provenance=mode=max -f Dockerfile -t nawa-source-aligned-api:review .

# Run the remainder from this infrastructure repository.
docker buildx build --load --provenance=mode=max --build-arg NAWA_API_IMAGE=nawa-source-aligned-api:review -f workloads/nawa/Dockerfile.worker -t nawa-source-aligned-worker:review .
$api = docker image inspect nawa-source-aligned-api:review --format '{{.Id}}'
$worker = docker image inspect nawa-source-aligned-worker:review --format '{{.Id}}'
python -m scripts.verify_nawa_source_build --source <private-checkout> --hosting-overlays --aligned-source --reuse-images evidence/nawa-web-refresh-runtime-20261223.json --api-image $api --worker-image $worker --output .local/native-runtime.json
python -m scripts.scan_nawa_images --receipt .local/native-runtime.json --compare-baseline-apps --output .local/native-scan.json
python -m scripts.scan_nawa_images --publish-existing .local/native-scan.json --output .local/native-public.json
```

Use new output paths. The exact three-file transition, source parent, clean
checkout, reviewed Git blobs and both baked locks must match; arbitrary source
or dependency changes fail closed. Native builds do not inherit the old image's
entire layer sequence, so acceptance instead checks the reviewed source
transition, application bytes, runtime configuration and dependency scope.
This is a bounded transition for this PyJWT update, not a generic upgrade tool.

The Dockerfile still uses a mutable Python base and APT selections; a rebuild
must repeat acceptance and scanning. No claim of bit-for-bit reproducibility,
publisher-signature verification, trusted builder identity or production OIDC
is made. The token check verifies established-library functionality only;
demo sessions do not establish issuer/JWKS integration, revocation or access
lifecycle acceptance.

## Environment, cleanup and limits

Windows 11 build 26300, host Python 3.14.8, Docker 29.8.2 / Compose 5.6.0;
Linux amd64 images. API and worker limits: 1 CPU / 1 GiB each; web:
0.25 CPU / 256 MiB; database: 0.5 CPU / 512 MiB; 128 PIDs per service.
Application UIDs are 10001 / 101 / 10001. The known host inventory is i9-12900KF,
16 cores / 24 threads and 63.85 GiB RAM; Docker VM resources and storage
performance were not measured.

The first scan stopped before inspecting any image because C: had 1.2 GiB free,
below the existing 3 GiB guard. Its owned scratch cleanup passed. The unchanged
scanner revision was then run from an isolated public checkout on D: with
299.09 GiB free; no guard was lowered and no existing Docker resources were pruned.
Scanner limits remain 2 CPU / 2 GiB, offline target scans and one archive at a time.
Runtime credentials, containers, volumes and network were removed; images/build
cache and private diagnostics remain for review. Raw inventories, source,
credentials and database contents are not published.

The private hosted jobs report failure before any runner steps, with no runner
name and no retrievable job log. Their cause is unresolved; the local lock tests
and actual workload rehearsal are separate evidence, not a hosted-suite pass.
No full private test-suite rerun is claimed.

No cloud resource, registry push, merge or production change occurred.
