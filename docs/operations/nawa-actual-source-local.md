# Actual NAWA local image rehearsal

On 22 December 2026, infrastructure revision `773e4c4d05ff7d0f5b834f72615bf37124e9b82c`
built the actual private NAWA API and web images from the selected clean checkout
`ed97ec91c1a4149f67137cad6dc1e8f6ae8b7d10`. The worker uses the API image.
[Sanitized results](../../evidence/nawa-actual-source-local-20261222.json)
record seven passing regression tests, eleven passing runtime/cleanup checks,
exact image IDs, tool versions, configured resource limits and observed timings.
The process exited zero. This is upstream local Compose acceptance, separate
from the Azure hosting overlays and cloud contract.

## Observed journey

| Step | Observed result |
|---|---|
| Source selection | Exact private revision and ten contract-file Git blobs matched; checkout clean before and after |
| Build and execution | Two actual upstream application images; API/worker UID 10001, web UID 101; execution fixed to local image IDs |
| Access | Only web published to a randomly selected loopback port; upstream synthetic demo sessions and same-origin/CSRF workflow |
| Processing | Existing private rehearsal completed generated English and Arabic quotation uploads, background extraction, review, comparison and approval simulation |
| Restart | Operator restarted API and worker after workflow completion; new reviewer session verified report, original-file hashes and withdrawal state |
| Queue observation | Upstream worker queue command succeeded; queued, processing, expired leases and failed counts were zero |
| Cleanup | Owned containers, volumes and network absent; generated database credential file removed; no global prune or registry push |

The upstream rehearsal retains its existing role/tenant denial checks. This
infrastructure script calls that rehearsal from the private checkout at runtime;
it does not copy its business logic or tests into this public repository.
No production financial approval or external action occurs.

English upload-to-ready was **449.8 ms**, Arabic **2144.5 ms** and comparison HTTP
**98.8 ms**. Restart-to-verified-report was **43.034 seconds**; complete driver
elapsed time was **108.043 seconds**. These are one synthetic local run with small
generated documents, not load results, availability commitments or RTO/RPO.
The restart happened after processing, so interrupted-job recovery is untested.

Environment: Windows 11 build 26300, host Python 3.14.8, Docker Engine 29.8.2,
Compose 5.6.0, Linux amd64 containers. Physical host: i9-12900KF, 16 cores /
24 logical processors, 63.85 GiB RAM. Docker VM allocation and disk performance
were not measured. App containers use the upstream image Python/runtime,
not the host interpreter.

## Reproduce with authorized private source access

Use a clean authorized checkout of the exact selected NAWA revision. Do not
download private source into a public artifact or inject its credentials into
untrusted PR CI. From this infrastructure checkout, with Docker available:

```powershell
python -m unittest scripts.test_nawa_source_build -v
python -m scripts.verify_nawa_source_build --source <private-checkout> --output .local/nawa-source-build/new-results.json
```

Use a new report path. The driver checks the revision, tracked/untracked changes
and contract blobs before building the existing upstream Dockerfiles. It creates
an ACL-restricted ignored scratch directory on Windows (0700 on Unix), a random
database password and a unique Compose project. Resource ceilings are 1 CPU /
1 GiB each for API and worker, 0.25 CPU / 256 MiB web, and 0.5 CPU / 512 MiB DB;
each service has a 128-PID ceiling. The disposable rehearsal client is also bounded.

The first attempt at `b8fa7e8` built both images but could not allocate Docker's
default network: all predefined address pools had been subnetted. It exited
without claiming workflow acceptance and cleaned its owned volumes/containers.
The fix chooses a small private subnet only after checking Docker IPAM and host
IPv4 routes; no available candidate fails closed. It does not prune existing
networks or modify Docker daemon pools. Tests cover overlap and exhaustion.

The driver removes its stack volumes/network and generated credential file in
finally, then records cleanup results. Build cache and private local application
images remain intentionally. Raw operation logs, synthetic receipts and any
diagnostics stay under ignored `.local`; publish only the reviewed sanitized
report. If the host/process is forcibly interrupted, inspect the unique owned
project and its labels before resuming cleanup; finally is not a host-crash guarantee.

## Remaining release gates

Local demo authentication does not establish production OIDC, membership
revocation, managed identity or TLS. Extractive/lexical mode connects no model
provider. No private document is routed to another provider.

Actual Azure web/worker overlays still need integration against these application
images, including worker interruption and probes. Registry publication requires
reviewed immutable references and provenance. The contract deliberately retains
null image references: local image IDs are not promoted registry release digests.
Upstream base tags and APT selections remain mutable; this build is source-bound
but not a claim of bit-for-bit reproducibility.

No fresh vulnerability scan of these NAWA images was performed. The separate
SecureCloud image OS gate remains blocked and is not a NAWA scan. The selected
private NAWA hosted job previously failed before steps/runner assignment; that
result establishes no functional test failure, and its account-side cause is unknown.

Azure owner/target, provider validation/what-if, approved identity/storage/DB,
pricing and deployment authorization remain pending. No cloud resources, merges
or private-repository changes were made in this milestone.
