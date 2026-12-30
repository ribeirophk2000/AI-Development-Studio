@echo off
setlocal
cd /d "%~dp0"
python -m aidev.cli --database state\studio.sqlite --workspace-root workspaces init
if errorlevel 1 exit /b 1
echo Starting AI Development Studio...
echo Dashboard: http://127.0.0.1:8766
python -c "from aidev.dashboard import serve_dashboard; from aidev.store import TaskStore; serve_dashboard(TaskStore('state/studio.sqlite'), port=8766)"
exit /b %errorlevel%
