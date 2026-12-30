@echo off
setlocal
python -m aidev.cli init --database state\studio.sqlite --workspace-root workspaces
python -c "from aidev.dashboard import serve_dashboard; from aidev.store import TaskStore; serve_dashboard(TaskStore('state/studio.sqlite'), port=8766)"
