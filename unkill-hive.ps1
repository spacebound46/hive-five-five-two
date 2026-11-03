# Turn the paper killswitch off. New paper trades are allowed again.
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    $fallback = Get-Command python -ErrorAction SilentlyContinue
    if (-not $fallback) {
        Write-Host "Python was not found. Run start-hive once, then try this again."
        exit 1
    }
    $python = $fallback.Source
}

& $python -m hive unkill --ledger data/ledger.sqlite
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host "Killswitch is OFF. Hive may open new paper trades again."
Write-Host "Those trades are still simulated. Nothing is sent to an exchange."
