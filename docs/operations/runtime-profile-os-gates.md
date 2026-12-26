# Runtime profile OS release gates

26 December checkpoint: [fresh revision-bound results](../../evidence/runtime-vendor-recheck-20261226.json)
record 53 HIGH and 29 UNKNOWN blocking matches per runtime profile (82 total),
132 open vendor source/advisory groups and all 23 reviewed APT binaries at the same
installed/candidate version. Both OS gates remain red. The [official Python base
observer](python-base-drift.md) passed nine hosted tests and a real registry check:
the tag index changed but the selected Linux/amd64 manifest did not. No image pin,
package, policy exception or deployment approval changed. Earlier dated receipts
below retain their own revisions; the private NAWA images were not rescanned.

Vendor follow-up: [fresh OCI/source-package review](fresh-oci-vendor-review.md) now collects and replays official tracker snapshots after each completed scan. Its 27 tests per profile pass; vendor status does not clear the OS gate. The original scan results below retain their source revision.

The [hosted matrix](../../.github/workflows/runtime-profile-os-gates.yml) builds and
scans the SQLite and PostgreSQL runtime profiles independently. It runs for every
pull-request target, plus main and the focused implementation branch. This closes
the previous main-target-only scan coverage gap for stacked PRs. The original
[container workflow](../../.github/workflows/container-reference.yml) remains available.

## Acceptance and boundary

Each profile must pass exact build-context checks, 18 assurance rule tests, OCI
content/provenance checks and a fresh OS scan before this gate is green. Matrix
fail-fast is disabled so one blocked profile does not cancel the other. There is
no continue-on-error, severity suppression or ignore-unfixed switch.

The provenance CLI accepts only sqlite/postgresql profiles (SQLite remains the
default). It reads that profile's pinned base and hashes its Dockerfile, ignore
file, wheel lock and wheel manifest. Its check requires the attested Dockerfile
path to match the selected profile, even when the two base digests match.
Wrong profile/path/base/revision, dirty source, missing inputs, mutable/multiple
base stages and changed OCI blob bytes fail validation. Generated tests deliberately
use different profile bases and a same-base/wrong-Dockerfile statement.

The existing OCI verifier checks the single Linux amd64 image, layers/config,
attestation subject, source repository/revision and declared base. Materialization
copies only content-addressed blobs verified by that check. The scanner's image
config ID must equal the verified image config ID. Input hashes are correlation
metadata; they do not authenticate the builder or prove a signature.

BuildKit emits minimal SLSA-v1 metadata into a local OCI archive with explicit OCI-artifact attestation storage. Legacy attestation manifests remain unsupported by this strict verifier. This workflow
does not load/run or push that archive. Functional image tests run in the separate
PostgreSQL profile workflow; their results bind their own image IDs. Matching Git
inputs must not be described as proof that separately built image bytes are equal.
Registry promotion and acceptance of a single released artifact remain pending.
Repository rules requiring these checks were not verified; adding the workflow
alone does not establish branch-protection enforcement.

## Existing policy, applied freshly

The pinned Trivy 0.77.0 image first downloads its vulnerability database without
the target mounted. The actual OS scan runs network-disabled against the verified
OCI layout, with database updates disabled and no Docker socket. The database must
be no more than 48 hours old, and the scan no more than one hour old, with limited
clock-skew tolerance. Missing inventory, unexpected scanner/schema/OS result or
image mismatch fails validation.

Every HIGH, CRITICAL and UNKNOWN package/advisory match blocks, including unfixed
records. An explicitly end-of-life OS also blocks. Missing EOSL metadata remains
unverified under the existing policy; it is not lifecycle acceptance. Low/medium
findings remain review work. No thresholds or lifecycle rules were weakened here.

A red gate with a fresh summary and local_os_policy_passed=false means completed
scanning found a blocking policy result. Missing/invalid output means the scan
did not establish a result; it must not be reported as a clean image or as a new
confirmed finding. Neither result is a deployment approval.

## Reproduce for either profile

On Linux amd64 with Python 3.12 and Docker/Buildx, choose the Dockerfile/profile
together. Run the following as a Bash script with a fresh output directory:

```bash
set -euo pipefail
mkdir -p .local/assurance
builder_name="securecloud-assurance-$"
docker buildx create --name "$builder_name" --driver docker-container --driver-opt image=moby/buildkit:v0.35.2@sha256:806a47f64ca083ba5729962932a9a5221cce2caf09948e20e671161835091f0c --use --bootstrap
# Run in a Bash script that stops on errors; install this trap only after creation succeeds.
trap 'docker buildx rm "$builder_name"' EXIT
python -m scripts.test_image_assurance --output .local/assurance/rule-tests.json
docker buildx build --platform linux/amd64 --file Dockerfile.postgres --provenance=mode=min,version=v1 --output type=oci,oci-artifact=true,dest=.local/assurance/postgresql.oci.tar .
python -m scripts.verify_image_provenance --profile postgresql --archive .local/assurance/postgresql.oci.tar --expected-revision "$(git rev-parse HEAD)" --materialize-directory .local/assurance/layout --output-directory .local/assurance/result
python -m scripts.scan_os_image --layout .local/assurance/layout --work-directory .local/assurance --provenance-summary .local/assurance/result/image-provenance-summary.json --output-directory .local/assurance/result
```

Create the output parent first, use fresh archive/layout paths and keep Git clean.
For SQLite select Dockerfile and --profile sqlite. The scanner exits 2 for a completed
blocked gate; acquisition/validation failures remain execution failures. Never
ignore its exit status for release purposes.

## Evidence handling and limits

Hosted jobs have contents-read permission on ephemeral hosted runners with checkout
credentials removed. There are no deployment credentials, OIDC permissions, cloud
commands or privileged self-hosted runners. The matrix retains only rule results,
provenance summaries/statements and normalized OS summaries/findings for 14 days.
OCI archives, scanner cache, raw scanner output and working files stay ephemeral.
The allowlist is for these public synthetic reference builds; do not reuse it
unchanged for private/customer artifacts or sensitive build metadata.

BuildKit 0.35.2 is pinned to the registry digest recorded during hosted acquisition;
its temporary builder is removed after each job. Runner Docker/Buildx versions are
recorded but not pinned by this milestone. OCI/provenance hashes do not establish bit-for-bit reproducible builds,
authenticated remote builders, signed releases or supply-chain certification.
OS package scanning does not assess bundled native libraries inside Python wheels,
source-built Python, live application authorization, malware or exploitability.
Python advisories remain a separate gate. Actual NAWA images are not scanned here.

Next: review fresh blocking package/version/vendor records, apply justified changes
to reviewed inputs, rebuild and rescan, or obtain explicit accountable risk review.
Do not suppress a finding to obtain green CI. No owner/exception or production
acceptance is inferred. Cloud targets, actual NAWA image integration and authorized
deployment remain separate blockers.


## Observed hosted outcome: blocked

[Tested revision 3968044](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/commit/3968044b1d5414f2eabb6337737290df940b3520)
completed [hosted run 51008790235](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/51008790235)
on 22 December 2026. Both profiles passed 18 rule tests, context checks, OCI builds,
profile-specific Dockerfile/base/revision/subject checks and image-content binding.
Both scans completed and exited 2 under the unchanged policy; the workflow is
**red because the OS findings block**, not green release acceptance.

| Profile | OS packages | Package/advisory matches | HIGH | UNKNOWN | CRITICAL | Scanner-reported fixed versions |
|---|---:|---:|---:|---:|---:|---:|
| SQLite | 87 | 211 | 53 | 19 | 0 | 0 |
| PostgreSQL | 87 | 211 | 53 | 19 | 0 | 0 |

Each scan also recorded 71 MEDIUM and 68 LOW matches, with 112 distinct advisory
IDs overall. Counts describe each profile separately and must not be added as
unique cross-profile exposure. The scanner database was updated at
2026-12-22T07:12:42Z. These fresh counts supersede the older 51 HIGH / 20 UNKNOWN
snapshot for these tested profiles; no pairwise remediation/reclassification claim
is made. Zero reported fixed versions does not prove no upstream remedy exists.
The Debian vendor tracker was not refreshed in that PR #16 run; the follow-up linked above records a separate collection.

Environment: Ubuntu 26.04.1 x64, Python 3.12.16, Docker 29.4.2, Buildx 0.39.1,
digest-pinned BuildKit 0.35.2 and digest-pinned Trivy 0.77.0. CPU/RAM/disk performance
was not measured. Each job uploaded normalized results and successfully removed
its own temporary builder. [Sanitized revision-bound records](../../evidence/runtime-profile-os-gates-20261222.json)
retain exact image/config/archive/input/database identities and artifact links.

Earlier attempts are retained in Actions: the first workflow expression was
invalid and ran no jobs; the next attempt rejected attestation storage shape;
explicit OCI-artifact export then reached an unsupported provenance-statement
error with the runner's embedded BuildKit 0.29.0. The selected BuildKit 0.35.2
passed the strict checks, and its registry digest was pinned and rerun. The verifier
was not relaxed to accept those earlier unsupported formats.

The existing application/demo workflow also passed at the tested revision.
Functional rebuilds and the other PR workflows remain separate checks; no result
clears the red OS gate or establishes actual NAWA/cloud acceptance.

References: [Docker provenance](https://docs.docker.com/build/metadata/attestations/slsa-provenance/),
[Trivy image CLI](https://trivy.dev/docs/latest/guide/references/configuration/cli/trivy_image/),
[Actions context availability](https://docs.github.com/en/actions/reference/workflows-and-actions/contexts#context-availability).
