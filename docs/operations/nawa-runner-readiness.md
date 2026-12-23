# Runner readiness and scanner file ownership

The local runner is still blocked by `docker_version_timeout`: Docker did not
answer within the new **10-second deadline**. The host scratch write/removal
probe passed and free space exceeded the existing **3 GiB** minimum.
The [dated local observation](../../evidence/nawa-runner-local-blocker-20261223.json)
is a failed preflight, not a failed application or a deployment result.

A separate [hosted scanner observation](../../evidence/nawa-scanner-owned-mount-hosted-20261223.json)
passes all **six actual image/file-access checks**. The
[CI run](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/51281742185)
also passed **53 unit/process tests** at public head
`6a7605be9f5659941b891cc4bfc59e8ffe4dce25`, tested PR merge
`703b57d9d19da5085944dc18b7c823943b00c459`.
Local Windows execution passed 49 focused tests. Hosted tools: Docker 29.4.2,
Compose 5.1.3, Linux containers and Python 3.12.

## What changed

On Linux, a bind-mounted private scratch directory belongs to the host runner.
Container root with all capabilities dropped cannot override those directory
permissions. Both full-image and database-candidate scanners now use the
caller's actual UID/GID, through one shared helper. Directory/file protections
remain private; scanner capabilities and network restrictions are unchanged.

The actual pinned Trivy image runs a shell probe against an owned temporary
directory. CI verifies that the scanner can write a synthetic marker, that its
owner is the caller and mode is 0600, that the host can read/remove it, and that
the owned container and directory are removed. This probe does **not** scan a
private image or advisory database. Arbitrary rootless/user-namespace mappings
are outside its measured scope.

Before credentials or workload resources are created, the actual NAWA rehearsal,
full-image scanner and public database qualifier now check:

- At least 3 GiB host scratch space and an actual temporary write/removal.
- A bounded Docker server response and Linux engine selection.
- A bounded Compose version response.
- Allowlisted version/error metadata only; no raw daemon diagnostics or inventory.

The first failure stops later daemon calls. The published observation records
that Docker timed out after the scratch checks; Linux-engine and Compose checks
were not reached. A preflight pass does not establish Docker internal storage
health, sufficient capacity for every build layer, image compatibility, recovery,
networking or cloud acceptance. Per-image archive-space guards remain in place.
Publishing already saved advisory results stays offline and does not require Docker.

## Reproduce

```powershell
python -m unittest scripts.test_nawa_runner
python -m scripts.nawa_runner --output .local/runner-review/preflight.json
python -m scripts.verify_nawa_scanner_io --output .local/runner-review/scanner-io.json
```

Use new output paths. Preflight exits 2 when blocked. The scanner probe requires
a responsive Linux Docker engine; CI exercises it on an isolated runner with
read-only repository access and no deployment credentials.

## Next operational action

The operator elected to keep shared Docker services running. The earlier
inventory request timed out, so unrelated containers could not be inspected.
A restart is not authorized. [Native identity checks](nawa-native-identity.md)
continue independently without issuing Docker commands. No Docker restart, reset, global prune, merge or deployment was performed.

If an operator later authorizes and completes recovery: rerun preflight, inspect retained immutable images,
rebuild/verify the database candidate from the pinned helper inputs, then execute
the actual private NAWA database/restore journey and complete-image rescan.
The [database candidate guide](nawa-database-runtime-refresh.md) retains its public
SQL-fixture acceptance; that result does not establish private NAWA integration.
Use a scratch volume with enough capacity and retain only sanitized receipts.

The expected private workload revision remains pinned by the existing contract;
its business logic stays in NAWA. The API/worker advisory findings, trusted
provenance, production identity/storage/network/TLS, Azure ownership/plan/cost
and independent release acceptance remain pending.
