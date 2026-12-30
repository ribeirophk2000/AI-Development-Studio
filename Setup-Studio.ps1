$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$report = Join-Path $PSScriptRoot "setup-report.txt"

Start-Transcript -Path $report -Force

function Confirm-Success {
    param([string]$Step)
    if ($LASTEXITCODE -ne 0) {
        throw "$Step failed with exit code $LASTEXITCODE"
    }
    Write-Host "$Step passed" -ForegroundColor Green
}

try {
    Write-Host "Checking installed tools..."
    python --version
    Confirm-Success "Python"

    git --version
    Confirm-Success "Git"

    opencode.cmd --version
    Confirm-Success "OpenCode"

    ollama --version
    Confirm-Success "Ollama"

    Write-Host "Checking local models..."
    $models = Invoke-RestMethod "http://127.0.0.1:11434/api/tags"
    $models.models | Select-Object name,size

    if (-not ($models.models.name -contains "studio-agent:latest")) {
        throw "Required local Studio Agent model not found."
    }

    Write-Host "Applying integration fixes..."

    @"
from pathlib import Path

path = Path("aidev/agent.py")
text = path.read_text(encoding="utf-8")
text = text.replace('"--standalone", "--auto",', '"--pure",')
text = text.replace("ollama/qwen3.5:9b", "ollama/studio-agent")
text = text.replace("# --auto permits the coding tools, and --standalone avoids shared state.", "# --pure disables external plugins.")
path.write_text(text, encoding="utf-8")

for filename in ["aidev/api.py", "API_CONTRACT.md", "Launch.cmd"]:
    path = Path(filename)
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("8765", "8766"), encoding="utf-8")

print("Integration fixes applied.")
"@ | python -

    Confirm-Success "Integration fixes"

    Write-Host "Checking compilation..."
    python -m compileall -q aidev tests
    Confirm-Success "Compilation"

    Write-Host "Running regression tests..."
    python -W error::ResourceWarning -m unittest discover -s tests -q
    Confirm-Success "Regression tests"

    git diff --check
    Confirm-Success "Git validation"

    Write-Host "Checking OpenCode capabilities..."
    opencode.cmd run --help
    Confirm-Success "OpenCode CLI"

    Write-Host "Inspecting execution controller..."
    Get-Content .\aidev\executor.py
    Get-Content .\aidev\validation.py

    Write-Host "Inspecting existing local model configuration..."
    $config = Join-Path $env:USERPROFILE "AI-Development\AI-Trading-Studio\opencode.json"

    if (Test-Path $config) {
        $settings = Get-Content $config -Raw | ConvertFrom-Json
        $settings | Select-Object model,small_model,enabled_providers
    }

    git status
    git diff --stat

    Write-Host "SETUP CHECKS PASSED" -ForegroundColor Green
}
catch {
    Write-Host "SETUP FAILED: $_" -ForegroundColor Red
    throw
}
finally {
    Stop-Transcript
}
