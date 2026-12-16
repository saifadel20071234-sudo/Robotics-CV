@echo off
title PharmaSort v3.0 — Command Center Dashboard
cd /d "%~dp0backend"
set PYTHONPATH=%~dp0backend;%~dp0..\src
echo Starting PharmaSort v3.0 Command Center on http://127.0.0.1:8005 ...

if exist "%~dp0backend\.venv\Scripts\uvicorn.exe" (
    start "" "http://127.0.0.1:8005"
    "%~dp0backend\.venv\Scripts\uvicorn.exe" app.main:app --host 0.0.0.0 --port 8005
    goto :end
)

where py >nul 2>nul
if %errorlevel%==0 (
    start "" "http://127.0.0.1:8005"
    py -m uvicorn app.main:app --host 0.0.0.0 --port 8005
    goto :end
)

start "" "http://127.0.0.1:8005"
python -m uvicorn app.main:app --host 0.0.0.0 --port 8005

:end
pause
