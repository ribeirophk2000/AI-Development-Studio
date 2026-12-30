@echo off
setlocal
cd /d "%~dp0"
python -m aidev.interactive_dashboard %*
exit /b %errorlevel%
