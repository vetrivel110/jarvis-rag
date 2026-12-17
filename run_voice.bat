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
echo [INFO] Starting JARVIS Voice Mode (Groq powered)...
echo.
echo ============================================================
echo  VOICE TIPS:
echo  - Speak at NORMAL volume (threshold is fixed at 300)
echo  - Wait for "Listening..." before speaking
echo  - If not detected: run   python voice_main.py --whisper
echo ============================================================
echo.
"%VENV_PYTHON%" voice_main.py
if %errorlevel% neq 0 ( echo [ERROR] Voice mode crashed. & pause )
