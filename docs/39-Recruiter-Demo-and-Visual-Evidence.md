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
| 4:00–5:00 | Reports and GitHub evidence | 71 tests, 16 integrated checks, 58 fixed scenarios, 660 sequential API samples across Linux and owner-reported Windows |

## Prepare screenshots

On an authorized Windows PC with the existing project environment and an installed Microsoft Edge or Chrome browser:

```powershell
cd "$HOME\Secure-Cloud-Infrastructure-AI-Architecture"
git pull --ff-only
.\.venv\Scripts\python.exe -m scripts.capture_portfolio
```

The script creates a separate temporary synthetic database, uses a temporary loopback-only server and a fresh browser profile per screenshot. It does not open the existing workspace database or browser profile. Output is in a new `portfolio-captures` timestamped folder. Inspect the actual screenshots before publication, checking generated data, loading/error states and layout. Headless screenshots alone do not verify keyboard, interaction or mobile acceptance.

## Scope statement

This project is a local architecture reference. Live cloud connectivity, actual trained-model inference, real authentication, PostgreSQL runtime and production security assessment are outstanding. Do not claim production-ready status or customer impact.
