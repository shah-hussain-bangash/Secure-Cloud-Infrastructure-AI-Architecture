# Local deployment and operating runbook

## Status and deployment boundary
The tested target is a single-user local synthetic reference workspace. There is no identity enforcement. Do not deploy to a public endpoint, internet-facing host or shared environment. Production use is not approved.

## Prerequisites
An authorized repository account, Python 3.12, and a browser. Docker is optional and its build/run has not been verified. No cloud account, API key or paid service is required.

## Windows startup
```powershell
cd "$HOME\Secure-Cloud-Infrastructure-AI-Architecture"
git pull --ff-only
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn securecloud.app:create_app --factory --host 127.0.0.1 --port 8917
```
If the virtual environment is absent, create it with `py -3.12 -m venv .venv`. Open http://127.0.0.1:8917/. If a port is occupied, stop the previous local instance with Ctrl+C in its original terminal before retrying. Do not terminate unrelated processes.

## Smoke walkthrough
- Verify startup and load the UI.
- Confirm generated inventory, evidence queue, multi-cloud planning and evaluation.
- Create a fictional case and draft; review it illustratively.
- Confirm history and export aggregate counts.
- Record any UI failures with exact version and screenshot of synthetic data only.

## Operations and recovery
| Situation | Safe local response |
|---|---|
| Server not responding | Inspect its own terminal and restart the local demo |
| Stale browser assets | Refresh the local page after pulling/restarting |
| Port conflict | Stop the earlier owned instance or choose another free loopback port |
| Invalid fictional note | Correct the input; no external operation occurred |
| Database recovery validation | Run the disposable measurement runner; it does not alter user data |

Run `python -m unittest discover -s tests -v` and `python -m scripts.verify_local` with the project interpreter. The recovery rehearsal proves equality at a generated snapshot boundary only. It is not a user-data recovery tool or production plan.

## Release and rollback
Record commit, local environment, test outcomes and open issues before accepting a local revision. Preserve local data before any separately reviewed migration. Do not blindly revert an active database or overwrite user records. Production rollback acceptance, backup policy and operational support require separate organizational review.
