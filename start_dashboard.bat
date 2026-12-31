@echo off
rem Double-click to install (first time only, needs internet) and open the dashboard. No GPU needed.
cd /d "%~dp0"
if not exist .venv (
  py -3 -m venv .venv || python -m venv .venv || goto :fail
  call .venv\Scripts\activate.bat
  python -m pip install -e . || goto :fail
) else ( call .venv\Scripts\activate.bat )
echo Starting. The page opens by itself. Keep this window open while you use it.
python -m stationtwin.dashboard --open || goto :fail
exit /b 0
:fail
echo Something failed. The lines above say what. If they mention Python, install Python 3.10 or newer.
pause
exit /b 1
