# Failed configuration rollout and recovery

## Scope and acceptance

The existing PostgreSQL image lab now attempts a replacement with the wrong workspace binding, then returns to the previously inspected image and original configuration. This is a serial, interrupted configuration rollout against one owned synthetic database. It does not test a different image version, schema downgrade, zero-downtime deployment, Azure or NAWA.

The verifier must establish all of these outcomes before reporting success:

1. Populate all nine application tables with generated case, receipt, draft, review and audit data; retain table values and sequence metadata in memory.
2. Remove only the source application created by this run. Start the exact inspected application image with a different workspace ID against the same owned database.
3. Require the replacement to exit nonzero with the specific workspace-binding rejection. A timeout, OOM kill or unrelated crash does not qualify. Observe that authenticated readiness is absent, then compare every table value and sequence with the pre-rollout state.
4. Remove the failed owned replacement. Recreate the previous image with the original configuration and require authenticated readiness, disconnected providers, anonymous denial and viewer write denial.
5. Replay the original request receipt, compare its audit history, all nine tables and sequence metadata. Then create a new case with a different ID and verify retry-safe behavior.
6. Continue the existing logical backup/source-container loss/fresh-container restore exercise, including the new post-rollback write. Remove the run's owned containers and private scratch directory; publish only aggregate results.

The harness pins an image selector to its inspected image ID before any application instance starts. It accepts no database URL, backup or existing-container input. The ownership guard allows removal only of container IDs created by this invocation. Original configuration and generated keys/passwords remain in memory/private temporary files; report fields contain no credential, token, DSN, row data or raw container logs.

## Reproduce

Use the existing [PostgreSQL image setup](postgres-container-profile.md) on Linux amd64 with Python 3.12, Docker and the pinned database image:

```bash
python -m scripts.verify_postgres_container --image securecloud-postgres:check --output .local/config-rollback/run-001.json
```

Use a new output path. The existing `PostgreSQL image profile` workflow builds both profiles and executes this verifier on an ephemeral hosted runner. Local syntax/entry-point tests do not substitute for that Docker execution. Report `configuration_rollback.verified`, every named check, cleanup and the later restore result must all pass.

`observed_seconds.failed_configuration_rollout_to_verified_recovery` starts before removing the good application and ends after restored authentication, data/audit/sequence comparison and a new write/retry. It includes fault detection, candidate removal and application recreation. The lab intentionally has downtime. One CPU, 512 MiB and 128 PIDs are configured per container; these are resource limits, not capacity results. Timing is an observation on that runner, not an RTO/SLO. No numeric target is claimed.

## Prioritized remaining work

| Priority | Outcome | Acceptance |
| --- | --- | --- |
| 1 | Qualify a release remediation candidate | A reviewed candidate must pass the unchanged OS gates and functional/recovery checks. Do not waive or suppress findings to report green. |
| 2 | Establish the Azure target and owner | Authorized target scope, inventory and an accepted provider-generated plan capture, followed by separate deployment authorization. |
| 3 | Exercise image-version and schema compatibility | A separately reviewed compatible image pair, explicit migration/rollback contract and verified application/data behavior; this same-image configuration exercise does not qualify that outcome. |
| 4 | Repeat on the authorized reference deployment | Authenticated request, observable failure and recovery with controlled identities/data and accountable acceptance. |

## Release findings reviewed before this change

[Run 52703678300](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/52703678300) at reviewed source `54894e4b7233aecd118450b4b8907ad13e43a6ff` executed merge `57263d028451ec4254e6906727db2d30e53f2c42`. Each public reference profile reported 237 package/advisory matches: 53 HIGH, 33 UNKNOWN, 80 MEDIUM and 71 LOW; no CRITICAL or scanner fixed-version matches. The 86 blocking matches cover ten source packages. Each profile's authenticated APT review found all 23 selected binaries equal to their configured candidates, with zero newer candidates. The official Python tag selected the same Linux/amd64 manifest as the current pin.

This observation identifies no update from those configured indexes or official tag; it does not prove no remedy exists elsewhere or establish exploitability. [Retained review receipt](../../evidence/release-review-20261230.json) binds the downloaded artifacts and exact images. Existing OS policy, image pins and exceptions remain unchanged. The rollback lab is independent work while release remediation and cloud acceptance remain blocked.

## Observed hosted result

Reviewed implementation `267ae247103578c4e7f51cbcd89e91265acfc461` / executed PR merge `3cc9a1e5a31272504508461cfbc41020eaa052d4` passed [run 52705150352](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/52705150352): **57 PostgreSQL image checks**, the 12 entry-point/timeout checks and **401 networkless SQLite image tests**, with no skips. The existing application and offline contract workflows also passed. [Sanitized receipt](../../evidence/postgres-config-rollback-20261230.json) binds the actual image IDs, tested source, helper hashes, artifact digest, resources and every named outcome.

All nine tables and one sequence matched after rejection and again after recovery. The original request receipt and audit matched; anonymous access/viewer writes remained denied. A new post-rollback case and its retry succeeded and were included in the later successful fresh-container restore. Owned containers and private scratch files were removed.

| Measured interval on this runner | Seconds |
| --- | ---: |
| Before good-app stop through wrong-configuration rejection and verified recovery/new write/retry | 2.698 |
| Before source database removal through fresh-container restored behavior/new write/retry | 2.653 |

These measurements describe the generated workload under the configured resource limits, with runner hardware not separately measured. They are not service objectives. OS release findings remain blocking; no cloud deployment or approval occurred. Later documentation/evidence-only commits do not modify the tested harness or runtime bytes.
