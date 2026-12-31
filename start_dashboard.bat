@echo off
rem Double-click to install (first time only, needs internet) and open the dashboard. No GPU needed.
cd /d "%~dp0"
if not exist .venv (
  py -3 -m venv .venv || python -m venv .venv || goto :fail
  call .venv\Scripts\activate.bat
  python -m pip install -e . || goto :fail
) else ( call .venv\Scripts\activate.bat )
start "" cmd /c "timeout /t 25 >nul & start http://localhost:8000"
python -m stationtwin.dashboard || goto :fail
exit /b 0
:fail
echo Something failed. The last lines above say what. Python 3.10 or newer must be installed.
pause
exit /b 1
