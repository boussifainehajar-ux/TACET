@echo off
cd /d "%~dp0"
if not exist .venv (echo Run setup.bat first. & pause & exit /b 1)
start "" /b cmd /c "timeout /t 6 /nobreak >nul & start http://localhost:8000"
echo TACET is starting. Keep this window open. Press Ctrl+C to stop.
.venv\Scripts\python -m uvicorn tacet.api:app --port 8000
pause
