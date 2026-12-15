@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3 -m venv .venv
  if errorlevel 1 goto error
)
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto error
.venv\Scripts\python.exe -m pip install -e .
if errorlevel 1 goto error
.venv\Scripts\python.exe -m routing_demo --init
if errorlevel 1 goto error
echo.
echo Open instance\demo_credentials.txt for your local demo username and password.
echo Open http://127.0.0.1:5000 in your browser. Keep this terminal open.
echo Press Ctrl+C to stop the demo.
.venv\Scripts\python.exe -m routing_demo
pause
exit /b 0
:error
echo.
echo Setup did not complete. Check the error above.
echo Install Python 3.12 from python.org if the py command is missing.
echo If Python is installed without the py launcher, follow the manual commands in README.md.
pause
exit /b 1
