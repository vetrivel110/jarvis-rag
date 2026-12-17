@echo off
cd /d "%~dp0"
echo Starting the authenticated JARVIS API and browser client.
echo Open http://localhost:8002 after startup.
echo For the document workspace instead, stop this server and run run_app.bat.
call run_api.bat
