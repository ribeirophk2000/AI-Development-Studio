$ErrorActionPreference = "Stop"
git pull --ff-only
if ($LASTEXITCODE -ne 0) { throw "Git update failed" }
& "$PSScriptRoot\Verify-Studio.ps1"
