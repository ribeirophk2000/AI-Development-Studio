$ErrorActionPreference = "Stop"
python --version
python -m compileall -q aidev tests
python -W error::ResourceWarning -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw "AI Development Studio regression tests failed" }
Write-Host "AI Development Studio Windows verification passed"
