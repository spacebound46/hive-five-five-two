# Stop the Hive programs started by start-hive.ps1. The paper ledger is kept.
$ErrorActionPreference = 'Continue'
Set-Location -LiteralPath $PSScriptRoot

function Stop-HiveTree {
    param([int]$ProcessId)
    if ($ProcessId -le 0) { return }
    $children = Get-CimInstance Win32_Process -Filter "ParentProcessId=$ProcessId" -ErrorAction SilentlyContinue
    if ($children) {
        foreach ($child in $children) {
            Stop-HiveTree -ProcessId ([int]$child.ProcessId)
        }
    }
    Stop-Process -Id $ProcessId -Force -ErrorAction SilentlyContinue
}

foreach ($name in @('paper', 'serve', 'dashboard')) {
    $pidFile = Join-Path $PSScriptRoot ".hive\$name.pid"
    if (-not (Test-Path -LiteralPath $pidFile)) { continue }
    $raw = Get-Content -LiteralPath $pidFile -ErrorAction SilentlyContinue
    $procId = 0
    [void][int]::TryParse("$raw", [ref]$procId)
    Stop-HiveTree -ProcessId $procId
    Remove-Item -LiteralPath $pidFile -Force -ErrorAction SilentlyContinue
}

Write-Host "Hive has stopped. Your paper ledger is still in data\ledger.sqlite."
Write-Host "Start it again with .\start-hive.bat"
