$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
foreach ($name in @("python.exe","git.exe","ollama.exe","opencode.cmd")) {
    if (-not (Get-Command $name -ErrorAction SilentlyContinue)) { throw "Missing dependency: $name" }
}
& "$PSScriptRoot\Verify-Studio.ps1"
if ($LASTEXITCODE -ne 0) { throw "Verification failed" }
Write-Host "Setup checks passed. No files or local model configuration modified."
