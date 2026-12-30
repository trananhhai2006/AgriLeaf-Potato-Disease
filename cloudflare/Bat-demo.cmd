@echo off
setlocal
cd /d "%~dp0.."
set "PYTHON=python"
if exist ".venv\Scripts\python.exe" set "PYTHON=.venv\Scripts\python.exe"
if exist "%LOCALAPPDATA%\AgriLeaf\QuickTunnel\cloudflared.exe" (
    set "PATH=%PATH%;%LOCALAPPDATA%\AgriLeaf\QuickTunnel"
    set "PYTHONPATH=%LOCALAPPDATA%\AgriLeaf\QuickTunnel\lib;%PYTHONPATH%"
)
"%PYTHON%" -u -m web.quick_tunnel
if errorlevel 1 pause
