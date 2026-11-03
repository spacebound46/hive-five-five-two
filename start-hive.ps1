# Start Hive on Windows. Paper trading only. No exchange keys.
# If Windows will not run this file, double-click start-hive.bat instead.
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

function Write-PythonHelp {
    Write-Host @'

Python 3.11 or newer is not installed, or it is not on your PATH.

Install Python 3.12 from:
  https://www.python.org/downloads/

On the first screen of the installer, check "Add python.exe to PATH".
Then close this window, open a new PowerShell, and run:
  powershell -NoProfile -ExecutionPolicy Bypass -File .\start-hive.ps1

'@
}

function Write-NodeHelp {
    Write-Host @'

Node.js 20 or newer is not installed, or it is too old.

Install it from:
  https://nodejs.org/

Choose the 20 LTS button, or any newer version.
Then close this window, open a new PowerShell, and run:
  powershell -NoProfile -ExecutionPolicy Bypass -File .\start-hive.ps1

'@
}

function Find-Python {
    foreach ($name in @('py', 'python', 'python3')) {
        $cmd = Get-Command $name -ErrorAction SilentlyContinue
        if (-not $cmd) { continue }
        if ($name -eq 'py') {
            & py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)"
            if ($LASTEXITCODE -eq 0) { return @('py', '-3') }
        } else {
            & $name -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)"
            if ($LASTEXITCODE -eq 0) { return @($name) }
        }
    }
    Write-PythonHelp
    exit 1
}

function Test-Node {
    $node = Get-Command node -ErrorAction SilentlyContinue
    $npm = Get-Command npm -ErrorAction SilentlyContinue
    if (-not $node -or -not $npm) {
        Write-NodeHelp
        exit 1
    }
    $major = [int](& node -p "Number(process.versions.node.split('.')[0])")
    if ($major -lt 20) {
        Write-Host "This computer has Node $(node -v). Hive needs Node 20 or newer."
        Write-NodeHelp
        exit 1
    }
}

$pythonCmd = Find-Python
Test-Node
New-Item -ItemType Directory -Force -Path logs, data, .hive | Out-Null

if ($args.Count -gt 0 -and $args[0] -eq '--check') {
    if ($pythonCmd[0] -eq 'py') { & py -3 --version } else { & $pythonCmd[0] --version }
    Write-Host "Node: $(node -v)"
    Write-Host "npm: $(npm -v)"
    Write-Host "Ready to install Hive."
    exit 0
}

if ($args.Count -gt 0 -and $args[0] -eq '--dry-run') {
    Write-Host "Would create a Python environment in .venv and install Hive."
    Write-Host "Would run npm install in dashboard\ the first time."
    Write-Host "Would download public prices with: python -m hive data pull --venue coinbaseexchange --symbols BTC/USD,ETH/USD,SOL/USD --timeframes 1h,4h"
    Write-Host "Would start, in the background:"
    Write-Host "  python -m hive paper --loop --symbols BTC/USD,ETH/USD,SOL/USD --timeframe 1h --venue coinbaseexchange --ledger data/ledger.sqlite"
    Write-Host "  python -m hive serve --ledger data/ledger.sqlite --cache data/cache --venue coinbaseexchange"
    Write-Host "  VITE_HIVE_MODE=live npm run dev -- --host 127.0.0.1 --port 5173"
    Write-Host "Would open http://127.0.0.1:5173"
    Write-Host "This is paper trading. Hive does not place real orders."
    exit 0
}

if ($args.Count -gt 0) {
    Write-Host "Unknown option: $($args[0])"
    exit 2
}

Write-Host "Hive is paper trading only. It will not place real orders or ask for an exchange key."

$venvPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $venvPython)) {
    if ($pythonCmd.Length -eq 2) {
        & py -3 -m venv .venv
    } else {
        & $pythonCmd[0] -m venv .venv
    }
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Could not create the Python environment."
        exit 1
    }
}

& $venvPython -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $venvPython -m pip install -e .
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$vite = Join-Path $PSScriptRoot 'dashboard\node_modules\.bin\vite.cmd'
if (-not (Test-Path -LiteralPath $vite)) {
    Write-Host "Installing the dashboard (first run only)..."
    Push-Location (Join-Path $PSScriptRoot 'dashboard')
    & npm install
    $npmCode = $LASTEXITCODE
    Pop-Location
    if ($npmCode -ne 0) { exit $npmCode }
}

if ($env:HIVE_SKIP_PULL -ne '1') {
    Write-Host "Downloading public Bitcoin, Ethereum, and Solana prices..."
    & $venvPython -m hive data pull --venue coinbaseexchange --symbols BTC/USD,ETH/USD,SOL/USD --timeframes 1h,4h
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Could not download prices. Check the internet connection, then run start-hive again."
        exit 1
    }
}

function Start-HiveProcess {
    param(
        [string]$Name,
        [string[]]$ArgumentList
    )
    $outLog = Join-Path $PSScriptRoot "logs\$Name.log"
    $errLog = Join-Path $PSScriptRoot "logs\$Name.err.log"
    if (Test-Path -LiteralPath $outLog) { Remove-Item -LiteralPath $outLog -Force }
    if (Test-Path -LiteralPath $errLog) { Remove-Item -LiteralPath $errLog -Force }
    $proc = Start-Process -FilePath $venvPython -ArgumentList $ArgumentList -WorkingDirectory $PSScriptRoot -WindowStyle Hidden -RedirectStandardOutput $outLog -RedirectStandardError $errLog -PassThru
    Set-Content -LiteralPath (Join-Path $PSScriptRoot ".hive\$Name.pid") -Value $proc.Id
    return $proc
}

if ($env:HIVE_SKIP_PAPER -ne '1') {
    $paperArgs = @(
        '-m', 'hive', 'paper', '--loop',
        '--symbols', 'BTC/USD,ETH/USD,SOL/USD',
        '--timeframe', '1h',
        '--venue', 'coinbaseexchange',
        '--ledger', 'data/ledger.sqlite'
    )
    if ($env:HIVE_MAX_CYCLES) {
        $paperArgs += @('--max-cycles', $env:HIVE_MAX_CYCLES)
    }
    Start-HiveProcess -Name 'paper' -ArgumentList $paperArgs | Out-Null
}

Start-HiveProcess -Name 'serve' -ArgumentList @(
    '-m', 'hive', 'serve',
    '--ledger', 'data/ledger.sqlite',
    '--cache', 'data/cache',
    '--venue', 'coinbaseexchange',
    '--host', '127.0.0.1',
    '--port', '8000'
) | Out-Null

$env:VITE_HIVE_MODE = 'live'
$env:VITE_HIVE_API_BASE = 'http://127.0.0.1:8000'
$npmCmd = (Get-Command npm.cmd -ErrorAction SilentlyContinue)
if (-not $npmCmd) { $npmCmd = Get-Command npm }
$dashOut = Join-Path $PSScriptRoot 'logs\dashboard.log'
$dashErr = Join-Path $PSScriptRoot 'logs\dashboard.err.log'
if (Test-Path -LiteralPath $dashOut) { Remove-Item -LiteralPath $dashOut -Force }
if (Test-Path -LiteralPath $dashErr) { Remove-Item -LiteralPath $dashErr -Force }
$dash = Start-Process -FilePath $npmCmd.Source -ArgumentList @('run', 'dev', '--', '--host', '127.0.0.1', '--port', '5173') -WorkingDirectory (Join-Path $PSScriptRoot 'dashboard') -WindowStyle Hidden -RedirectStandardOutput $dashOut -RedirectStandardError $dashErr -PassThru
Set-Content -LiteralPath (Join-Path $PSScriptRoot '.hive\dashboard.pid') -Value $dash.Id

function Wait-HiveUrl {
    param([string]$Url, [string]$Label)
    for ($i = 0; $i -lt 60; $i++) {
        try {
            $request = [System.Net.HttpWebRequest]::Create($Url)
            $request.Timeout = 2000
            $request.Method = 'GET'
            $response = $request.GetResponse()
            $response.Close()
            return $true
        } catch {
            Start-Sleep -Seconds 1
        }
    }
    Write-Host "$Label did not start. Look at the log files in the logs folder."
    return $false
}

$ledgerUp = Wait-HiveUrl -Url 'http://127.0.0.1:8000/api/v1/health' -Label 'The Hive ledger'
$dashUp = Wait-HiveUrl -Url 'http://127.0.0.1:5173' -Label 'The dashboard'
if (-not $ledgerUp -or -not $dashUp) {
    & (Join-Path $PSScriptRoot 'stop-hive.ps1')
    exit 1
}

Write-Host ""
Write-Host "Hive is running."
Write-Host "Dashboard: http://127.0.0.1:5173"
Write-Host "This is paper trading. Nothing is sent to an exchange."
Write-Host "To pause new trades: .\kill-hive.ps1"
Write-Host "To stop everything: .\stop-hive.ps1"
Write-Host "Notes are saved in the logs folder."

if ($env:HIVE_SKIP_BROWSER -ne '1') {
    Start-Process 'http://127.0.0.1:5173'
}
