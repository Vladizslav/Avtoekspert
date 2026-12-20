@echo off
cd /d "%~dp0"
set "APP_PYTHON=runtime\python.exe"
if not exist "%APP_PYTHON%" set "APP_PYTHON=.venv\Scripts\python.exe"
if not exist "%APP_PYTHON%" (
    echo Create .venv and install requirements.txt first. See README.md.
    pause
    exit /b 1
)
"%APP_PYTHON%" -B app.py
if errorlevel 1 pause
