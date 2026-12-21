# Runtime environment comparison in the dashboard

Open the Implementation workspace and find **Runtime environment comparison**. It shows the server's Python and each direct requirement beside the reference version, with text labels for matches and differences. Refresh rereads installed version metadata; export downloads the last successfully loaded comparison as JSON. No packages are installed and no tests, hosted jobs or network calls run from this panel.

The existing `/api/implementation-status` response includes an `environment` field. Bearer mode requires a valid local access session; a viewer may read this status. Default fixture mode retains its local unauthenticated boundary. Existing API responses use `Cache-Control: no-store`. The report includes no database URL, configured paths, token, identity subject or billing details. Unsupported requirement lines are counted, not returned. Read/encoding failures produce an unavailable status without exception details.

The UI disables export during refresh, clears stale comparison data after a failed request and allows a retry. The table uses column and row headers, a keyboard-focusable scrolling region, textual comparison labels and a live status message. The comparison has no automatic readiness score. Matching versions do not establish passing tests, hosted CI or production acceptance.

Use the CLI for execution:

```powershell
python -m scripts.quality_gate
python -m scripts.quality_gate --require-reference-environment
```

See [reference environment scope](83-Free-Local-Validation-and-Environment-Audit.md). Only direct distribution versions and the Python minor are compared; optional extras and transitive dependencies are not audited. Source requirement syntax outside exact pins blocks a reference match.

## Validation procedure

```powershell
python scripts/verify_roadmap_ui.py --application --implementation --environment
python scripts/verify_roadmap_ui.py --application --implementation --environment --bearer
```

The sampled Chrome harness checks metadata/table agreement, JSON export, lack of test claims, cleared export after an unavailable request, successful retry and page geometry at 1440, 768, 390 and 320 CSS pixels. Bearer tests use ephemeral local identities and an isolated database. These are programmatic checks, not manual accessibility or physical-device acceptance. Recorded results are in `evidence/environment-dashboard-verification.md`.

Python 3.12 is unavailable on this machine. An isolated workspace-only installation attempt failed because outbound sockets were denied by the execution environment. No system Python, registry entry, payment method, spending limit or provider configuration was changed. Reference-environment replay remains pending rather than being marked complete.
