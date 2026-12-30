@echo off
setlocal
cd /d "%~dp0"
echo Starting safe read-only AI Development Studio dashboard on port 8766.
echo No unrestricted background worker is started.
python -m aidev.supervised_dashboard
exit /b %errorlevel%
