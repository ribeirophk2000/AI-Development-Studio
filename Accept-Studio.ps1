$ErrorActionPreference = "Stop"
$root = Join-Path $env:TEMP ("aidev-accept-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $root | Out-Null
New-Item -ItemType Directory -Path (Join-Path $root "source") | Out-Null
Set-Content (Join-Path $root "source\target.py") "VALUE = 'before'"
python -W error::ResourceWarning -m unittest discover -s tests -q
Write-Host "Disposable acceptance fixture created at $root"
Write-Host "For the 8-hour procedure, create a mission with duration=8h and monitor /missions/{id}; never point it at production data."
