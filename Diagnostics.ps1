$ErrorActionPreference = "Stop"
Get-Command python,git,opencode,ollama -ErrorAction SilentlyContinue | Select-Object Name,Source
python --version
git --version
python -c "from aidev.store import TaskStore; s=TaskStore('state/studio.sqlite'); s.initialize(); print(s.missions())"
