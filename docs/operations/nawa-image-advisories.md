# Actual NAWA image advisory and provenance review

The four images from the [real overlay recovery rehearsal](nawa-actual-overlay-recovery.md)
were scanned locally on 22 December 2026. **Execution completed; all four advisory
gates remain blocked.** No finding was waived or removed from the policy.

Scan code: `70c187211ac6bdad9e9dabb6218b064d218e19ca`.
Runtime receipt: infrastructure `88f1050fd0baa1ac5af787cb1dd83d1ad8de0ad2`,
private NAWA `ed97ec91c1a4149f67137cad6dc1e8f6ae8b7d10`.
[Summary and exact identities](../../evidence/nawa-image-advisories-20261222.json) ·
[All blocking matches, deduplicated by role](../../evidence/nawa-image-advisories-20261222-blockers.jsonl).

## Observed advisory snapshot

| Image | Critical | High | Unknown | Blocking matches | Medium / Low |
|---|---:|---:|---:|---:|---:|
| API | 3 | 128 | 21 | 152 | 272 / 265 |
| Web overlay | 8 | 97 | 2 | 107 | 127 / 112 |
| Worker overlay | 3 | 128 | 21 | 152 | 272 / 265 |
| PostgreSQL image | 1 | 32 | 1 | 34 | 38 / 7 |

These are package/advisory matches, not unique CVEs or exploitability findings.
API/worker share all 152 blocking rows: **293 distinct normalized blocking rows**
represent 445 role-specific matches. Every blocking row is published with explicit
role membership. All lower-severity counts remain visible; complete lower-severity
detail and raw inventories stay private, bound by each raw-report checksum.
The JSONL checksum in the summary verifies the published rows. Git attributes pin
LF for these checksum-bound files on Windows and Linux.

Trivy 0.77.0 was fixed to the repository's existing scanner image digest. The
database was updated at `2026-12-22T07:12:42.902602096Z`, downloaded at
`10:00:29.441353986Z`, copied into owned scratch for the rerun and verified unchanged
through all four offline scans. The summary records its digest and per-image scan
times. No severity filter, ignore-unfixed option, exception or suppression file
cleared any match.

Detected inventory: API/worker each 181 Debian packages and 57 installed Python
packages; web 72 Alpine packages; DB 45 Alpine packages and four Go-binary package
records. The web report has no JavaScript inventory. Bundled frontend assets,
unrecognized dependencies and source-built runtimes may be absent; this is not
complete application supply-chain coverage or a PostgreSQL-engine security claim.

## Artifact binding and provenance

The first attempt rejected the export because this Docker/containerd host exposes
an OCI index digest as its engine image ID. Treating that ID as the config digest
was incorrect. The corrected checker verifies the tested index, selected Linux
amd64 manifest, config bytes, compressed layer descriptors and uncompressed root
filesystem digests. Classic Docker config-ID exports remain supported.
A regression test covers the observed index/config distinction and wrong-root rejection.

The actual API and overlay exports each contain an unsigned BuildKit SLSA v1
statement. Their subjects match the selected manifests; API declares the selected
private source revision, and web/worker declare the recorded infrastructure revision.
All three expected repository/revision declarations match. Their dependency
completeness fields are false. Builder identity and signatures are **not authenticated**.
The DB export contains an attestation manifest, but no validated matching v1 source
declaration in this review. No registry promotion or trusted release is established.

## Reproduce

With the exact receipt images retained locally, Python and Docker available:

```powershell
python -m unittest scripts.test_nawa_image_advisories -v
python -m scripts.scan_nawa_images --output .local/nawa-source-build/new-scan.json
python -m scripts.scan_nawa_images --publish-existing .local/nawa-source-build/new-scan.json --output .local/nawa-source-build/new-public.json
```

Use new output names. The publisher also creates a checksum-bound `-blockers.jsonl`
file. It verifies counts and policy consistency, preserves all blocking roles and
does not modify the saved scan. Optional `--database-cache <prior-owned-cache>`
copies only an existing fresh advisory DB into new private scratch.

The scan module defines exit 2 for policy rejection; the observed Windows host
wrapper reported exit 1. The structured report distinguishes successful execution
from the red policy result. The separate publication command exits successfully
when export succeeds; it does not clear the policy. Ten validation tests passed at
the scan revision; twelve including publication rules passed at `76f14bc`.
CI exercises generated rejection rules without private images or credentials.

Environment: Windows 11 build 26300, host Python 3.14.8 and Docker 29.8.2.
Sequential scanner containers were limited to 2 CPU, 2 GiB, 256 PIDs and 1 GiB
temporary memory. Networked DB download had no image mounted. Each target scan
had no network or Docker socket, a read-only archive and a read-only container root.
Only owned scanner containers and sequential private archives were removed; raw
logs/reports/cache remain in ACL-restricted ignored scratch. Host-wrapper elapsed
time was 192.35 seconds, not a workload performance result.

## Next acceptance

Prioritize vendor-aware review of the actual critical packages: API/worker libxml2,
PyJWT and orjson; web Brotli, OpenSSL and Nginx packages; DB Go stdlib match.
Scanner fixed-version strings are leads, not verified installable or sufficient fixes.
Verify relevant Debian/Alpine/upstream status and supported package/base candidates,
then rebuild in the owning application repository and rerun image-bound functional,
recovery and advisory gates. No installed package, image, lock or source was changed.

The earlier SecureCloud 53 HIGH / 19 UNKNOWN results belong to different images.
Do not substitute those findings or vendor/candidate decisions for this NAWA review.
Production OIDC/TLS, cloud ownership/plan, storage recovery, authenticated provenance,
registry approval and deployment authorization remain pending.
