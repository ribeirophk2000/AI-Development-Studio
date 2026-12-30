$ErrorActionPreference = "Stop"
& "$PSScriptRoot\Install.ps1"
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host "Setup complete"
