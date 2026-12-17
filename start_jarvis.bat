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

echo [INFO] Starting JARVIS CLI...
echo [INFO] Uses Groq when GROQ_API_KEY is configured, otherwise falls back to Ollama.
"%VENV_PYTHON%" main.py

if %errorlevel% neq 0 (
    echo [ERROR] JARVIS crashed. Check above for details.
    pause
)
