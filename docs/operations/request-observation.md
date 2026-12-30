# API request correlation and content-free events

API responses now carry a server-generated `X-Request-ID`. Incoming IDs are ignored. Each API request gets a fresh random identifier, including anonymous denial, forbidden access, validation errors, unready responses and unhandled pre-header failures. The identifier is diagnostic data; it never authorizes a request, changes a role or establishes a trusted caller.

## Enable and inspect

Both reference Docker profiles enable `SECURECLOUD_API_LOGGING=true` and run Uvicorn with `--no-access-log`. Local Python execution defaults to logging disabled; correlation response headers remain available. To enable the JSON events on the user's local dashboard:

```powershell
$env:SECURECLOUD_API_LOGGING = "true"
.\.venv\Scripts\python.exe -m uvicorn securecloud.app:create_app --factory --host 127.0.0.1 --port 8918 --no-access-log
```

The setting accepts exactly `true` or `false`; an invalid setting stops startup before database creation. Logging can be disabled without removing response IDs. The dedicated `securecloud.requests` logger writes JSON messages to stderr, with one handler across app factories. An explicitly preconfigured logger's handlers are respected. No remote logger, credential, exporter or additional service is introduced.

Request a health response and inspect `X-Request-ID`, then find the same value in the JSON event. Repeat with an authenticated API call; a token is still required in bearer mode. The event has exactly seven fields:

| Field | Meaning |
| --- | --- |
| event | `api_response_headers` or `api_pre_header_failure` |
| observed_at | UTC application wall-clock time at headers/failure observation; not clock synchronization evidence |
| request_id | This server's identifier, also returned in the response |
| route_template | Declared route such as `/api/cases/{case_id}/drafts`, or fixed `unresolved` |
| method | A fixed supported HTTP method or `OTHER` |
| status | Response status; inferred 500 for an unhandled pre-header failure |
| header_duration_ms | Application time through response headers/failure, rounded to milliseconds |

No actor or body field is added. Standard log collectors may attach a separate ingestion timestamp.

No raw paths, queries, headers, tokens, subjects, case IDs, request/response bodies or exception messages enter these events. Existing aggregate metrics retain their bounded route labels and exclude the metrics endpoint itself; request logs may observe it. Static file requests are not logged by this component. Docker profiles disable the ordinary Uvicorn access line to avoid duplicating raw request URLs.

Unhandled API errors receive a generic JSON 500, a correlation ID and `Cache-Control: no-store`. The server still receives the exception through the established error middleware. This content-free contract applies to these JSON events; server exception traces and external proxy/library logs have separate behavior and need separate deployment review. Startup failures before an HTTP request have no request ID.

The duration is not body completion or network latency. Streaming failures after headers remain outside this observation. Emission is best effort: sink errors do not change a successful API result into a retry. No durable delivery, queue, log shipping, retention policy, alerting, distributed tracing or multi-worker aggregation is claimed. Set deployment retention/volume/access controls before using external telemetry.

## Acceptance and reproduction

Ten focused tests cover generated IDs, ignored incoming IDs, fixed route/method labels, private data exclusion, 401/403/503/500 responses, opt-out, bad configuration, sink failure, concurrent correlation and handler deduplication. The full application suite remains a separate check.

The existing PostgreSQL container verifier now captures real response IDs and privately matches their statuses to JSON events at three checkpoints: before the failed rollout (including the database-outage 503), after configuration recovery, and after fresh-container restoration. It checks that generated query/header/body sentinels, passwords and issued tokens do not appear in captured container logs. Only match counts and check outcomes are retained; raw logs and issued tokens are not published. Existing authentication, data/sequence comparisons, new-write/retry and cleanup checks must still pass.

```bash
python -m unittest tests.test_request_observation tests.test_operations -v
python -m scripts.verify_postgres_container --image securecloud-postgres:check --output .local/request-observation/run-001.json
```

Use the existing hash-locked image setup and a new output path. Local unit tests are distinct from actual Docker execution and cloud deployment. Hosted results must identify tested source, images, request-event match counts and remaining release gates before acceptance is recorded.

| Priority | Remaining outcome | Acceptance |
| --- | --- | --- |
| 1 | Release remediation | Reviewed supported candidate plus unchanged fresh OS and functional/recovery gates. |
| 2 | Azure target and owner | Explicit dev/test target/ownership, inventory and source-bound provider plan, then separate deployment authorization. |
| 3 | Operated telemetry | Approved destination, retention/access controls and exercised alert/recovery routing on the authorized reference deployment. |
