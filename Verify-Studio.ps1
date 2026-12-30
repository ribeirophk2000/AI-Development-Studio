$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

python --version
if ($LASTEXITCODE -ne 0) { throw "Python check failed" }

git --version
if ($LASTEXITCODE -ne 0) { throw "Git check failed" }

python -m compileall -q aidev tests
if ($LASTEXITCODE -ne 0) { throw "Compilation failed" }

python -W error::ResourceWarning -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw "Regression tests failed" }

Write-Host "Verification passed" -ForegroundColor Green
