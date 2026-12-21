# Local workspace token and database binding

Current extension: [R01-R10 workbench](89-R01-R10-Delivery-Workbench.md) and [isolated PostgreSQL acceptance](90-Isolated-PostgreSQL-Acceptance-Lab.md) add engine-validated workspace, retry and audit parity. Earlier recorded counts below describe the prior SQLite revision. Dashboard recovery remains SQLite-only.


Optional local bearer mode can now bind one SQLite database and deployment to one workspace identifier. A token must pass the existing pinned-key, issuer, audience, expiry and role checks and carry the exact configured `workspace_id` claim. Missing, malformed, differently cased or other-workspace claims are rejected with the same generic 401 response before the application reads or changes workflow data. Admin roles do not bypass this boundary or the existing independent-review rule.

This is one workspace per deployment/database, not multi-tenant row filtering, enterprise tenant lifecycle, OIDC sign-in, revocation, managed key rotation, protection against a local file owner or production security certification. External providers remain disconnected. Use generated data and keep this application on loopback.

## Configuration

Keep the existing bearer public-key, issuer and audience settings described in [local access configuration](78-Disconnected-Implementation-and-Local-Acceptance.md), then set:

```powershell
$env:SECURECLOUD_AUTH_MODE = 'bearer'
$env:SECURECLOUD_WORKSPACE_ID = 'CAMPUS-LOCAL-A'
```

Identifiers contain 1-64 ASCII letters, digits, underscores or hyphens and must start with a letter or digit. Configure the value on the server; it is not selected from browser input. Locally issued test tokens must contain `workspace_id: CAMPUS-LOCAL-A` in addition to the existing required claims. The server does not issue tokens or accept private signing keys through the browser.

Use a fresh SQLite file when enabling binding, for example with the following Python entry point after configuring bearer mode:

```python
from pathlib import Path
import uvicorn
from securecloud.app import create_app

uvicorn.run(create_app(Path('.local/workspace-a.sqlite')),
            host='127.0.0.1', port=8919)
```

Do not delete, overwrite or rename an existing workspace database to make startup pass. An initialized unbound database cannot be adopted automatically; migration of existing records into a reviewed bound deployment remains a separate task. The isolated PostgreSQL lab now validates the same dedicated-database binding, using transaction advisory locking for first startup; see docs/90-Isolated-PostgreSQL-Acceptance-Lab.md. Existing production databases are not adopted or migrated by application startup.

## Durable boundary

SQLite startup reserves `demo_workspace_binding` transactionally before creating the workflow schema. A singleton row records the chosen workspace; an empty value records an explicitly unbound deployment. Recording the unbound mode prevents a competing first start from claiming the same file after an unauthenticated process has selected it. Subsequent startup must match the stored value exactly. Removing the workspace configuration or selecting fixture mode cannot open an already bound database. No rebinding or mode-switch endpoint exists.

Previously initialized unbound SQLite files acquire an empty marker at their next unbound startup. Existing data and behavior remain unbound; this metadata update does not establish authentication. Binding is a startup/application boundary and does not defend against direct database modification, file replacement or running an older application version. Keep file access under operator control.

The recovery rehearsal compares all user tables, so it includes the marker alongside the seven workflow tables. Reports expose its row count, not the workspace identifier. The active source remains read-only during rehearsal. The default unbound runtime now has eight user tables; recorded historical seven-table reports describe earlier schema revisions.

## Dashboard and verification

`/api/auth/config` and `/api/implementation-status` expose only whether workspace binding is enforced, not its identifier. The local access-session message displays the enabled boundary. No workspace identifier, token, configured key, database URL or local path is added to these status responses.

The workspace tests cover valid and mismatched signed test tokens, malformed/missing claims, admin denial, separate-reviewer rules, persisted restart behavior, rejection of mode/workspace changes and legacy data adoption, redacted status, recovery, configuration validation, PostgreSQL opt-in denial and competing first starts.

```powershell
python -m unittest discover -s tests -p test_workspace_binding.py
python scripts/verify_roadmap_ui.py --application --implementation --recovery --review-package --bearer --workspace-bound
```

The browser replay uses an ephemeral local issuer/key, analyst/admin test tokens and an isolated bound database. No external identity provider participates. Executed results and remaining limits are recorded in `evidence/workspace-binding-verification.md`.
