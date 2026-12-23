# NAWA web runtime remediation candidate

On 23 December 2026, the web candidate passed **20 actual runtime/cleanup checks**
and reduced its advisory blockers **107 -> 0**, against the same frozen database
as the original image. Critical matches changed **8 -> 0**. The web still has one
MEDIUM zlib match; the complete application release remains blocked.

[Runtime receipt](../../evidence/nawa-web-refresh-runtime-20261223.json) ·
[Same-database image/advisory comparison](../../evidence/nawa-web-refresh-advisories-20261223.json) ·
[All remaining blocking rows](../../evidence/nawa-web-refresh-advisories-20261223-blockers.jsonl) ·
[Candidate selection record](../../evidence/nawa-web-refresh-decision-20261223.json).

## Decision and implementation

The original image pins Nginx 1.28.3 and its vendor modules. Read-only probes copied
the APK database/repository configuration into temporary memory for repository
update and simulation. The configured Alpine 3.23 repositories offered newer
Brotli/OpenSSL packages and a distribution Nginx package, but no matching candidates
for the installed vendor module names. A general upgrade simulation kept Nginx pinned.
Mixing that distribution package with the old vendor modules was rejected.

The [NGINX download page](https://nginx.org/en/download.html), checked on
23 December, lists 1.30.9 as stable and 1.28.3 under legacy versions.
[Dockerfile.web-refresh](../../workloads/nawa/Dockerfile.web-refresh) selects the
official stable Linux amd64 manifest by digest, not a mutable runtime tag.
It copies the existing compiled frontend and three proxy configuration files
from the tested private web image. The runtime harness compares sorted file/hash
manifests before application startup: all frontend and proxy bytes must match.
No application source or business logic is added to this repository.

The first refreshed candidate removed 98 blockers but retained nine HIGH matches,
all in BusyBox packages. A second repository query and solver simulation in the
new Alpine 3.24 branch offered exactly three upgrades:
`busybox=1.37.0-r35`, `busybox-binsh=1.37.0-r35`, `ssl_client=1.37.0-r35`.
Those versions are explicitly pinned in the Dockerfile and verified in the
digest-bound final scan inventory. No Nginx/module package replacement is performed.
Standard APK repository verification remains enabled; no untrusted-package flag is used.
The [Alpine package guide](https://docs.alpinelinux.org/user-handbook/0.1a/Working/apk.html)
describes the repository/world constraints used by this review.

## Executed acceptance

Runtime and scan revision: `3e31ea6d0141d4eaca5b3b07b44fdc75d3025702`.
Private source: `ed97ec91c1a4149f67137cad6dc1e8f6ae8b7d10`.
API/worker/DB image IDs are identical to the original successful reference receipt.
Only the web runtime changes. The application containers ran as UID 10001 /
101 / 10001. The selected private source checkout stayed clean.

Actual authenticated English/Arabic quotations, asynchronous processing, report
and original-file checks, worker pause/readiness recovery, child-exit supervision,
new processing after failure, graceful termination and replica restart passed.
New verified work after worker failure took **15.710 s**; restart through verified
original report took **48.549 s**; complete driver **122.999 s**. One small synthetic
run, idle fault injection, demo sessions and extractive mode: these are not RTO/RPO,
production OIDC, load results or in-flight job recovery.

| Image / snapshot | Critical | High | Unknown | Blocking |
|---|---:|---:|---:|---:|
| Original web, same database | 8 | 97 | 2 | 107 |
| Intermediate web, same database | 0 | 9 | 0 | 9 |
| Final web candidate | 0 | 0 | 0 | 0 |
| Unchanged API | 3 | 134 | 24 | 161 |
| Unchanged worker | 3 | 134 | 24 | 161 |
| Unchanged database image | 1 | 32 | 1 | 34 |

The original web was rescanned alongside the final candidate; both full comparisons
used the same DB digest `670cf58eb36a8b61669ff83914538857f945e8b1200e4c11bd706ddb25a754fb`.
Its bytes/metadata stayed unchanged. API/worker counts increased relative to
22 December because the advisory snapshot changed; those images did not change.
The JSONL retains all 356 remaining blocking-role matches in 195 deduplicated rows,
with an LF-byte checksum. No ignore-unfixed filter, exception or suppression was added.

The residual web match is scanner-reported MEDIUM CVE-2026-4738 in zlib 1.3.2-r1
(fixed-version string 1.4-r0); vendor/candidate assessment remains pending.
Zero blockers means only this local policy passes, not zero vulnerabilities.

## Reproduce with authorized private source/images

The original receipt images must be available locally. Otherwise first run the
[private-source overlay rehearsal](nawa-actual-overlay-recovery.md) to produce your
own successful baseline receipt, then use that receipt/image throughout:

```powershell
$receipt = "evidence/nawa-actual-overlay-recovery-20261222.json"
$baseline = (Get-Content $receipt -Raw | ConvertFrom-Json).images.web.image_id
docker tag $baseline nawa-web-refresh-source:review
docker build --platform linux/amd64 --pull=false --build-arg NAWA_WEB_IMAGE=nawa-web-refresh-source:review -f workloads/nawa/Dockerfile.web-refresh -t nawa-web-refresh-candidate:review .
$candidate = docker image inspect nawa-web-refresh-candidate:review --format '{{.Id}}'
python -m scripts.verify_nawa_source_build --hosting-overlays --reuse-images $receipt --web-image $candidate --source <private-checkout> --output .local/nawa-review/runtime.json
python -m scripts.scan_nawa_images --receipt .local/nawa-review/runtime.json --compare-baseline-web --output .local/nawa-review/scan.json
python -m scripts.scan_nawa_images --publish-existing .local/nawa-review/scan.json --output .local/nawa-review/public.json
```

Use new output names. The scan exits 2 while any selected image gate is red;
successful publication is not release acceptance. Exact APK version pins fail
rather than silently choosing replacements if repository availability changes.
The platform Dockerfile has an empty host context; private assets remain local.
Images, raw diagnostics and advisory cache stay private. Both runtime and scan
cleanup passed for owned containers/volumes/network/credential files/image archives.

27 helper/rejection tests passed before the final image rebuild; CI runs these
generated checks without private source credentials. Host: Windows 11 build 26300,
Python 3.14.8, Docker 29.8.2, Compose 5.6.0; Linux amd64 containers. Resource limits
are retained from the reference lab. No cross-host bit-for-bit reproduction,
authenticated remote builder, exhaustive dependency coverage or production acceptance
is established. Exported provenance is local/unsigned and dependency-incomplete.

## Remaining acceptance

Keep this as a local review candidate: the default production contract still has
null registry image references and all deployment gates remain pending.
Next prioritize the API/worker and database blockers, then the web residual finding.
Upstream source/lock alignment, registry promotion, authenticated provenance,
production OIDC/TLS, cloud plan/owner/cost review and independent acceptance remain
required. No merge, registry push, paid service or cloud deployment occurred.
