@echo off
setlocal
python -m aidev.cli init --database state\studio.sqlite --workspace-root workspaces
python -c "from aidev.api import serve; from aidev.store import TaskStore; serve(TaskStore('state/studio.sqlite'))"
