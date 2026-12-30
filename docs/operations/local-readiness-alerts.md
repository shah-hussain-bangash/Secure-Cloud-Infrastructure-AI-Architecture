# Local readiness alerts and recovery transitions

The observer runs outside the application so an application exit does not discard its active incident. It reads the existing readiness contract and records local transitions. It neither controls a service nor sends a notification. An alert resolution qualifies this narrow readiness signal; the separate application/data recovery checks still must pass.

## Policy and scope

Two consecutive failures (`not_ready` or `unreachable`) open one incident. Further failures do not open duplicates. Two consecutive validated healthy observations resolve an active incident; initial health does not invent a recovery. A single healthy observation during an incident is `recovering`, with `alert_active=true`.

Authentication denial, unexpected status, malformed/oversized/contradictory JSON, missing correlation ID and a repeated response ID are `unknown`. Unknown observations break consecutive streaks and preserve an existing active incident. They do not establish service health or clear an incident. The CLI retains at most 120 observations/IDs; the state engine stores counters and current state, not an unbounded incident history.

Only explicit `http://127.0.0.1:<port>` origins with ports 1024–65535 are accepted. The route is fixed to `/api/operations/readiness`; proxy use and redirects are disabled. Tokens cannot be forwarded to a redirect destination. No remote/cloud URL, arbitrary request path, body, POST or service-control operation is accepted. Extra response content never authorizes an action.

The transport accepts matching 200/healthy or 503/unready contracts with exactly the three boolean prerequisite checks. It retains normalized failure-check names, status and server request ID, not response content, credentials, raw errors or target URLs. Missing/wrong types and duplicate JSON keys cannot look healthy. Socket I/O timeout and a 64-KiB body bound apply; this is not a hard end-to-end deadline against a slow streaming server. Probe count is finite, not continuous monitoring coverage.

Thresholds and sampling intervals are configurable lab policy, not accepted service objectives or outage-duration guarantees. State is in the observer process; restarting that process begins `unknown` and does not reconcile prior incident journals. There is no durable alert store, scheduler, notification delivery, distributed aggregation, retention service or on-call ownership record. The local operator remains responsible for reviewing the result.

## Run locally

Keep the existing dashboard running on port 8918. In a second terminal from the repository root:

```powershell
.\.venv\Scripts\python.exe -m scripts.observe_readiness --origin http://127.0.0.1:8918 --samples 5 --interval 1 --output .local\readiness-001.json
```

Use a new output path. CLI exit 0 means a completed run ended healthy; exit 2 means incomplete/pending/unknown/active state; exit 1 means execution or configuration failed. An interrupted or partial file is not an accepted result. The output is created exclusively with owner-only mode on POSIX. Windows ACLs and later file retention remain operator responsibilities.

For bearer mode add `--token-file <private-local-file>` containing a disposable viewer token. There is no token argument. POSIX group/other-readable token files and oversized/invalid values are rejected. Do not commit or upload token files. The token is read once; expiration/access denial becomes unknown and does not trigger an unauthenticated fallback. This is not IdP refresh, revocation or production identity acceptance.

The finite journal contains timestamped observations, normalized failure reasons/checks, diagnostic IDs, transitions and the final state. Only reviewed aggregate evidence from the disposable lab belongs in Git. Report `completed=true`, the final state and the full check outcomes before interpreting a run; file existence alone proves nothing.

## Operator actions

| Observation | Investigate | Next action |
| --- | --- | --- |
| not_ready / database_query | Database reachability using the response correlation ID and owned runtime diagnostics | Restore the approved dependency/configuration; verify application and data behavior separately. |
| not_ready / required_tables | Database/schema selection and the reviewed migration contract | Escalate for an authorized migration/restore; the observer never creates or repairs tables. |
| not_ready / reference_environment | Reference version comparison | Restore reviewed dependencies and rerun validation. |
| unreachable | Known local process, listener and configured port | Apply the approved local recovery runbook; this does not diagnose a particular dependency. |
| access_denied / unknown | Disposable viewer credentials and expiry | Correct probe access without disabling application authentication. Existing incident stays active. |
| invalid_response or repeated_request_id / unknown | Correct source/endpoint, response contract and stale/cached responses | Correct the probe path/version or caching behavior; do not infer recovery. |

## Acceptance and reproduction

Eight state-engine tests cover thresholds, initial health, duplicate suppression, recovery, unknown interleaving, invalid input, restart semantics and snapshot isolation. Eleven host-side transport/CLI tests cover owned loopback HTTP, contract bounds, access denial, redirects, proxies, sanitized failure, finite/interrupted sampling, repeated IDs, private output and overwrite protection.

```bash
python -m unittest tests.test_readiness_alert scripts.test_readiness_observer -v
python -m scripts.verify_postgres_container --image securecloud-postgres:check --output .local/alert-lab/run-001.json
```

Use the existing hash-locked image setup on Linux amd64. The PostgreSQL lab keeps one observer while it pauses its owned database, tests an invalid observer token, recovers the database, removes its owned application, attempts the rejected configuration and restores the previous configuration. It requires exactly two opened/two resolved incidents, no duplicate events, active state retained through failed probe access and app replacement, and valid response/log correlation. Sampling is paused for the planned backup/restore; subsequent health does not invent another recovery event. Existing nine-table/sequence/audit/receipt, new-write/retry, restore and cleanup checks remain mandatory.

Local unit/HTTP-fixture success is distinct from actual container execution and cloud deployment. Hosted evidence must bind the tested source, image identities, sampled counts, transitions, resources and remaining gates. No external alert destination or deployment is authorized by these results.

| Priority | Remaining acceptance |
| --- | --- |
| 1 | Reviewed release remediation and unchanged fresh OS/functional gates. |
| 2 | Confirmed Azure target/owner, inventory and provider plan; separate deployment authorization. |
| 3 | Approved telemetry/alert destination, access/retention, durable incident lifecycle and exercised delivery/recovery on that target. |
