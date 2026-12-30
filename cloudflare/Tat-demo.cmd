@echo off
setlocal
cd /d "%~dp0.."
if exist "outputs\quick_tunnel\" type nul > "outputs\quick_tunnel\stop.request"
