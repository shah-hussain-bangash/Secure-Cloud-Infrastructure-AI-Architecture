# Offline AI response evaluation

The dashboard's Offline AI evaluation shortcut opens a transient comparison workspace. It accepts structured replies for six transparent generated cases, compares the evidence-gate outcomes, shows coverage/errors and declared latency/cost, and exports a private aggregate report. No model executes and no provider connects. R05 real-model evaluation remains open.

## Workflow

1. Download the generated benchmark and example. The example contains candidate A with six policy matches and candidate B with one mismatched reply, one reported execution error and missing telemetry.
2. Keep any model-name mapping privately outside this upload. Use candidate slots A-D; no free-form model/run labels are accepted.
3. Upload a JSON file at most 128 KiB, or evaluate the clearly labelled generated example.
4. Inspect each candidate's full-denominator policy matches, submitted/missing cases, execution errors, median/p95 declared latency and declared-cost coverage. Select a candidate to inspect its controlled case/reason rows.
5. Export the private report or clear it. Clearing also invalidates pending responses. Imported replies are not written to the application database or included in the returned report.

## Input contract

The exact top-level keys are format_version (integer 1), benchmark_id (current generated hash), input_origin (generated_example or unverified_import), and candidates (one to four unique slots). Each candidate contains exactly slot and records. Include one to six unique known scenario records per candidate, using the current benchmark IDs.

Each record has exactly scenario_id, status (ok or error), response, elapsed_ms and cost_usd. A reported error requires response: null. Successful responses use the existing structured gate contract: outcome draft/abstain and facts containing exactly event_id, asset_id, category and observed_at, or null for abstention. Malformed successful replies are evaluated as gate rejections, without echoing their content.

elapsed_ms accepts null or a finite number in 0-600000. cost_usd accepts null or a finite number in 0-1000 with at most eight decimal places. Booleans, strings, non-finite/underflowed values, duplicate JSON keys, unknown envelope/record fields, unknown/duplicate IDs and excess input are refused. UTF-8 with an optional BOM is supported. The API enforces the actual streamed byte limit and generic errors, independent of browser validation.

GET /api/offline-ai/benchmark and GET /api/offline-ai/example require normal bearer authentication when enabled. The benchmark reports can_evaluate. POST /api/offline-ai/evaluate additionally requires analyst or admin access and application/json; viewer/reviewer-only roles cannot evaluate. Workspace checks apply before analysis. Invalid input is 422, changed benchmark 409, excess bytes 413 and unsupported content type 415. API responses use no-store.

## Interpretation

Policy matches compare the existing evidence gate's advisory_draft/abstain decision with the transparent generated expectation. Missing records and reported execution errors receive no credit; errors are not counted as correct abstentions. Missing records stay in the six-case denominator. Rejecting unsupported-source replies demonstrates a gate contract, not model accuracy.

Latency summaries include supplied timings for submitted records, including errors, and report their sample count. P95 uses nearest rank. Paired deltas use common status-ok scenarios with supplied latency only. A positive first-minus-second delta means the first slot declared more time. Conditions are not controlled, so this establishes no measured model speedup. Costs are rounded to eight decimal places, labelled declared and accompanied by coverage; absent cost remains null rather than zero. All telemetry and input-origin labels are unverified declarations.

The benchmark hash binds the generated cases and policy identifier, not an executable signature or independent attestation. A changed benchmark must be downloaded before reusing result files. Raw candidate replies, arbitrary uploaded strings and filenames are omitted from the exported report. Only fixed slots/case IDs, controlled reasons, counts and aggregate telemetry are returned.

The application retains no uploaded rows/replies on disk or in the workspace database. Processing occurs transiently in browser/server memory; this is not secure erasure or a guarantee about browser developer tools, transport logs or host memory. Refresh, session changes and Clear discard the page report; late responses cannot repopulate it.

## Verification and limits

See [executed offline evaluation checks](../evidence/offline-ai-verification.md). The API regression suite covers contract scoring, missing/error denominators, privacy, stale input, bounds/types, duplicate keys/IDs, encoding, role/workspace checks and unchanged database bytes. Sampled fixture/bearer Chrome suites cover upload, example, export, case selection, pending-clear, unavailable/retry and geometry at four CSS widths.

Generated examples and gate-policy matches do not demonstrate actual model execution, representative AI quality, prompt safety against real models, controlled performance, measured billing, human evaluation or release approval. Integrations remain disconnected and spending stays at zero.
