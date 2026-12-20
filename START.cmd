@echo off
cd /d "%~dp0"
echo AutoExpert - open the local address below. Press Ctrl+C to stop.
"runtime\python.exe" -B app.py
if errorlevel 1 pause
