$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
$pythonExe = '.\.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $pythonExe)) { throw 'Run scripts\setup.ps1 first.' }
if (-not (Test-Path -LiteralPath 'data\demo\items.jsonl')) {
    & $pythonExe -m vme demo
    if ($LASTEXITCODE -ne 0) { throw 'Demo generation failed.' }
}
$runName = 'runs\demo-' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff')
& $pythonExe -m vme prepare --dataset data\demo\items.jsonl --model configs\mock.json --out $runName --limit 8
if ($LASTEXITCODE -ne 0) { throw 'Plan failed.' }
& $pythonExe -m vme run $runName
if ($LASTEXITCODE -ne 0) { throw 'Run failed.' }
Write-Host "Report: $runName\reports\report.html"

