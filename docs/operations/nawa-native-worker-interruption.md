# Current-source worker interruption verification

The private repository already contains a genuine Linux/PostgreSQL natural-expiry
rehearsal at `6ab697b` (recorded 30 November, 301.194s crash-to-ready). That evidence
remains historical. This replay verifies the current worker/schema and locked
environment on Windows with a runner-owned PostgreSQL 18 cluster; it does not
introduce a new recovery algorithm or assert a newly discovered application defect.

[Current receipt](../../evidence/nawa-worker-interruption-20261223.json) ·
[Private test, PR #63](https://github.com/shah-hussain-bangash/nawa-document-intelligence/pull/63) ·
[Source/scope contract](../../workloads/nawa/postgres-worker-acceptance.json).

| Controlled action | Acceptance |
|---|---|
| Queue a synthetic bilingual TXT through authenticated API | Stored queued document, inline processing disabled |
| Hold only the first worker before parser launch | Processing token, first attempt and future lease committed before the marker |
| Force-stop its owned process tree | Actual process exit; no already-running parser is orphaned at this fault boundary |
| Start the unchanged replacement worker module | Heartbeat advances while the live claim, token, version and attempt count stay unchanged |
| Wait for natural lease expiry | No database timestamp edits, mocked clock or shortened lease |
| Recover through the actual text parser | Second attempt publishes ready text, clears token/lease, returns original bytes and records one successful processing audit |
| Complete and clean up | Queue drains; owned workers exit; owned document data, temporary state and the native cluster are removed |

The historical fixture/helpers are reused from their owning repository. Application
code, migrations and dependency pins stay unchanged. The public infrastructure
repository owns source selection, cluster lifecycle and sanitized evidence.

## Reproduce

Use an authorized clean private checkout at `c892057d2216a547ed2ff359932d4f494a3fabcb`
and the existing hash-locked Python 3.12 environment:

```powershell
& "<locked-venv>/Scripts/python.exe" -B -m scripts.verify_nawa_pg_identity --acceptance worker-interruption --source "<clean-private-checkout>" --bin-dir "<reviewed-postgres-18-bin>" --scratch "<private-scratch>" --output .local/worker-interruption/results.json
```

Expect approximately five minutes because the source lease is 300 seconds.
The runner accepts no existing database URL. Fresh migration uses only the
disposable cluster's administrator; application/worker connections use its DML
role. Child worker environments omit observer credentials and inherited model/
cloud configuration. This is configuration separation, not an OS sandbox.

The test uses exact owned Popen handles/PIDs for cleanup: taskkill tree termination
on Windows, separate process-group handling on POSIX. The current execution
qualifies the Windows path only. The first fault hook has a 15s watchdog, and
the overall private test command has a 420s bound; shared services are never targeted.

## Recorded run

- Verifier: `bd3aae833a16fe2aec88118106a972e262acb9f7` (clean checkout).
- Application remains `3965fd12d1e3aba82e8a95b7e34ea5784fc58bd0`.
  The test-only candidate depends on private #62; public #31 depends on #30.
- Windows 11 build 26300, Python 3.12.15, PostgreSQL 18.6, 64 matching platform
  lock versions; offline dependency checks pass. Installed binary hashes are
  recorded without publisher-signature verification.
- 24 visible logical CPUs; 16 MiB PostgreSQL shared buffers and 24 connections.
  Configured runtime statement/lock limits are 15s/8s. Native CPU/memory quotas
  and storage/throughput performance measurements are absent.
- Observed **301.156s** crash-to-ready and **2.025s** from first eligible integer second to ready; total driver **316.672s**. The test sampled the still-live claim 585 times without editing its timestamps.
- The same verifier also passes the [six OIDC ordering cases](../../evidence/nawa-worker-identity-regression-20261223.json)
  and [three-stage logical restore](../../evidence/nawa-worker-restore-regression-20261223.json).
- [Implementation hosting CI](https://github.com/shah-hussain-bangash/Secure-Cloud-Infrastructure-AI-Architecture/actions/runs/51312314891)
  passes 78 public unit checks plus separate scanner/proxy fixtures at merge
  revision `894eca3e4225313d0f88dfea4565ba87f5696542`. Windows passes 70
  and skips eight Linux process-group checks. Receipt-binding tests added later
  have their own revision/results. Public CI retrieves no private application source.

## Operational judgment and limits

The five-minute lease and two-second polling interval are unchanged source values.
A shorter lease could overlap a valid parser execution, whose configured timeout
is four minutes; tuning requires workload and concurrency evidence. This test
checks both process state and heartbeat progress. A fresh heartbeat alone is not
proof of a live process.

The observed interval is one synthetic local crash-to-ready result, not a
production RTO, uptime claim, exactly-once processing guarantee or capacity result.
Only interruption **before parser launch** is exercised. Mid-parser/host loss,
multiple queued jobs, exhausted retries, cloud rescheduling, production identity
and alerts retain separate acceptance requirements.

Authentication is demo mode; model/retrieval are extractive/lexical. Original
bytes and parsed text are verified with actual application code, without a model
provider or external issuer/TLS handshake. Native PG18 does not qualify the
selected PG17.12 image. One existing LangGraph deprecation warning is retained.
Raw worker logs and JUnit stay private; only sanitized observations/hashes are published.

A [fresh read-only runner check](../../evidence/nawa-runner-recheck-20261223.json)
passed scratch free-space and write/remove checks, but docker version exceeded
its ten-second bound. Internal Docker storage was not re-tested, and no service
was restarted or stopped.

Next: selected-container/private workload recovery on an available isolated
runner. The local Docker fault, private jobs failing before runner steps,
image advisory/provenance gates, Azure ownership/inventory/plan/cost acceptance
and authorized deployment remain open in the [backlog](deployment-readiness.md).
