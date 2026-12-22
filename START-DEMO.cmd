@echo off
setlocal
cd /d "%~dp0"
if exist "runtime\python.exe" (
    "runtime\python.exe" -B -u backend\demo_server.py %*
    goto finished
)
if not exist "frontend\dist\index.html" goto setup
if not exist "backend\.venv\Scripts\python.exe" goto setup
if not exist "backend\.venv\clip-vit-base-patch32\vision_model_quantized.onnx" goto setup
if not exist "backend\.venv\clip-vit-base-patch32\text_model_quantized.onnx" goto setup
goto run
:setup
call SETUP-DEMO.cmd
if errorlevel 1 goto error
:run
"backend\.venv\Scripts\python.exe" -u backend\demo_server.py %*
:finished
if not errorlevel 1 exit /b 0
:error
echo The application could not start. Check the message above.
pause
exit /b 1
