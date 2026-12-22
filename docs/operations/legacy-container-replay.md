# Legacy container workflow replay and artifact binding

The existing [Local container reference workflow](../../.github/workflows/container-reference.yml)
now uses the tested digest-pinned BuildKit 0.35.2 builder, explicit OCI-artifact
storage and SLSA-v1 provenance. Generated evidence stays under ignored .local;
wheels, build archives and audit-tool environments stay in ephemeral scratch.
This avoids generating checkout evidence before source-revision verification.

The original main-target PR behavior remains. Main/focused-branch pushes and manual
dispatch support replay; the separate [runtime matrix](runtime-profile-os-gates.md)
continues to cover stacked PR targets. Required-check repository rules are unverified.

## One-artifact acceptance contract

1. Validate context/Compose configuration and hash-verified offline runtime wheels.
2. Audit Python distributions separately from the runtime; run identity/cleanup,
   vendor and assurance rule tests.
3. Replay both historical vendor schemas explicitly as historical snapshots.
4. Build one OCI archive and verify its source/profile, pinned base, manifest,
   config and content-addressed blobs; load that archive into Docker.
5. Resolve the loaded selector once to an immutable Docker image ID. A stopped,
   network-disabled binding container must report the verified platform manifest
   before any application execution. The binding container is removed.
6. Use that immutable ID with pulls disabled for the in-image catalog/dependency/
   quality checks and the disposable HTTP fixture. The running fixture's manifest
   is checked before startup and after restart.
7. Create a generated case, restart, verify the same data, readiness, liveness and
   read-only application source, then remove the owned runtime and volume.
8. Scan the verified layout from that same OCI archive. HIGH/CRITICAL/UNKNOWN
   findings still fail; upload normalized evidence and remove the owned builder.

[The verifier](../../scripts/verify_container.py) accepts --provenance-summary for
this bound mode. Its Docker image ID is an opaque engine identity; it is not
relabeled as the OCI config or platform-manifest digest. All three identities are
recorded separately. Missing/wrong manifest, revision, source or profile fails.
There is no tag fallback, remote pull fallback, signature or authenticated-builder
claim. The earlier OCI verification summary is a trusted workflow input, not
independently reverified by the runtime wrapper.

Without that optional argument, existing callers still receive immutable local-ID
execution and cleanup checks, but no OCI-binding claim. Earlier evidence retains
its tested source and scope.

## Ownership and cleanup

The verifier refuses an existing generated volume name, tracks only the container
ID and volume actually created, and removes those exact resources. No global prune
is used. Cleanup failures now fail acceptance; they are no longer discarded after
successful functional checks. Failure output cannot overwrite an existing result.

Nine focused regressions cover immutable-ID resolution, wrong source/profile/
revision/manifest, stopped-container cleanup, failed cleanup, existing-volume
preservation, never-created resources and invalid deletion identifiers.
The runtime HTTP fixture is configured for one CPU, 512 MiB and 128 PIDs, with
64 MiB /tmp. In-image checks have separate network-disabled execution; those
checks are not a capacity benchmark.

The HTTP fixture remains generated, unauthenticated and loopback-only. Bearer
behavior is covered separately by in-image tests; this does not establish OIDC,
enterprise membership, cloud identity or an authenticated NAWA deployment.
A case surviving one container restart is not a backup restore or cloud recovery.

## Reproduction

On Linux amd64/Python 3.12 with Docker and a reviewed compatible builder:

```bash
python -m unittest scripts.test_container_binding -v
python -m scripts.container_context
docker compose config --quiet
docker buildx build --platform linux/amd64 --file Dockerfile --provenance=mode=min,version=v1 --output type=oci,oci-artifact=true,dest=.local/legacy/reference.oci.tar --tag securecloud-legacy:review .
python -m scripts.verify_image_provenance --profile sqlite --archive .local/legacy/reference.oci.tar --expected-revision "$(git rev-parse HEAD)" --materialize-directory .local/legacy/layout --output-directory .local/legacy/assurance
docker load --input .local/legacy/reference.oci.tar
python -m scripts.verify_container --image securecloud-legacy:review --provenance-summary .local/legacy/assurance/image-provenance-summary.json --output .local/legacy/container-results.json
python -m scripts.scan_os_image --layout .local/legacy/layout --work-directory .local/legacy --provenance-summary .local/legacy/assurance/image-provenance-summary.json --output-directory .local/legacy/assurance
```

Create the output parent first and use fresh archive/layout/result paths. The
workflow supplies the pinned builder and the preceding dependency/advisory checks.
Do not convert a red OS check into a successful release status.

Only public-reference reports, dependency inventories, provenance metadata and
normalized findings/snapshots are retained for 14 days. The workflow uploads no OCI
archive, runtime volume, database backup, raw Docker logs, credentials or customer
records. Its checkout credentials are removed, token permissions are contents-read,
and it uses ephemeral hosted runners. Host Docker/Buildx and audit-tool transitive
dependencies are recorded/versioned but not fully hash-pinned by this milestone.

Actual NAWA images, provider plan, cloud ownership/targets, authorized deployment,
signed releases and independent enterprise acceptance remain separate gates.


## Observed hosted replay

[Tested revision 5d7935d](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/commit/5d7935dc8523c3ddb1ce726a16bf738a59fe3d76)
completed [run 51016735655](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/51016735655)
on 22 December 2026. It passed nine new binding/cleanup tests, 27 vendor tests,
18 assurance tests, eight offline dependency checks and the two historical vendor
replays. The 20 locked Python distributions had zero known advisory records in
that separate snapshot; this does not clear OS/native-library findings.

Inside the exact verified SQLite artifact, all **392 application tests passed**
with zero skips and all six local-reference quality criteria passed. Fourteen
runtime/lifecycle checks plus their aggregate were true, including actual main
container manifest checks before start and after restart, generated case
persistence, read-only source, liveness and owned container/volume cleanup.
The selected catalog had 189 files and the process UID was 10001.

The archive's verified platform manifest equals the binding/runtime manifest.
Its verified config equals the fresh scan's config. Docker's execution image ID
is recorded separately. [Sanitized chain evidence](../../evidence/legacy-container-replay-20261222.json)
retains those exact values and input hashes. Functional and scan results therefore
bind this one artifact rather than separately rebuilt images.

Restart-to-readiness was **1.482 seconds** in this one generated-case exercise.
The post-restart data read passed afterward; that interval is not verified
end-to-end data recovery, RTO or an availability objective. The complete verifier
took 22.975 seconds, including its in-image checks.

The OS scan completed with 53 HIGH and 19 UNKNOWN package/advisory matches
(72 blockers); its policy remained false. It was the job's only failed step.
Artifact upload and owned builder cleanup succeeded. Execution is repaired and
recorded; **the release workflow remains red**. The early workflow draft failed
before jobs started due to a colon-containing inline command; YAML block scalars
fixed that syntax before this accepted execution.

Environment: Ubuntu 26.04.1 x64, Python 3.12.16, Docker 29.4.2, Buildx 0.39.1,
digest-pinned BuildKit 0.35.2 and Trivy 0.77.0. Underlying CPU/RAM/disk performance
was not measured. This is the default SQLite reference artifact; PostgreSQL image
recovery and actual NAWA acceptance remain separate proofs.

References: Docker [attestation storage](https://docs.docker.com/build/metadata/attestations/attestation-storage/),
[container manifest descriptor](https://docs.docker.com/reference/api/engine/version-history/),
and [local image selection](https://docs.docker.com/reference/cli/docker/container/run/).
