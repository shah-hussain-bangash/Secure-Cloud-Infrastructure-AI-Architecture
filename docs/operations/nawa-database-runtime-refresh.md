# PostgreSQL image remediation and restore

The public database candidate clears its exact-image advisory gate:
**34 blocking matches -> 0**, with **one LOW match** remaining.
It preserves PostgreSQL **17.12**, the original entrypoint and every other regular
`/usr/local` file except the reviewed gosu binary. All **17 hosted checks**
passed, including source-volume removal, empty-target restore, table/sequence
parity, new writes, restricted SQL role behavior, graceful stop and restart.

[Hosted acceptance](../../evidence/nawa-database-candidate-hosted-20261223.json) ·
[Linux helper build](../../evidence/nawa-gosu-linux-build-20261223.json) ·
[Windows helper build](../../evidence/nawa-gosu-windows-build-20261223.json) ·
[Vendor checkpoint](../../evidence/nawa-critical-vendor-checkpoint-20261223.json) ·
[Successful CI run](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/51276312132).

## Why this change

Thirty of the database's 34 blocking matches were in the Go runtime embedded
in `gosu`, its existing privilege-drop helper. The PostgreSQL server was already
at the current official 17.x version. Updating the server version would not
address that dependency.

The build keeps upstream gosu **1.20** at commit
`29b939aa5bd4dc588af765b8248f6e39150d2565`, its go.mod/go.sum and dependency
versions unchanged, and rebuilds with hash-verified **Go 1.27.5**. Go is a build
tool for an existing binary; it adds no application service or runtime platform.
The build uses the normal Go checksum database, disables automatic toolchain
replacement, disables CGO and normalizes checkout line endings. Two builds per
host produced identical bytes; Windows and Linux also produced the same SHA-256:
`c8f2c6e0f28a876a59b1fd14f9a8086cba35d2d2b70aca7c5ec7b2ffdc2a98d9`.
This is measured reproducibility, not authenticated builder or publisher identity.

Only four Alpine package versions change: BusyBox, busybox-binsh and ssl_client
to **1.38.0-r13**, and krb5-libs to **1.22.5-r0**. These exact selections are
installed through normal APK repository verification. The scanner's r12 fix
string was a minimum; the current repository offered r13. The validator rejects
additional packages, unrelated version changes, changed engine/entrypoint bytes
or runtime configuration, and a helper hash/source/toolchain mismatch.

The image retains its standard initialization behavior: the entrypoint starts
with its existing root configuration to prepare the owned data volume, then
gosu starts the PostgreSQL server as UID/GID **70**. Both the helper's user/group
switch and the running server UID were verified. Root initialization is not
presented as an entirely unprivileged startup.

## Executed evidence and limits

Public head: `dc0f91ac7e264d57556b6d4d3756235652633c8b`.
Hosted PR merge revision: `f3da474d649a4aacd3914e397b0b668d150d3d43`.
The Windows helper build binds `6855ca0`; its build script/source selection is
unchanged in the hosted acceptance. The pinned SDK archives differ by host OS;
the resulting Linux/amd64 helper artifact matches.

| Same unchanged advisory DB | Critical | High | Unknown | Blocking |
|---|---:|---:|---:|---:|
| Official PostgreSQL baseline | 1 | 32 | 1 | 34 |
| Candidate | 0 | 0 | 0 | 0 |

Both scans use DB SHA-256 `670cf58eb36a8b61669ff83914538857f945e8b1200e4c11bd706ddb25a754fb`.
All 34 baseline blockers remain in the receipt. No severity exception,
ignore-unfixed filter or status suppression was added. Candidate LOW count,
raw-report hashes, detected inventory counts and manifest/config/layer binding
are retained. Target scans have no network and receive no Docker socket.
Unsigned source declarations match the tested build; signatures and trusted
builder identity remain unverified.

The isolated SQL fixture creates two cases and two audit rows, and advances a
sequence through a rolled-back insert. It then creates a private logical dump,
stops/removes only its labeled source container and volume, verifies an empty
new target, and restores into the candidate image. Every table's ordered row
content and sequence state match. A read-only SQL role can read but cannot
insert; a new post-restore row survives graceful stop/restart. No database
port or container network is enabled. SET ROLE is a SQL boundary check,
not network authentication or identity lifecycle acceptance.

The measured interval from before source shutdown/removal through restored
table/sequence verification and temporary in-container dump removal was
**5.579 s**. New writes/restart occur afterward.
This tiny quiesced synthetic run does not establish off-host durability, PITR,
interrupted-write recovery, RPO/RTO or production performance.

Runner: Ubuntu 26.04 image, Python 3.12.16, Docker 29.4.2, Linux amd64,
four visible CPUs and 16,759,402,496 bytes visible RAM. Database limit:
0.5 CPU / 512 MiB / 128 PIDs; scanner: 2 CPU / 2 GiB / 256 PIDs.
Storage performance was not measured. All owned containers/volumes, dump files,
image archives and generated credential file were removed. Only sanitized
receipts are retained as CI artifacts; source, SDK/cache, raw diagnostics and
backups are not uploaded.

## Reproduce and adopt

Run the [database candidate workflow](../../.github/workflows/nawa-database-candidate.yml)
on the review branch, or follow its commands on an isolated Linux Docker host.
It requires no cloud account, deployment identity or private NAWA source:

1. Run `python -m scripts.build_nawa_database_helper --new-directory .local/database-helper`.
2. Use the workflow's existing pinned BuildKit image, artifact hash from the
   generated receipt and named gosu-artifact build context to build/export/load
   one OCI artifact with [Dockerfile.database](../../workloads/nawa/Dockerfile.database).
3. Run `python -m scripts.verify_nawa_database_image --image nawa-database:candidate --build-receipt .local/database-helper/build-receipt.json --output .local/database-candidate-acceptance.json`.
4. Inspect engine/helper/package scope, recovery checks, both scans and cleanup.
   A completed build alone is insufficient. Use new output directories and
   remove only task-owned builders/artifacts after review.

[database-build-inputs.json](../../workloads/nawa/database-build-inputs.json)
owns the base manifest, SDK hashes, helper source and package selections.
Another workload should repeat its own integration/recovery checks rather than
adopt this image based solely on this fixture.

## Remaining acceptance

The existing private NAWA harness now accepts a bounded database candidate and
has an optional real-workload fresh-restore path. **That integration is implemented
but unverified.** Local Docker storage became read-only during the first build.
Only task-owned advisory caches were archived to another volume with matching
hashes, restoring more than 8 GiB of C: free space. Docker daemon recovery has
not been verified; it was not restarted or globally pruned.

The prior complete NAWA receipt still uses the original database image and
remains a dated result. API/worker retain **154 blockers each** in their recorded
snapshot, and web retains its MEDIUM finding. orjson remains at the latest
published 3.13.0 release; selected Debian trixie libxml2 remains vendor-affected.
Those findings are not waived or silently substituted with another suite/library.

Next: recover local Docker storage with an operator-controlled restart if needed,
then exercise the actual private NAWA request/worker/restore journey with this
candidate and rescan the complete image set. Registry promotion, real identity,
network/TLS/storage, Azure ownership/plan/cost and independent release acceptance
remain pending. No merge, registry push, paid service or cloud deployment occurred.
