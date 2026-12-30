@echo off
setlocal
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Run-Mission.ps1" %1
if errorlevel 1 exit /b %errorlevel%
