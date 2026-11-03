# Turn on the paper killswitch. Hive keeps running, but it will not open new trades.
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

& $python -m hive kill --ledger data/ledger.sqlite
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host "Killswitch is ON. Hive will not open new paper trades."
Write-Host "It can still close a trade it already has. Nothing is sent to an exchange."
Write-Host "To allow new trades again, run .\unkill-hive.ps1"
