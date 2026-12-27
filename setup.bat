@echo off
rem First-time setup for Windows. Safe to run again.
cd /d "%~dp0"
where py >nul 2>nul || (echo Python was not found. Install Python 3.12 from python.org, then run this again. & pause & exit /b 1)
where swipl >nul 2>nul || if not exist "C:\Program Files\swipl\bin\swipl.exe" (echo SWI-Prolog was not found. Install it from swi-prolog.org, then run this again. & pause & exit /b 1)
if not exist .venv py -3.12 -m venv .venv || (echo Python 3.12 is needed. & pause & exit /b 1)
.venv\Scripts\python -m pip install -r requirements.txt || (pause & exit /b 1)
.venv\Scripts\python -m tacet.rag download || (pause & exit /b 1)
where ollama >nul 2>nul && (ollama pull qwen2.5:3b) || echo Ollama is not installed. The library will show quotes instead of written answers.
echo.
echo Setup finished. Double-click start.bat to open TACET.
pause
