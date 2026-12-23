# Native NAWA identity lifecycle acceptance

**19 selected actual-source identity/access tests passed without skips** in an
isolated native run. Eight new tests in
[private NAWA PR #60](https://github.com/shah-hussain-bangash/nawa-document-intelligence/pull/60)
cover session lifecycle behavior that lacked a dedicated back-channel logout
suite. Eleven existing callback and access checks were replayed with PyJWT 2.15.1.
No runtime application defect is asserted; this closes a verification gap.

[Sanitized receipt](../../evidence/nawa-native-identity-20261223.json) ·
[Reviewed test contract](../../workloads/nawa/identity-acceptance.json) ·
[Native verifier](../../scripts/verify_nawa_identity.py).

## What was exercised

| Actual application behavior | Controlled verification |
|---|---|
| Production-settings session cookie | Secure, HttpOnly, SameSite=Lax, path / and Max-Age 28800; demo sign-in and API docs disabled |
| Local logout | Session row deleted; the old cookie cannot authenticate |
| Session expiry | A committed past expiry timestamp is rejected; no eight-hour wait or clock manipulation |
| Access removal | Deactivating the disposable database user blocks its existing session |
| Back-channel logout | Valid provider notifications revoke matching sessions and preserve other sessions; repeat notifications remain safe |
| Logout ordering | A notification received before callback prevents that provider session being reissued; a fresh provider session can sign in |
| Provider outage | Sign-in returns unavailable and creates no session |
| Existing source regressions | Callback claim/state checks, unauthenticated access, CSRF/origin checks, tenant boundaries and production configuration |

The application routes, database session logic and established PyJWT verification
run unchanged. Discovery, token exchange and JWKS responses come from an
in-process HTTPX fixture with ephemeral keys. The new suite disables real HTTP
transports. HTTPS-origin TestClient requests exercise cookie configuration but
perform no TLS handshake. The fixture does not establish external issuer,
browser, key-rotation, enterprise provisioning or provider-delivery acceptance.

Access removal directly commits the test user's database state, not an enterprise
directory/admin workflow. Session expiry uses stored timestamps. Logout ordering
is sequential SQLite execution, not concurrent PostgreSQL/cluster acceptance.
Membership reactivation and already in-flight requests remain outside the result.

## Source and environment binding

- Application source: `3965fd12d1e3aba82e8a95b7e34ea5784fc58bd0`.
- Private test-only candidate: `577a7ea163db2da7aea3f3d8514ce362f7266c73`.
  Its only change is the reviewed added test file; runtime, schema and locks match.
- Tested infrastructure: `6d5825350c5bfe83d429ec5d0a3da44823b2286d`.
- Windows 11 build 26300, Python 3.12.15, SQLite 3.53.1,
  PyJWT 2.15.1, pytest 8.4.2; 24 visible logical CPUs.
  Native CPU/memory limits are not applied; memory/storage performance was not measured.

The deployment contract stays at its original application revision. A separate
identity-test contract pins the test candidate, its parent, added-file blob,
selectors and expected count. The verifier rejects unrelated changes, dirty
source, wrong blobs/selectors, failed/skipped tests or a changed count.

The dedicated environment was installed using the development lock's required
hashes. All **64 installed distribution versions** match the actual platform's
lock projection; offline dependency-edge checks passed. This checks installed
metadata, not package file contents, signed provenance or advisory clearance.

The runner allowlists OS environment fields, replaces home/temp/database paths,
omits inherited cloud/model credentials, disables automatic pytest plugins and
Python bytecode and pytest cache writes, and removes its owned temporary application/provider data.
Private diagnostics and JUnit stay in restricted scratch; only their sanitized
summary/hash is published. This is not an OS sandbox against arbitrary test code.
One existing LangGraph deprecation warning remains unsuppressed.

Driver elapsed **19.923 seconds** includes environment inspection and the selected
test run. It is not authentication latency, throughput, uptime or recovery RTO.
No real documents, external model, provider credentials or live cloud account
were used.

## Reproduce with authorized private-source access

Use new private environment/scratch paths and a clean checkout at the test SHA:

```powershell
$privateSource = "<clean-private-checkout-at-577a7ea>"
$environmentRoot = "<new-private-venv-directory>"
uv venv --python 3.12 $environmentRoot
$python = Join-Path $environmentRoot "Scripts/python.exe"
uv pip sync --python $python --require-hashes (Join-Path $privateSource "portal/requirements-dev.lock")
python -m scripts.verify_nawa_identity --source $privateSource --python $python --scratch "<private-scratch-directory>" --output .local/identity-review/results.json
```

The public repository's tests validate source/selector rejection, environment
scrubbing and strict JUnit acceptance without retrieving private source or
deployment credentials. The private Portal reference job still fails before runner steps;
its cause is unresolved, and no full private-suite/hosted acceptance is claimed.

## Operational status and next work

The operator chose to keep shared Docker services running. This native verification issued
no local Docker command or service restart. No merge, registry push, paid-service
creation or deployment occurred; existing hosted checks use isolated runners. The earlier unresponsive-engine observation remains a separate
[runner limitation](nawa-runner-readiness.md).

Subsequent [native PostgreSQL ordering acceptance](nawa-postgres-identity.md)
passes six controlled callback/logout orderings on PostgreSQL 18.6. This earlier
SQLite receipt remains unchanged. Next: actual selected-container integration and
a real approved issuer, TLS and identity lifecycle. Complete NAWA container/database-candidate integration, infrastructure
advisory gates, trusted provenance and Azure owner/plan/cost acceptance remain open.
The earlier public database candidate's zero-blocker result does not change those gates.
