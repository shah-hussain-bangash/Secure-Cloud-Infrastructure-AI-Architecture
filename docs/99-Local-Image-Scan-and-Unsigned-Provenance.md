# Local OS image scan and unsigned build provenance

This milestone continues PR #5 from application/dependency revision
`d3bfa7c5ce258395ab465042122651075a044da4`.
It adds an actual OS advisory assessment and local checks of the exported OCI image.
It does not establish a trusted builder, signed release, hosted execution or deployment.

## Finding and remediation

The previous pinned Python base produced a Debian 13.7 image with 87 OS packages.
A Trivy 0.77.0 database snapshot reported 303 package/advisory matches:
65 high, 127 medium, 91 low and 20 unknown, with no critical matches.
These are package/advisory matches, not 303 independent vulnerabilities or demonstrated
exploitation. Multiple packages can refer to the same advisory.

The Dockerfile now pins the newer upstream Python 3.12-slim digest
`sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14`
instead of `sha256:a0f57064cbdcd6285fa45f51237ab0b35ea8ebaed06a1f5973e89e19dfb86704`.
The application wheel lock is unchanged. A newer base is not assumed clean:
the refreshed image is scanned and replayed independently.

[Measured outcome and remaining findings](../evidence/image-assurance/verification.md).
The original summary/findings are retained under evidence/image-assurance/baseline.
A failed OS gate is an unresolved release condition, even when application tests pass.

## Artifact relationship

Buildx exports one Linux amd64 image and its mode=min provenance into an OCI archive.
The checker reads archive members without extracting arbitrary paths. It checks
descriptor sizes and SHA-256 content, config and all layer blobs, the attestation
subject, the declared repository/revision and the pinned Python base material.
Only verified OCI blobs are materialized into a new isolated layout directory.

The scanner is a digest-pinned Trivy 0.77.0 container. Database download has network
access without mounting the target image. The actual scan mounts the verified layout
read-only, uses the local advisory database and runs with Docker networking disabled.
No Docker socket, registry upload, application endpoint or cloud account is used.

The scan's image-config digest must equal the checked OCI config digest. An empty
OS inventory, unsupported report, different image, scanner version mismatch, a database
older than 48 hours or a scan older than one hour fails validation.
Every high, critical or unknown-severity match blocks the local OS policy, including
unfixed findings. There is no suppression list or automatic risk exception.
Low/medium findings remain review work; no production approval is inferred.

## Provenance trust boundary

The saved statement is local, unsigned BuildKit metadata. Matching digests prove
internal content consistency, not who built the image or whether a builder is trustworthy.
The repository/revision fields are builder-declared. The source must be this exact
repository (the optional .git URL suffix is normalized) and the expected full commit;
dirty or different revisions are rejected.

The observed BuildKit statement reports incomplete resolved dependencies. This build
retrieves packages, so neither hermeticity nor bit-for-bit reproducibility is claimed.
No signature verification, remote builder authentication, registry attestation or SLSA
assurance level is claimed. The statement and selected application content ID are
different evidence objects with different scopes.

## Reproduction

Use a clean checkout, Linux-container Docker and Python 3.12. Preserve the tested
revision; create fresh artifact/layout directories for each run.

```bash
docker buildx build --platform linux/amd64 --provenance=mode=min \
  --output type=oci,dest=<scratch>/reference.oci.tar \
  --metadata-file <scratch>/build-metadata.json --tag securecloud-assurance:review .
python -m scripts.verify_image_provenance --archive <scratch>/reference.oci.tar \
  --expected-revision <full-tested-commit> --materialize-directory <scratch>/layout \
  --output-directory evidence/image-assurance-replay
docker load --input <scratch>/reference.oci.tar
python -m scripts.verify_container --image securecloud-assurance:review \
  --output evidence/image-assurance-replay/container-results.json
python -m scripts.scan_os_image --layout <scratch>/layout \
  --work-directory <scratch> \
  --provenance-summary evidence/image-assurance-replay/image-provenance-summary.json \
  --output-directory evidence/image-assurance-replay
```

The scan exits 2 when known findings block the local policy; reports are written first.
Operational/tool failures also fail the command and must not be interpreted as a clean
scan. Re-download the advisory database when stale. The raw report and archive remain
in scratch; published findings omit image history and machine-specific paths.

The assurance rules have separate generated tests:

```bash
python -m scripts.test_image_assurance --output evidence/image-assurance-replay/rule-tests.json
```

These tests are outside the explicit application/reviewer catalog and are not added to
its 392-test count. The container workflow records rule tests, OCI checks, existing
runtime replay and the OS gate, then retains JSON artifacts even when the gate fails.
Hosted behavior remains unverified and the previous account-level blocker is unresolved.

## Remaining acceptance and ownership

Image/base maintainers must review remaining findings against vendor information and
decide on a future base update or narrower runtime. No accountable human owner or risk
acceptance is invented. Any exception needs an explicit rationale, owner, expiry and
independent approval; this implementation defines none.

Source-built Python components, Python wheels, optional drivers, tooling, malware and
license assessment are outside this OS-only scan. The earlier Python advisory snapshot
remains separate and time-bound. End-of-life status is unverified when the scanner
does not report it explicitly.

Official references:
[Docker provenance](https://docs.docker.com/build/metadata/attestations/slsa-provenance/),
[OCI exporter](https://docs.docker.com/build/exporters/oci-docker/),
[Trivy image options](https://trivy.dev/docs/latest/guide/references/configuration/cli/trivy_image/).
