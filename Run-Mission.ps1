param([Parameter(Mandatory=$true)][string]$MissionId)
$ErrorActionPreference = "Stop"
python -c "from aidev.store import TaskStore; from aidev.worker import Worker; s=TaskStore('state/studio.sqlite'); s.initialize(); r=Worker(s,'workspaces','reports').run_mission('$MissionId'); print(r)"
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
