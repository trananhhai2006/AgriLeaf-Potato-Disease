@echo off
cd /d "%~dp0"
if exist ".audit311\Scripts\python.exe" (
 ".audit311\Scripts\python.exe" live_demo.py %*
) else if exist ".venv\Scripts\python.exe" (
 ".venv\Scripts\python.exe" live_demo.py %*
) else (
 py -3.11 live_demo.py %*
)
if errorlevel 1 exit /b 1
