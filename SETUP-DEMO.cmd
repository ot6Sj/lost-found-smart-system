@echo off
setlocal
cd /d "%~dp0"
echo Installing the local demo. Internet is required for this setup only.
if not exist "backend\.venv\Scripts\python.exe" (
    py -3.12 -m venv backend\.venv
    if errorlevel 1 exit /b 1
)
set "PY=backend\.venv\Scripts\python.exe"
"%PY%" -c "import sys; assert sys.version_info[:2]==(3,12) and sys.maxsize>2**32, 'Use a 64-bit Python 3.12 virtual environment'"
if errorlevel 1 exit /b 1
"%PY%" -m pip install -r backend\requirements.txt
if errorlevel 1 exit /b 1
"%PY%" backend\install_clip.py
if errorlevel 1 exit /b 1
call npm.cmd --prefix frontend ci --no-fund --no-audit
if errorlevel 1 exit /b 1
call npm.cmd --prefix frontend run build
if errorlevel 1 exit /b 1
echo Setup complete. Run START-DEMO.cmd to open the app.
exit /b 0
