# Fresh Debian vendor review for verified OCI images

Candidate follow-up: [signed APT review](signed-apt-candidate-review.md) now checks live supported-archive candidates and Debian version ordering. The tested 22 December run found all 23 selected binary packages already at their candidates; no newer package or remediation was identified in that scope. The original vendor collection below retains its source revision.

The [runtime OS matrix](../../.github/workflows/runtime-profile-os-gates.yml) now
joins each completed scan to exact installed source-package identities and a newly
retrieved official Debian tracker snapshot. This extends
[the OS gates](runtime-profile-os-gates.md) and preserves the earlier
[historical vendor review](../100-Debian-Vendor-Status-Triage.md).

## What is checked

The new collect-oci command in [the existing collector](../../scripts/debian_vendor_triage.py)
requires a full expected Git revision, explicit SQLite/PostgreSQL profile, raw scan,
published scan summary and the preceding OCI verification summary. It verifies
the raw checksum, image config, source revision/repository and selected Dockerfile.
It reruns the existing scan validation, including timestamp/database freshness,
and compares the published counters and policy result with the raw report.

The collector creates a stopped inventory container, then checks its platform-manifest descriptor against the verified OCI manifest
before starting dpkg-query. The earlier scan check binds that manifest's verified
config to the scanner image config. It overrides the image entrypoint,
uses a read-only filesystem, drops capabilities, enables no-new-privileges,
disables networking and mounts no host files or Docker socket. Configured limits
are 0.25 CPU, 128 MiB and 32 PIDs; the Docker operation deadline is 60 seconds.
Docker must expose ImageManifestDescriptor through its multi-platform image store;
missing or conflicting descriptors fail without fallback to a mutable tag.
Container exit status and manifest identity are checked again; the owned container is
removed in finally, including on mismatch/process failure. Cleanup failure cannot
return accepted inventory. No application server or model workload is started.

Binary package/version and source package/version come from dpkg fields. Source
versions are never guessed from binary epochs or suffixes. Every scanner match
must have an exact installed binary-version mapping. Missing mappings and duplicate
identities fail collection. Each source/advisory group retains all binary matches.

The existing bounded HTTPS downloader reads only the official Debian tracker URL.
The collector validates its receipt URL, byte count, checksum and retrieval age
(up to 48 hours with limited clock skew). These are local acquisition receipts,
not signed snapshots or independent timestamps. Retrieval time does not prove
the vendor's underlying data was updated at that instant.

## Version and replay contract

Legacy collect/replay inputs remain schema v1. OCI collection emits schema v2,
with distinct manifest/config digests, source revision and runtime profile.
It omits the legacy image-index field instead of relabeling a manifest/config
digest. Mixing formats or inventing an index field in v2 is rejected.
The preceding OCI verifier's summary is an input, not a signature or independently
repeated archive verification.

Public reference artifacts include normalized scan/source inputs, the reduced
vendor slice/receipt, groups and summary. A SQLite input/slice checkpoint is also
committed under evidence/debian-oci-vendor-20261222 for replay after artifact expiry. Full tracker data, raw scan output,
OCI archives and temporary working files remain ephemeral. These public package
records are suitable for this synthetic build; private/customer evidence needs a
separate publication review. Retention remains 14 days.

From the same freshly verified/scanned OCI archive and output directory used in
[the OS guide](runtime-profile-os-gates.md), with an explicit reviewed source revision:

```bash
python -m scripts.test_debian_vendor_triage --output .local/triage/rule-tests.json
python -m scripts.fetch_debian_tracker --new-directory .local/triage/vendor-download
docker load --input .local/assurance/postgresql.oci.tar
python -m scripts.debian_vendor_triage collect-oci --raw-scan .local/assurance/scan-*/os-scan.json --scan-summary .local/assurance/result/os-image-summary.json --provenance-summary .local/assurance/result/image-provenance-summary.json --image <loaded-reviewed-image-reference> --profile postgresql --expected-revision <full-tested-git-sha> --vendor-json .local/triage/vendor-download/tracker.json --receipt .local/triage/vendor-download/receipt.json --output-directory .local/triage/result
python -m scripts.debian_vendor_triage replay --inputs .local/triage/result/scan-source-inputs.json --snapshot .local/triage/result/vendor-slice.json --output-directory .local/triage/replay
```

Use fresh paths; the glob must resolve to exactly one raw scan. The inventory
container's platform manifest must match the verified archive regardless of the image tag.
Offline replay uses saved normalized inputs and vendor slice without Docker or
network access. It preserves the original retrieval time, not a refreshed status.
The workflow performs collection and replay even after a completed blocked scan.
A missing/invalid scan summary causes collection failure, never synthetic fallback.

## Decisions and limits

Vendor-open, undetermined, missing and unsupported records remain unassessed or
open. A resolved record still requires installed-versus-fixed version review.
No-DSA annotations, urgency or ignored reasons do not suppress scanner matches.
This tool does not compare Debian versions or determine exploitability.

Grouping does not reduce package/advisory exposure. Vendor metadata cannot change
the OS job outcome: every HIGH/CRITICAL/UNKNOWN match still blocks, and there are
no risk owners, exceptions or release approvals inferred. Required-check rules,
signed provenance, actual NAWA images, Azure ownership/targets and cloud deployment
remain separate acceptance gaps.


## Observed collection and remediation review

[Tested revision e4790d5](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/commit/e4790d5ed95ed9cf51c6bf5dc5d0707640d8d5a2)
completed [hosted run 51011794292](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/51011794292)
on 22 December 2026. Each profile passed 18 assurance tests and 27 vendor/intake/
lifecycle/schema tests. Fresh collection and offline replay succeeded for both
profiles; inventory containers and temporary builders were removed. Jobs remained
red solely at the completed OS-policy step: 53 HIGH and 19 UNKNOWN matches each.

Per profile, 211 package/advisory matches map to 112 source/advisory records.
All 112 are vendor-open in the retrieved trixie snapshot. The 72 blocking matches
map to 35 records across the following ten source packages. Counts retain binary
package multiplicity; grouping does not remove exposure.

| Blocking source | Installed source version | Blocking matches | Source/advisory records | Retrieved status |
|---|---|---:|---:|---|
| acl | 2.3.2-2 | 1 | 1 | open |
| dpkg | 1.22.22 | 1 | 1 | open |
| glibc | 2.41-12+deb13u6 | 2 | 1 | open |
| libseccomp | 2.6.0-2 | 7 | 7 | open |
| ncurses | 6.5+20250216-2 | 4 | 1 | open |
| perl | 5.40.1-6+deb13u1 | 1 | 1 | open |
| sqlite3 | 3.46.1-7+deb13u2 | 15 | 15 | open |
| systemd | 257.13-1~deb13u1 | 2 | 1 | open |
| util-linux | 2.41.5-0+deb13u1 | 36 | 4 | open |
| xz-utils | 5.8.1-1+deb13u2 | 3 | 3 | open |

Every installed source-version string appears among the tracker slice's repository
versions for that package; glibc also has an older repository version recorded.
This is exact-string matching, not Debian version ordering or a fresh APT candidate
audit. No vendor-resolved fix was identified in these records. It does not establish
that no upstream remedy or newer candidate exists.

The retained SQLite tracker receipt records retrieval at
2026-12-22T08:33:58.245132+00:00, with HTTP Last-Modified
Tue, 22 Dec 2026 07:30:01 GMT. Full tracker bytes and the
reduced slice have separate checksums. Environment: hosted Ubuntu 26.04.1 x64,
Python 3.12.16, Docker 29.4.2, Buildx 0.39.1, pinned BuildKit 0.35.2 and Trivy 0.77.0.
Underlying CPU/RAM/disk performance was not measured.

[Aggregate evidence](../../evidence/debian-oci-vendor-review-20261222.json) records
both profiles, identities, outcomes, retrieval/replay hashes, cleanup and limits.
For durable offline replay of the retained public checkpoint:

```bash
python -m scripts.debian_vendor_triage replay --inputs evidence/debian-oci-vendor-20261222/sqlite-inputs.json --snapshot evidence/debian-oci-vendor-20261222/sqlite-vendor-slice.json --output-directory .local/frozen-oci-vendor-replay
```

These two JSON objects are the normalized checkpoint already replayed in hosted
CI, retained without changes to their parsed contents. They contain package and
vendor metadata, not the full tracker, raw scan, container filesystem or customer
data. Replay preserves the historical retrieval time; it cannot refresh status.

An earlier inventory attempt rejected the assumption that the container .Image
field equals the verified OCI config digest. The accepted implementation instead
requires Docker's platform-manifest descriptor. New tests reject wrong/missing/
changed descriptors and verify cleanup. A schema-v2 checkpoint avoids confusing a
manifest/config with the legacy schema-v1 image-index identity.

The subsequent package-index check linked above completes that metadata follow-up.
Reassess supported patches/base inputs when candidates or vendor status change,
then rerun functional, restore and OS checks before claiming remediation. No findings, versions or exceptions were
cleared by this metadata milestone.

References: [Debian tracker guidance](https://security-team.debian.org/security_tracker.html),
[official tracker JSON](https://security-tracker.debian.org/tracker/data/json),
[Docker container inspection](https://docs.docker.com/reference/cli/docker/container/inspect/) and
[manifest-descriptor availability](https://docs.docker.com/reference/api/engine/version-history/).
