# Actual NAWA overlay and worker recovery acceptance

[Sanitized results](../../evidence/nawa-actual-overlay-recovery-20261222.json)
record an executed local run on 22 December 2026: infrastructure
`88f1050fd0baa1ac5af787cb1dd83d1ad8de0ad2`, private NAWA
`ed97ec91c1a4149f67137cad6dc1e8f6ae8b7d10`. **Nine regression tests and
twenty runtime/cleanup checks passed; process exit zero.** This extends the
[upstream Compose rehearsal](nawa-actual-source-local.md) to the actual platform overlays.

## What ran

The driver builds the existing private API/web images, then builds this repository's
unchanged web and worker Dockerfiles on those actual images. Before/after input
image IDs and exact root-filesystem layer prefixes must match. Unique local tags
select these owned build inputs; execution uses immutable local image IDs.
These tags/IDs are not promoted registry release references.

The API anchors a local shared network namespace. Web and worker join it, so the
real Nginx overlay reaches API on localhost:8000 and the real worker supervisor
serves localhost:8001 probes. Only the web port is mapped to host loopback, on the
anchor container; neither API nor worker gets a published service port.
PostgreSQL remains on the owned bridge network and evidence uses an owned volume.
This reproduces localhost connectivity, not Azure network isolation or TLS.

The existing private quotation rehearsal runs from its own checkout, using actual
application sessions, generated English/Arabic quotations, asynchronous processing,
reviews and approval simulation. Infrastructure owns orchestration and evidence;
no private business logic, receipts, documents or raw logs are copied here.

## Operator actions and observations

| Action | Verified result | One-run observation |
|---|---|---:|
| Complete first authenticated bilingual workflow | Reviewed report, original hashes and withdrawal state verified by upstream rehearsal | English ready 451.3 ms; Arabic ready 2143.3 ms |
| SIGSTOP the owned supervisor's direct worker child; explicitly age its heartbeat | Worker readiness returns 503 | Deliberate stale-file injection; natural timeout latency not measured |
| SIGCONT the same child | Actual worker refreshes heartbeat; readiness returns 200 | 1.168 s from resume through readiness |
| Refresh heartbeat, then SIGKILL that child | Supervisor exits 1; probe no longer serves; fresh file cannot mask dead process | Idle worker; no in-flight job |
| Read reports while worker is down; restart worker | Original report/hashes remain readable; a new full authenticated bilingual workflow completes | 15.849 s from failure injection to new completed workflow |
| Send worker SIGTERM via Compose stop | Supervisor exits zero; container stops | 0.386 s |
| Stop sidecars, restart API anchor, start/rejoin sidecars | Original report/hashes/withdrawal state still verify | 48.553 s through authenticated verification |
| Remove only owned lab resources | Containers, helper clients, volumes and network absent; generated credential file removed | Complete driver 134.486 s |

The worker is deliberately paused/killed only while idle after the first workflow.
No interrupted-job lease recovery, idempotency under concurrent retry, off-host
restore, RPO/RTO or production availability is established. No user host process or
unrelated Docker resource is signalled or removed. Sidecars rejoin the anchor after
its restart; this is a disposable local replica lifecycle, not an Azure rollout.

## Reproduce and five-minute walkthrough

With authorized access to a clean private checkout at the selected revision,
Docker and Python available, run from this infrastructure repository:

```powershell
python -m unittest scripts.test_nawa_source_build -v
python -m scripts.verify_nawa_source_build --hosting-overlays --source <private-checkout> --output .local/nawa-source-build/new-overlays.json
```

The progress phases provide a walkthrough: build -> authenticate/process -> inspect
probes/queue -> pause/fail worker -> recover/process again -> recycle replica ->
verify persisted data -> cleanup. Reserve the rest of five minutes to explain the
shared lifecycle, idle-failure scope and remaining deployment gates. The recorded
134-second run is an observation, not a promised walkthrough duration.

Environment: Windows 11 build 26300, host Python 3.14.8, Docker 29.8.2,
Compose 5.6.0, Linux amd64 application containers. API/worker UID 10001 and web
UID 101. Limits: API and worker each 1 CPU/1 GiB; web 0.25 CPU/256 MiB; DB
0.5 CPU/512 MiB; each service 128 PIDs. Docker VM allocation and storage performance
were not measured. Recorded overlay hashes bind the actual Windows CRLF checkout
bytes; the recorded Git revision binds canonical LF source. No cross-host
bit-for-bit build claim is made.

## Remaining gates

This is actual application/overlay integration with local demo sessions and
extractive mode. It does not accept production OIDC, membership removal, TLS,
cloud identity/storage, Azure probes or provider behavior. The structural checker
now names production OIDC image integration as pending instead of claiming that
no actual image integration was replayed. All deployment gates remain blocked.

Registry promotion/provenance and fresh scans of these actual NAWA images are
pending. Upstream base tags and APT selections are mutable. SecureCloud's separate
OS release findings remain unresolved and must not be presented as a NAWA scan.
No model provider, paid cloud service, production system, registry push, merge
or private source change was involved. Images/build cache stay local; publish only
the sanitized report after review.
