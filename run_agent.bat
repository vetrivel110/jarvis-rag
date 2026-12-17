@echo off
cd /d "%~dp0"
set "VENV_PYTHON=venv\Scripts\python.exe"
set "VENV_PIP=venv\Scripts\pip.exe"
if not exist "%VENV_PYTHON%" (
    echo [INFO] venv not found. Running setup...
    call setup_env.bat --no-pause
)
if not exist "%VENV_PYTHON%" (
    echo [ERROR] Python executable not found in venv.
    pause
    exit /b 1
)
echo [INFO] Starting JARVIS LiveKit Voice Agent...
echo.

REM Check if livekit is installed
"%VENV_PYTHON%" -c "import livekit" >nul 2>&1
if %errorlevel% neq 0 (
    echo ============================================================
    echo  LiveKit is not installed. Installing now...
    echo ============================================================
    "%VENV_PIP%" install "livekit-agents[google]~=1.3" livekit-plugins-noise-cancellation~=0.2
    echo.
    echo [INFO] Installation complete. Starting agent...
)

"%VENV_PYTHON%" agent.py start
if %errorlevel% neq 0 ( echo [ERROR] LiveKit agent crashed. & pause )
