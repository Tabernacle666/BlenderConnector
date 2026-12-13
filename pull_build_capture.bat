@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0pull_build_capture.ps1" %*
exit /b %errorlevel%
