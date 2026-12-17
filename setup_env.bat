@echo off
setlocal
cd /d "%~dp0"

set "NO_PAUSE="
if /i "%~1"=="--no-pause" set "NO_PAUSE=1"

echo ==========================================
echo   JARVIS Setup (Groq Edition)
echo ==========================================
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python not found.
    if not defined NO_PAUSE pause
    exit /b 1
)

if not exist venv (
    echo [INFO] Creating virtual environment...
    python -m venv venv
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to create virtual environment.
        if not defined NO_PAUSE pause
        exit /b 1
    )
)

call venv\Scripts\activate
if %errorlevel% neq 0 (
    echo [ERROR] Failed to activate virtual environment.
    if not defined NO_PAUSE pause
    exit /b 1
)

python -m pip install --upgrade pip --quiet
if %errorlevel% neq 0 (
    echo [ERROR] Failed to upgrade pip.
    if not defined NO_PAUSE pause
    exit /b 1
)

pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [ERROR] Failed to install project requirements.
    if not defined NO_PAUSE pause
    exit /b 1
)

python scripts\init_env.py
echo.
echo ==========================================
echo   Setup Complete!
echo ==========================================
echo  Run: run_app.bat       (Web UI)
echo  Run: run_api.bat       (API)
echo  Run: run_everything.bat (One-click launcher)
echo ==========================================
if not defined NO_PAUSE pause
exit /b 0
