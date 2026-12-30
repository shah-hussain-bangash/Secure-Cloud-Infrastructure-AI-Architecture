# PostgreSQL image recovery exercise

The [container verifier](../../scripts/verify_postgres_container.py) now exercises a
logical backup and fresh-container restore using the existing SecureCloud synthetic
application image. This extends [the image profile](postgres-container-profile.md).
It is separate from NAWA, Azure deployment and the earlier native-engine lab.

30 December extension: [failed configuration rollout and recovery](postgres-config-rollback.md) now precedes this restore exercise, with table/sequence, authenticated behavior, audit/receipt and new-write checks. The dated 22 December results below retain their own workload and revision.

## Acceptance criteria

The lab must finish all of these steps, with every check true and owned resources removed:

1. Build the hash-locked PostgreSQL application image; require exact source/package
   inventory and the existing authenticated restart/outage behavior.
2. Create a generated case, retry receipt, draft, independent review and audit history.
3. Stop the source application to quiesce this serial workload; capture all nine
   application tables in memory. Create a custom-format logical dump and copy it
   into the verifier's private temporary directory.
4. Remove only the source application/database container IDs created by this run,
   including their ephemeral database data.
5. Create a different database container from the pinned database image. Confirm
   it has no application tables. Provision the generated lab login again; cluster
   roles and passwords are outside the logical database backup.
6. Require rejection of an invalid synthetic archive; verify the good archive's
   copy hash; restore in one transaction with error-stop as the application role.
   Ownership/ACL/comment metadata are excluded. A copy hash alone is insufficient.
7. Compare every row/value across all nine tables before application startup.
   Start the same inspected application image ID and verify authenticated readiness,
   anonymous denial, viewer write denial, the original retry response and audit parity.
8. Confirm startup/replay preserved restored contents. Write a new case with a
   distinct ID and retry it successfully, exercising restored sequence/receipt state.
9. Remove all remaining owned containers and the private host directory. Publish
   only the aggregate report; backups, keys, passwords and table data stay private.

The verifier accepts an application image selector and a new report path. It has
no database URL, restore-file or existing-container input. Source/target containers
use generated IDs tracked in memory; no prune operation or operator database is used.
The image selector resolves once to an image ID used for both application instances.
Invalid-archive testing checks format rejection, not all forms of corruption.

## Reproduce

Use Linux amd64, Python 3.12 and Docker with the existing hashed-wheel setup and
two image builds from [the profile guide](postgres-container-profile.md). Then:

```bash
python -m scripts.verify_postgres_container --image securecloud-postgres:check --output .local/postgres-recovery/result-001.json
```

Use a new result path. No cloud account or existing database is needed.
The existing PostgreSQL profile workflow runs the exercise on hosted runners.
Its artifact allowlist retains only dependency, SQLite/image and advisory summaries,
never the private backup directory or Docker filesystem.

Both database/application pairs use the existing one-CPU, 512-MiB, 128-PID limits;
only the recovery pair remains after source removal. PostgreSQL uses disposable
tmpfs, and only HTTP is published to a random loopback port. The application shares
its database container's network namespace. This test topology and disabled SQL
TLS are limited to the disposable lab.

## Measurements and limitations

The report records the Git revision, actual application image ID, pinned database
image, input hashes, per-table row counts, checks and measured intervals:

| Interval | Start and finish |
|---|---|
| logical_backup_and_private_copy | Before pg_dump through private host copy |
| logical_restore_command | Before through completion of pg_restore |
| source_database_removal_to_verified_recovery | Before source DB removal through restored authenticated checks, new write and retry |
| application_quiesce_to_verified_recovery | Before source app stop, including backup, source removal and all recovery checks |

These are observations for one generated workload, not RTO/RPO, uptime or service
objectives. No acknowledged writes are issued after quiescing; this does not
exercise in-flight loss, an abrupt crash during a transaction or continuous traffic.

The private host copy survives removal of the source containers, enabling this
logical restore. It is deleted at exercise end. This is not durable off-host backup,
persistent-volume recovery, host/region loss, encryption/key recovery, PITR, managed
database recovery or a retention-policy test. Removal is logical cleanup, not a
secure-erasure claim. A real backup design still needs independent access controls,
separate failure-domain storage, lifecycle rules and exercised restore permissions.

The runtime login can initialize its dedicated schema; migration/runtime privilege
separation is still pending. Synthetic pinned-key tokens do not establish enterprise
identity lifecycle. No NAWA images, live models, cloud provider, paid service or
production data are involved. Historical OS release findings remain unresolved.


## Observed hosted recovery

[Tested revision 188740a](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/commit/188740a4b6aaf9d4fa56e69481951f607c535e4e)
passed [run 51003957800](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/51003957800) on 22 December 2026:
**37 image checks**, 12 offline startup/adapter tests, both runtime builds, dependency
verification and the existing SQLite image checks. The separate Python advisory
snapshot assessed 22 locked distributions and reported zero known records at scan
time; this does not clear OS/native-library findings.

The source workload contained one case/receipt, one draft, one draft decision,
two review-actor rows, two history rows and the associated workspace/actor bindings
across all nine tables. All row values matched after restore and remained unchanged
through application startup and receipt replay. Anonymous access and viewer writes
were denied; original audit/receipt parity and a new write/retry passed.

| Observed interval | Seconds |
|---|---:|
| Logical dump and private host copy | 0.111 |
| Restore command | 0.072 |
| Before source DB removal through verified restored behavior and new write/retry | 2.788 |
| Before source app stop through the same verified recovery | 3.262 |

Environment: GitHub hosted Ubuntu 26.04.1 x64, Python 3.12.16, PostgreSQL 18.7
(Debian 18.7-1.pgdg12+5). Runner image ubuntu-26.04 version 20261214.36.1.
The configured per-container limits are described above; underlying CPU/RAM/disk
performance was not measured. Both source containers were removed before recovery;
the recovery containers and private host directory were removed at completion.

[Sanitized revision-bound results](../../evidence/postgres-image-recovery-acceptance.json)
include the exact application/database image IDs, inputs, checks, row counts and
timings. [Baseline demo run 51003957677](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/51003957677)
also passed 392 application tests, six adapter checks and 38 native PostgreSQL lab
checks at the same revision. Those native lab checks are separate from this image
restore result. No backup, token, raw table content or private key is published.

References: PostgreSQL 18 [logical backups](https://www.postgresql.org/docs/18/backup-dump.html)
and [pg_restore](https://www.postgresql.org/docs/18/app-pgrestore.html);
Docker [tmpfs lifecycle](https://docs.docker.com/engine/storage/tmpfs/).
