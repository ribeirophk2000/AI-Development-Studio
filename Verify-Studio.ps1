$ErrorActionPreference = "Stop"
python --version
git --version
python -m compileall -q aidev tests
python -W error::ResourceWarning -m unittest discover -s tests -v
Write-Host "Verification passed"
