@echo off
setlocal
cd /d "%~dp0"
if not exist ".local\reference-venv\Scripts\python.exe" (
  echo The pinned local Python environment was not found.
  echo See docs\83-Free-Local-Validation-and-Environment-Audit.md
  echo No packages were installed.
  pause
  exit /b 2
)
".local\reference-venv\Scripts\python.exe" "scripts\start_local_dashboard.py" --open-browser %*
set "launcher_exit=%errorlevel%"
if not "%launcher_exit%"=="0" pause
exit /b %launcher_exit%
