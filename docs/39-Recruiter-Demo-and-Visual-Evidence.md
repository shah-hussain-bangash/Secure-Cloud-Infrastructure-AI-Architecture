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

The script creates a separate temporary synthetic database, uses a temporary loopback-only server and a fresh browser profile per screenshot. It does not open the existing workspace database or browser profile. The current runner captures the overview only. The first Windows run produced five incomplete/blank anchored screenshots; these are excluded from the portfolio. Output is in a new `portfolio-captures` timestamped folder. Inspect the actual screenshots before publication, checking generated data, loading/error states and layout. Headless screenshots alone do not verify keyboard, interaction or mobile acceptance.

## Verified visual evidence

[Actual Windows dashboard overview](../evidence/screenshots/01-overview.png) — headless Microsoft Edge capture of a fresh generated workspace, inspected for visible data and layout. This is not a mockup or a screenshot of production infrastructure.

For subsequent views, open the local dashboard in an ordinary browser using fictional data only. Click Infrastructure domains, Cloud connector lab, Evidence assistant, AI governance and Identity policy lab from the left navigation. Wait for the visible counts/tables, then capture each visible section using Windows Snipping Tool. Do not submit screenshots containing private information. Review the images before adding them to the repository.

## Scope statement

This project is a local architecture reference. Live cloud connectivity, actual trained-model inference, real authentication, PostgreSQL runtime and production security assessment are outstanding. Do not claim production-ready status or customer impact.
