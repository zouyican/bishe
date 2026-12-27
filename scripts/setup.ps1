$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
if (-not (Test-Path -LiteralPath '.venv\Scripts\python.exe')) {
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Python >= 3.10 is required.' }
}
& '.\.venv\Scripts\python.exe' -m pip install -e '.[ui,test]'
if ($LASTEXITCODE -ne 0) { throw 'Dependency install failed. Check network/certificate configuration.' }
Write-Host 'Ready. Run: powershell -ExecutionPolicy Bypass -File scripts\start.ps1'

