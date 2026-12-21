# Disconnected implementation and local acceptance

The implementation workspace at `/#implementation` adds executable local capabilities while AI, cloud and external identity providers remain disconnected. The default application remains a synthetic, unauthenticated loopback demo.

## What now works locally

| Capability | Implementation | Limit |
|---|---|---|
| Optional bearer API access | PyJWT verifies RS256 with an operator-pinned public key, issuer, audience and required subject/expiry/issued-at claims | No OIDC browser login, managed key rotation, revocation service or external identity validation |
| Server-side roles | All non-public API requests require a verified token in bearer mode; analyst and reviewer writes are distinct | Single synthetic workspace, no enterprise tenant model |
| Separate-subject review | Case and draft authorship and review subjects are recorded transactionally; an author cannot approve their own work | Distinct subjects are not proof of independent human identities; the local test issuer can mint every test role |
| Browser access session | Token entry is cleared after use; the token remains in memory and is added only to same-origin API calls; ending the session reloads the page | Reload requires another token; no persistent login |
| Database boundary | Existing SQLite workflow plus optional PostgreSQL DB-API adapter, parameter binding and workflow locking | PostgreSQL engine, migration, restore and concurrency acceptance are unverified |
| Local usability analysis | Dashboard CSV selection, validation, aggregate preview/export and clearing using the existing analyzer | No participant sessions or business results are invented; consent and disclosure remain unverified |
| Implementation status | Runtime-derived access/database state and eight capability cards with remaining criteria | Status is not certification, hosted CI or release approval |

The application stores no imported observation rows. The API suppresses raw validation inputs on the analysis route, and aggregate output excludes study codes. Browser exports are explicitly private; small-cell disclosure review is still required. File size is limited to 64 KiB by the UI and CSV text to 65,536 characters by the API.

## Local modes and role policy

Fixture mode remains the default. To test bearer mode, an operator provides a trusted public PEM file and the expected issuer/audience:

```powershell
$env:SECURECLOUD_AUTH_MODE = 'bearer'
$env:SECURECLOUD_AUTH_PUBLIC_KEY_FILE = '<absolute-path-to-public.pem>'
$env:SECURECLOUD_AUTH_ISSUER = '<expected-local-issuer>'
$env:SECURECLOUD_AUTH_AUDIENCE = '<expected-local-api-audience>'
```

Use short-lived locally issued test tokens with `sub`, `roles`, `iss`, `aud`, `iat` and `exp`. The server never issues tokens or accepts private keys from the browser. Do not put tokens in URLs or persistent browser storage. Malformed configuration prevents startup rather than silently selecting fixture mode.

| Role | Reads | Creates cases and own drafts | Analyzes CSV | Reviews cases/drafts |
|---|---|---|---|---|
| viewer | Yes | No | No | No |
| analyst | Yes | Yes | Yes | No |
| reviewer | Yes | No | No | Yes, with separate recorded authorship |
| admin | Yes | No implicit grant | No implicit grant | No implicit grant |

Multiple roles can be explicit claims, but self-review remains rejected. Legacy fixture cases have unknown authorship and cannot acquire invented authenticated authorship; create a new secured case for review tests. `/api/health` and `/api/auth/config` are public and expose no tokens or configured keys. Static frontend files remain public; bearer mode protects the API data and writes.

The subsequent [local recovery workspace](79-Local-Recovery-Workspace.md) gives the admin role one explicit additional operation: running a disposable SQLite recovery rehearsal. It grants no implicit case or draft review authority.

## Database configuration

SQLite is exercised by default. The optional driver requirements are in `requirements-postgres.txt`; their range needs a reviewed lock before enterprise use. A PostgreSQL URL is accepted only with `SECURECLOUD_ALLOW_EXTERNAL_CONNECTIONS=true`. Without that opt-in, startup rejects PostgreSQL configuration before importing the driver or attempting a connection. Never place database credentials in source control or browser forms.

The PostgreSQL code adapts application-owned fixed SQL and retains values as bound driver parameters. It does not migrate existing SQLite rows, establish runtime parity or supply PostgreSQL recovery tooling. Those are remaining acceptance tasks. No PostgreSQL connection was made for this change.

## Reproduce local acceptance

```powershell
python -m scripts.quality_gate --output <new-results-path.json>
node scripts/verify_navigation_search.js
python scripts/verify_roadmap_ui.py --application --implementation
python scripts/verify_roadmap_ui.py --application --implementation --bearer
```

The bearer browser runner creates an ephemeral in-memory signing key and analyst token, an isolated database and a disposable Chrome profile. It never connects to an identity provider or prints the token. All browser sessions and generated evaluation observations are test fixtures.

[Executed acceptance and limitations](../evidence/disconnected-implementation-verification.md). Independent review, PostgreSQL runtime validation, real provider adapters/evaluation, participant sessions, accessibility/device acceptance, hosted CI and enterprise pilot decisions remain open.

Implementation references: [PyJWT usage](https://pyjwt.readthedocs.io/en/stable/usage.html), [Psycopg DB-API usage](https://www.psycopg.org/psycopg3/docs/basic/usage.html) and [Psycopg installation](https://www.psycopg.org/psycopg3/docs/basic/install.html).

