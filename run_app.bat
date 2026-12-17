@echo off
cd /d "%~dp0"
set "VENV_PYTHON=venv\Scripts\python.exe"
set "VENV_STREAMLIT=venv\Scripts\streamlit.exe"
if not exist "%VENV_PYTHON%" (
    echo [INFO] venv not found. Running setup...
    call setup_env.bat --no-pause
)
if not exist "%VENV_STREAMLIT%" (
    echo [ERROR] Streamlit executable not found in venv.
    pause
    exit /b 1
)
echo [INFO] Starting JARVIS Web UI (Groq powered)...
echo [INFO] Open browser: http://localhost:8501
"%VENV_STREAMLIT%" run app.py --server.fileWatcherType none --server.port 8501 --server.address 127.0.0.1
if %errorlevel% neq 0 ( echo [ERROR] Web UI crashed. & pause )
