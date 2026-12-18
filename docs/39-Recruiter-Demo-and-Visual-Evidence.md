# Five-minute recruiter demonstration

## Objective

Show the architecture, functioning reference application and verified engineering evidence without implying live security operations or production readiness.

| Time | Show | Explain |
|---|---|---|
| 0:00–0:45 | Overview and infrastructure domains | Generated cloud, EUC and facilities data; evidence-based ownership |
| 0:45–1:30 | Multi-cloud planning and connector lab | Three generated provider formats reconciled to common inventory; explicit stale/invalid decisions |
| 1:30–2:30 | Evidence inventory and case workspace | Select generated evidence, create fictional case and review a versioned advisory draft |
| 2:30–3:15 | AI governance | Strict mock-provider fact matching, 16 fixed scenarios, abstention and scope |
| 3:15–4:00 | Identity policy lab | Four fictional roles, 18 policy scenarios; no actual authentication or access enforcement |
| 4:00–5:00 | Reports and GitHub evidence | 86 tests, 16 integrated checks, 58 fixed scenarios, 720 sequential API samples across verified Linux and Windows; 12 + 6 sampled browser checks |

## Verified visual evidence

[Nine actual application screenshots](../evidence/screenshots/README.md) — Windows Microsoft Edge captures of generated workspaces, inspected for populated data and layout. The first anchor-only trial yielded incomplete images, which were excluded; the interaction-driven runner subsequently captured seven useful additional views, and Phase 18 added the architecture governance view.

[12/12 sampled browser interaction checks](../evidence/browser-acceptance-verification.md) · [Raw results](../evidence/browser-acceptance-results.json)

## Optional reproduction

The [browser verification runner](../scripts/verify_browser.py) uses Playwright 1.62.0 (optional dependency) and an installed local browser. It starts a temporary loopback-only server and disposable synthetic database, uses a fresh browser context and blocks external page requests. It records the results and screenshots in a new timestamped folder under `portfolio-captures`. The verification run used a temporary dependency installation, leaving the application's environment unchanged.

Use fictional data only. Inspect captured images before sharing. The 390×844 mobile check verifies document overflow only; comprehensive accessibility and cross-browser validation remain pending.

## Scope statement

This project is a local architecture reference. Live cloud connectivity, actual trained-model inference, real authentication, PostgreSQL runtime and production security assessment are outstanding. Do not claim production-ready status or customer impact.

See the [updated six-minute architecture interview walkthrough](44-Interview-Architecture-Case-Study.md).
