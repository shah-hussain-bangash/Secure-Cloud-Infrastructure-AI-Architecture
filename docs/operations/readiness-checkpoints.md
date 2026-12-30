# Restart-safe local readiness checkpoints

Native follow-up: [Windows/Linux execution evidence](native-readiness-platforms.md) now verifies the observer, CLI and lock behavior on hosted native runners. Windows ACL/reparse-point isolation and the user workstation remain separate acceptance work; the dated Linux results below retain their original source.

The finite observer can now preserve its last committed incident state with `--state-file`. It retains the active flag and cumulative incident/sample counters, then resumes as **unknown** with no success/failure streak. Recovery requires two newly validated healthy samples under the default policy. A healthy sample collected before restart cannot clear the incident afterward.

This is local diagnostic state, not notification delivery, a durable incident ledger, a distributed lock or a release decision. Without the option, the previous process-local behavior remains. The state engine itself performs no disk I/O; the optional host wrapper commits checkpoints after observations.

## Run and resume

With the updated dashboard running, use a second terminal from the repository root:

```powershell
.\.venv\Scripts\python.exe -m scripts.observe_readiness --origin http://127.0.0.1:8918 --samples 5 --interval 1 --state-file .local\readiness-state.json --output .local\readiness-run-001.json
```

For the next run, keep the same state file and use a new output journal such as `readiness-run-002.json`. Add `--token-file <private-local-file>` in bearer mode; token values are never arguments or checkpoint fields. Loopback-only target validation, blocked redirects/proxies and all prior probe rules still apply. Output journals cannot share the checkpoint or lock-file path.

The checkpoint binds the canonical loopback origin, fixed readiness path and exact thresholds. A different target/policy, unsupported version/field, malformed or oversized state, impossible counters, invalid response-ID window or non-private POSIX file is rejected before probing. The previous bytes are preserved; invalid state never silently becomes a new healthy observer. Review/reconcile any existing incident before choosing a fresh state file. There is no force-reset option.

Only four engine fields persist: active flag, cumulative samples, opened count and resolved count. A bounded window of up to 120 response IDs also persists so recent cached/repeated responses cannot count as fresh recovery samples across runs. The file stores no tokens, subjects, request/response bodies or exception messages. The target origin and response IDs are operational metadata: keep these files private and out of Git. Do not interpret these checks as authentication of an operator-managed file.

## Storage and concurrency contract

The wrapper holds a nonblocking OS lock on a private sidecar for the entire finite run. A cooperating second observer fails instead of racing the first. The sidecar is deliberately retained: removing/recreating a locked inode could split writer ownership. OS process exit releases the lock; a leftover sidecar is not a stale lock and should not be manually deleted while an observer is running.

Each accepted observation is staged in the same directory, file-flushed, atomically replaced and followed by a parent-directory fsync on POSIX. Replacement failure preserves the prior committed state. Resume validates the file and reconstructs a new state engine; it never restores a stale consecutive-sample streak. Single-file atomic replacement does not make the separately written journal and checkpoint one transaction. A process killed during journal writing can leave an incomplete journal; require valid JSON and `completed=true` before accepting it.

Files are regular/private and opened without following symlinks where the OS supports that flag. POSIX permissions are checked. Windows uses the standard `msvcrt` byte lock; its ACLs and native runtime behavior need separate operator acceptance. Hosted execution here tests Linux/POSIX only. Advisory locks protect cooperating writers; trusted directory ownership, local access, storage reliability, encryption and backup remain operator responsibilities. Fsync calls and a killed-process test do not establish host/power-loss or remote-filesystem recovery guarantees.

The wrapper marks checkpoint-backed reports `persistent=true` and includes `checkpoint_resumed`/`checkpoint_committed`. Those describe local checkpoint configuration/last commits, not delivery guarantees. Emitted local transitions, journals and counters are not an exactly-once external incident feed. Credentials are read once per run; expiry/access denial stays unknown and cannot resolve an active incident.

## Acceptance

The core tests reconstruct an active incident, discard old healthy streaks, reject inconsistent counters and protect state copies. Host tests use real temporary files, failed atomic replacement, a killed owned writer process, lock contention, recent-response replay across runs, permissions/symlinks and separate actual CLI processes against an owned loopback fixture.

```bash
python -m unittest tests.test_readiness_alert scripts.test_readiness_observer scripts.test_readiness_checkpoint -v
python -m scripts.verify_postgres_container --image securecloud-postgres:check --output .local/checkpoint-lab/run-001.json
```

The PostgreSQL image lab additionally writes and reloads an active checkpoint after its first healthy recovery sample. A new engine must remain active/unknown, require two new healthy samples and preserve the original incident counter. This is actual disk/reconstruction inside the harness process; the separate host tests exercise process exit and actual CLI restart. All original authorization, data/sequence/audit/receipt, new-write/retry, alert-transition, response/log, fresh-container restore and cleanup checks remain mandatory. Private checkpoints/sidecars are removed with the lab's owned scratch directory and are not uploaded.

| Priority | Remaining acceptance |
| --- | --- |
| 1 | Reviewed supported remediation and passing unchanged OS/functional gates. |
| 2 | Azure target/owner, inventory, provider plan and separate deployment authorization. |
| 3 | Approved telemetry/incident destination, retention/access controls, delivered alerts and independent recovery acceptance. |

No cloud resource, shared service, merge, notification or deployment is authorized by this checkpoint feature.

## Recorded hosted result

Source `a402b633cfe2af36ad1f786a12df87b035460840`, executed PR merge `72e8a0e5de9a365d83a9500945e48abb22f83378`, passed [image run 52717908987](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/52717908987): **80 container checks**, **423 networkless application tests with no skips**, 197 selected runtime files and 30 host entry-point/observer/checkpoint tests. Those host checks include seven new checkpoint tests with actual process/CLI and temporary-file execution. [Browser run 52717909060](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/52717909060) passed **686 checks** on Chrome 159.0.8154.58 / Playwright 1.62.0 across six widths.

The active database incident was saved after one healthy sample, loaded into a new engine as unknown/active and resolved only after two new healthy samples. Across the full controlled workload, 16 observations produced exactly two opened/two resolved incidents and 43 response/log matches. All nine tables, sequence/audit/receipt behavior, new writes/retries, fresh-container restoration and cleanup passed. The [sanitized receipt](../../evidence/readiness-checkpoints-20261230.json) binds tested source, exact images, helper hashes, artifact digests, counts, resource limits and acceptance boundaries. No raw checkpoints, journals, tokens or row contents were published.

These are Linux/POSIX functional observations under one-CPU, 512-MiB, 128-PID container limits; runner hardware was not separately measured. They do not establish native Windows ACL/locking acceptance, power-loss recovery, remote-filesystem semantics, distributed incidents, delivery or production durability. The harness's state reconstruction and the host tests' actual process restart are separate evidence paths. Both fresh OS gates remain failed; vendor/APT follow-ups and official base observation completed without granting exceptions. Azure target/owner and real deployment/telemetry acceptance remain pending. Later documentation/evidence-only changes leave the tested source and harness unchanged.
