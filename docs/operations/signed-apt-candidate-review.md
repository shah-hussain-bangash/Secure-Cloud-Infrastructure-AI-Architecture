# Signed APT candidate review

The [runtime matrix](../../.github/workflows/runtime-profile-os-gates.yml) now checks
APT candidates for the blocking Debian binary packages selected by its fresh
[OCI/vendor review](fresh-oci-vendor-review.md). Package availability, vendor status,
functional compatibility and OS release acceptance remain separate results.

## Implementation and trust boundary

[The host wrapper](../../scripts/review_apt_candidates.py) binds the schema-v2
input/vendor pair to the expected source revision, profile, verified OCI manifest
and config. It selects only HIGH/CRITICAL/UNKNOWN binary-package matches and rejects
conflicting installed versions. A new owned container must report the exact verified
platform manifest before and after the probe. Missing descriptors fail closed.

[The probe](../../scripts/apt_candidate_probe.py) runs as UID/GID 10001 with a
read-only root, no host mounts, dropped capabilities and no-new-privileges.
Only /tmp is writable tmpfs. Configured limits: 0.5 CPU, 768 MiB RAM, 64 PIDs and
512 MiB /tmp; the outer Docker operation has a 180-second timeout. Cleanup removes
only the created container ID, including after failure.

Unlike the earlier network-disabled inventory process, this metadata container
has bridge networking. Its configured APT sources are fixed HTTPS Debian main,
updates and security archives for trixie/amd64. This is not a domain-restricted
egress policy or private-cloud networking acceptance.

A private APT_CONFIG is read before default configuration, excluding image-specific
hooks, sources and preferences. Lists, cache and logs point into the private /tmp
directory; the installed dpkg database stays read-only. Every source uses the
existing Debian archive keyring through Signed-By. Insecure/weak repositories,
authentication bypass and downgrade-to-insecure are disabled; TLS peer/host and
APT date/Valid-Until checks remain enabled. Update error mode rejects partial
index acquisition. No keys or verification rules are replaced.

APT must accept all three InRelease files. The report retains their hashes,
codenames, dates, expiry fields and the keyring hash. APT performs authentication;
this collector is not an independent signature verifier or key-trust audit.
A missing publisher expiry remains null, rather than inventing an expiry guarantee.

The selected installed versions must still match dpkg-query. Candidate versions
come from apt-cache policy; matching archive origins come from apt-cache madison.
Ordering uses dpkg --validate-version and --compare-versions, including actual
epoch/prerelease/binary-rebuild controls. No lexical version comparator is used.

If newer candidates exist, the probe requests only an apt-get --simulate --no-remove
plan for those exact versions and rejects removals or an incomplete plan. It never
runs a package installation. The dpkg status checksum must remain unchanged.
Simulation-parser tests do not establish real installation or runtime compatibility.

## Reproduction

First build, verify, scan and collect metadata as described in
[the OS guide](runtime-profile-os-gates.md) and [vendor guide](fresh-oci-vendor-review.md).
Use the same loaded image, full revision and matching profile:

```bash
python -m unittest scripts.test_apt_candidates -v
python -m scripts.review_apt_candidates --inputs .local/triage/result/scan-source-inputs.json --snapshot .local/triage/result/vendor-slice.json --provenance-summary .local/assurance/result/image-provenance-summary.json --image <loaded-reviewed-image> --expected-revision <full-tested-sha> --profile postgresql --output .local/triage/apt-candidates.json
```

Use a new output path. Only normalized candidate metadata is retained by CI for
14 days; raw indexes and working data remain in the disposable container.
The OS step's failing exit status is preserved even when candidate review succeeds.
Availability review does not authorize a release or installation.

## Observed outcome

[Tested revision c31f6a0](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/commit/c31f6a0148cb8529192a88f39b3590b6d27b58fa)
completed [hosted run 51014334788](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/51014334788)
on 22 December 2026. Each profile passed 12 candidate tests, 27 vendor tests and
18 assurance tests. Both live signed-index checks and all three real dpkg comparator
controls passed. Candidate containers and temporary builders were removed.

| Profile | Selected binary packages | Same candidate | Newer | Older / unavailable | Probe seconds |
|---|---:|---:|---:|---:|---:|
| SQLite | 23 | 23 | 0 | 0 / 0 | 3.899 |
| PostgreSQL | 23 | 23 | 0 | 0 / 0 | 3.919 |

All 23 packages appeared in the configured indexes and retained their installed
versions. No newer candidate was selected by APT at that time. No live dependency
simulation ran because there were no newer candidates; its parsing/rejection
behavior has controlled-test evidence only. No package installation, image rebuild
with changed packages, upgrade/rollback or remediation was exercised.

Both profiles' installed dpkg status hashes remained unchanged. Fresh OS scans
still recorded 53 HIGH / 19 UNKNOWN matches each, and the retrieved vendor records
remained open. This result does not rule out patches outside these configured
archives, future updates or justified alternative runtime inputs.

The security/updates InRelease files were dated 22 December 2026 with publisher
expiry dates; main was dated 21 November 2026 and supplied no Valid-Until field.
A fresh retrieval is not a claim that every archive was republished that day.
[Revision-bound evidence](../../evidence/signed-apt-candidates-20261222.json)
retains exact image/input/index/keyring identities and all per-package results.

Environment: hosted Ubuntu 26.04.1 x64, Python 3.12.16, Docker 29.4.2, Buildx 0.39.1,
pinned BuildKit 0.35.2 and Trivy 0.77.0. Underlying CPU/RAM/disk performance was not
measured. Probe seconds are metadata observations, not capacity or recovery objectives.

## Remaining acceptance

No candidate fix was identified in these configured archives, and no OS finding
was cleared. Supported patch/base review remains necessary when inputs change.
Any proposed change needs dependency analysis, a rebuilt/scanned image and the
authenticated functional/restore checks before acceptance. No packages should be
removed merely to suppress scanner matches.

This audit covers selected Debian packages only, excluding Python wheel advisories
and bundled native libraries. Actual NAWA images, independent review, required-check
rules, Azure ownership/targets, provider validation and authorized deployment remain
pending. No exception, risk owner or production acceptance is inferred.

References: Debian [apt-secure](https://manpages.debian.org/trixie/apt/apt-secure.8.en.html),
[apt.conf](https://manpages.debian.org/trixie/apt/apt.conf.5.en.html),
[apt-get](https://manpages.debian.org/trixie/apt/apt-get.8.en.html) and
[dpkg version comparison](https://manpages.debian.org/trixie/dpkg/dpkg.1.en.html).
