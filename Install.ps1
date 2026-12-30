$ErrorActionPreference = "Stop"
Write-Host "AI Development Studio V1 installer (local-only)"
foreach ($tool in @("python","git","opencode","ollama")) {
  $cmd = Get-Command $tool -ErrorAction SilentlyContinue
  if ($cmd) { Write-Host "${tool}: $($cmd.Source)" } else { Write-Warning "${tool} is not installed; live integration remains unavailable" }
}
python -m compileall -q aidev tests
Write-Host "No models are downloaded automatically. Configure Ollama locally if desired."
