# Free local validation and environment audit

No payment method, subscription upgrade, hosted runner or provider connection is needed for the existing local quality gate. Installed dependencies are required. This command does not install packages or contact GitHub:

```powershell
python -m scripts.quality_gate --output local-results.json
```

Use a new output filename each time. Reports include the installed Python and each directly pinned package version compared with `requirements.txt`. A passing functional run on different versions remains a local result; it does not establish reference-environment compatibility.

For an acceptance run requiring Python 3.12 and all directly pinned versions:

```powershell
python -m scripts.quality_gate --require-reference-environment --output strict-results.json
```

A mismatch, missing package, empty requirement set or unsupported requirement syntax blocks strict execution before test discovery, reports zero executed tests and exits nonzero. The check uses installed distribution metadata; it does not import application dependencies during preflight. Python patch releases within 3.12 are accepted. Extras are compared using their base distribution; transitive dependencies and extra dependencies are not locked or audited by this check.

On the development machine, Python 3.14.8, FastAPI 0.163.1, Uvicorn 0.54.0 and Pydantic 2.14.3 differ from the reference. HTTPX and PyJWT match. No packages were changed to hide this difference. A strict run correctly refuses this environment; a Python 3.12 reference replay remains pending.

GitHub-hosted checks remain separately blocked at account level. Local success does not update those checks, bypass protections, approve a merge or establish production readiness. Keep the Actions budget at zero and integrations disconnected. This change does not register a self-hosted runner or change repository visibility.

The reviewer package catalog includes this audit module and its tests so extracted source remains executable. Historical package counts and results in earlier documents describe their original snapshots. Current counts are computed at download time.
