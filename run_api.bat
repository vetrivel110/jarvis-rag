@echo off
cd /d "%~dp0"
set "VENV_PYTHON=venv\Scripts\python.exe"
if not exist "%VENV_PYTHON%" (
    echo [INFO] venv not found. Running setup...
    call setup_env.bat --no-pause
)
if not exist "%VENV_PYTHON%" (
    echo [ERROR] Python executable not found in venv.
    pause
    exit /b 1
)
echo [INFO] Starting JARVIS FastAPI Backend...
echo [INFO] API Docs: http://localhost:8002/docs
"%VENV_PYTHON%" -m uvicorn api:app --host 127.0.0.1 --port 8002 --reload
if %errorlevel% neq 0 ( echo [ERROR] API server crashed. & pause )
