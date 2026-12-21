# Local readiness and API observations

The dashboard's Local operations shortcut shows prerequisite checks and bounded API aggregates for the current application instance. It adds no monitoring service, polling, provider connection or paid dependency. R09 hosted execution/deployment and enterprise release acceptance remain open.

## Readiness is separate from liveness

GET /api/health retains the existing public liveness behavior. It does not establish database availability or release readiness.

GET /api/operations/readiness requires normal authentication in bearer mode. It returns 200 only when SELECT 1 succeeds against the configured database, all nine required user-table names are present, and installed direct versions match the reference environment. Otherwise it returns 503 with bounded diagnostic booleans and sanitized version metadata. The response always leaves production/release approval false and reports whether the caller may inspect metrics.

The SQLite probe opens the existing file through a read-only URI with a one-second lock timeout and query-only connection state. Missing storage is never created. PostgreSQL uses the explicitly selected/opted-in database, a read-only transaction, a one-second statement timeout and the existing five-second connection timeout. Metadata queries filter to the nine required names. No user-table content is selected. Exceptions, file paths, DSNs and credentials are not returned.

This is a point-in-time prerequisite probe. Table-name presence does not verify schema columns, migrations, complete integrity, retained backups, data correctness, capacity or provider health. A passing probe does not run tests or approve deployment. A failed reference-version check can coexist with responsive liveness.

## Content-free API observations

GET /api/operations/metrics requires admin access in bearer mode; fixture mode remains unauthenticated. The outer API observer includes authorization denials and handler failures. It records only a declared route template (or fixed unresolved/overflow label), normalized method, status class, elapsed header time, counters and a fixed histogram. Raw URLs, queries, path parameters, bodies, headers, tokens, subjects, IP addresses and case IDs are not retained.

There are at most 64 normal route/method series plus one shared overflow series. Unrecognized methods collapse to OTHER; unresolved routing uses one label. Invalid internal timing samples are dropped and counted without their values. Snapshot creation is thread-safe and does not expose mutable internal state.

Static/non-API requests and the canonical /api/operations/metrics path itself, including denied access and query variants, are excluded. Other API requests, including readiness probes and redirects to alternate paths, contribute observations. Metrics are a single app-instance view, not worker/cluster aggregation. New instances/restarts reset them; browser refresh does not. There is no durable storage, reset endpoint, polling, alert delivery or complete security-audit claim.

Timing starts in the ASGI observer and stops when downstream response headers are available. It excludes later body completion and network delivery. Unhandled pre-header failures are timed to failure and recorded as inferred 500; failures after headers are not observed. This is not a complete HTTP error log. The fixed upper bounds are 1, 5, 10, 50, 100, 500, 1000 and 5000 milliseconds plus an overflow bucket. Buckets are disjoint and upper-inclusive. P95 reports the nearest-rank upper bucket, not an exact percentile or SLA. Means/maxima are rounded to three decimal places; empty populations remain null.

## Dashboard and export behavior

Refresh checks readiness and, for authorized callers, fetches a metric snapshot. HTTP 503 diagnostics remain visible. If metrics fail, a readiness-only export remains available with metrics: null. A total readiness-load failure clears the previous report and disables export. Role/session changes clear prior aggregates immediately, and late admin responses cannot repopulate a viewer's report.

The private JSON export includes readiness plus optional admin metrics and explicit scope. It excludes active case content and leaves production/release approval false. Exported counts are observations from the current app instance, not acceptance evidence, a secure log or a monitoring platform. Browser/host diagnostics and secure erasure are outside this feature.

## Verification

See [executed operations verification](../evidence/operations-verification.md). Unit/API checks cover missing/corrupt/incomplete databases, read-only preservation, environment mismatch, status/role/workspace boundaries, path/body omission, series limits, concurrent updates, histogram boundaries, snapshots, handler failure and restart behavior. The isolated PostgreSQL lab checks the selected PostgreSQL readiness path against the actual engine.

The sampled fixture/bearer UI replay checks complete/partial/unavailable states, exports, sanitized data, 503 handling, role changes, late privileged responses and geometry. The keyboard runner adds operations entry, refresh/export/download and native histogram navigation to its earlier paths:

```powershell
python -m scripts.verify_keyboard_browser --browser-path 'C:\Program Files\Google\Chrome\Application\chrome.exe' --output-dir .local/new-operations-keyboard --enterprise-delivery --operations
```

Dependencies and Chrome must already be installed; this command downloads nothing. Programmatic keyboard and CSS-frame checks do not supply manual assistive-technology, physical-device or cross-browser acceptance. Integrations remain disconnected and spending stays at zero.
