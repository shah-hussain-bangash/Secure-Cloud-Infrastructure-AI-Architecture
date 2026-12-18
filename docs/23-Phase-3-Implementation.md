# Phase 3 — Local software engineering foundation

Status: implemented local synthetic demo; not a security product or production deployment.

## Delivered
- FastAPI/Pydantic service, generated inventory and intake summary.
- Responsive HTML/CSS/JavaScript dashboard using the local API.
- SQLite local case/historical record persistence, a constrained illustrative review workflow and human-readable labels.
- Seven automated Python unit/API integration checks and JavaScript syntax check.
- Optional Docker Compose and GitHub Actions definitions (execution pending).

## Run in VS Code or Cursor

Open the cloned repository in your editor and use an installed Python 3.12 interpreter.

Windows PowerShell:
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m securecloud
```

macOS/Linux:
```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m securecloud
```

Open http://127.0.0.1:8915/ . Keep the process on the local machine. Do not publish or forward this demo. Do not use real data, credentials or personal records. Local data persists in the ignored .local directory.

Optional container proposal: `docker compose up --build` (not yet tested; host port is loopback-bound).

## Demonstration
1. View three generated assets and three distinct sample events, one duplicate and one rejected input.
2. Select a generated event and create a fictional note.
3. Record an illustrative review with a fictional rationale.
4. View the local historical record. The same operator can perform both steps in this demo; it does not enforce independent approval.
5. Restart the application and check records remain locally.

## Design decisions and remaining work
SQLite and vanilla web technologies were chosen for this dependency-light, locally testable build. The Phase 2 Next.js/PostgreSQL migration, OIDC/RBAC and separate reviewer identity remain future design and implementation tasks. No external connectors, AI inference, real-time security monitoring, administrative actions or control enforcement are included. Never present the demo decision as an independent approval.

## Verification
Run `python -m unittest discover -s tests -v` from the repository root.
See [local verification evidence](../evidence/phase3-local-verification.md).
