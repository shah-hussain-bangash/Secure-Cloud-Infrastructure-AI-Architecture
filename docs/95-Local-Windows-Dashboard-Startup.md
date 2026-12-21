# Local Windows dashboard startup

Double-click [Start-SecureCloud.cmd](../Start-SecureCloud.cmd) in your checked-out repository. Keep its window open while using the dashboard. Press **Ctrl+C** in that window to stop that instance.

The launcher uses the existing `.local/reference-venv/Scripts/python.exe`. It checks Python 3.12 and the directly pinned requirements before starting; it never installs Python/packages or changes billing. If the reference environment is absent or mismatched, follow [the reference environment guide](83-Free-Local-Validation-and-Environment-Audit.md). There is no automatic installation.

A browser opens only after the server reports startup complete. If the browser cannot open, use the printed **Dashboard ready** address. The initial page is the development roadmap; use the module navigation for cloud snapshots and other workspaces.

## Ports and configuration

The server binds only to **127.0.0.1**. It first tries port **8927**. If that port is occupied or access is denied, it reserves an operating-system-selected loopback port and prints the actual address. It keeps that same socket through server startup to avoid a port-selection race. No firewall changes, administrator privileges, process termination or Desktop Commander reinstall are required.

Each invocation starts its own instance and does not adopt or stop a pre-existing server. Close an instance you no longer need using Ctrl+C in its own window. App-instance request counters are separate and reset when that instance stops.

The launcher refuses an external database URL or a true external-connection opt-in; it leaves environment settings unchanged and never echoes their values. It passes an explicit local SQLite path and disables external database connections. Existing authentication and workspace binding are retained. A database/authentication mismatch still fails through the application's existing checks; the launcher does not reset it. The default fixture workspace remains unauthenticated and suitable only for local demonstration.

From PowerShell, in the repository:

```powershell
# Validate only: no database/server/browser is opened.
.\Start-SecureCloud.cmd --check

# Start with a chosen preferred port, then fall back if it is unavailable.
.\.local\reference-venv\Scripts\python.exe scripts/start_local_dashboard.py --port 8927

# Let the OS choose a port and open the browser after startup.
.\.local\reference-venv\Scripts\python.exe scripts/start_local_dashboard.py --port 0 --open-browser
```

Browser opening may fail or follow your browser's normal settings. The printed address remains available. The terminal must stay open; this helper is not an operating-system service, a Desktop Commander agent or unattended startup configuration.

## Verification and package scope

```powershell
.\.local\reference-venv\Scripts\python.exe scripts/verify_local_launcher.py --output evidence/local-launcher-verification.json
```

Fifteen checks passed on Windows with Python 3.12.10. They cover invalid port input, occupied/denied ports, socket cleanup, external-configuration refusal without disclosure/mutation, reference-environment refusal, database-free check mode, retained authentication settings, browser readiness/failure handling and actual subprocess startup. The integration check started only its own child, fetched loopback health/page responses, stopped that child and verified the existing SQLite bytes were unchanged. The Windows command entry point also passed `--check` with exit code zero.

[Machine-readable result](../evidence/local-launcher-verification.json) records helper-file SHA-256 checksums. Actual interactive double-click/browser application behavior has not been manually accepted; browser-open behavior is covered with mocks.

These optional host convenience files and this guide are repository-only, outside the explicit selected application/reviewer ZIP catalog. The application's selected source and its existing 392-test acceptance remain unchanged; this separate 15-check result does not advance enterprise gates or establish hosted deployment. Reviewer ZIP users should follow the existing application run instructions. Live integrations remain disconnected, payment methods absent and spending zero.
