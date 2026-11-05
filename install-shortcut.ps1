# Put Hive and Stop Hive shortcuts on the Windows desktop.
# The desktop may live under OneDrive. GetFolderPath finds the real folder.
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

$desktop = [Environment]::GetFolderPath('Desktop')
if (-not $desktop -or -not (Test-Path -LiteralPath $desktop)) {
    Write-Host "Windows did not tell us where the Desktop folder is."
    exit 1
}

$startBat = Join-Path $PSScriptRoot 'start-hive.bat'
$stopBat = Join-Path $PSScriptRoot 'stop-hive.bat'
if (-not (Test-Path -LiteralPath $startBat) -or -not (Test-Path -LiteralPath $stopBat)) {
    Write-Host "Run this from the Hive folder. start-hive.bat or stop-hive.bat is missing."
    exit 1
}

$shell = New-Object -ComObject WScript.Shell

$hive = $shell.CreateShortcut((Join-Path $desktop 'Hive.lnk'))
$hive.TargetPath = $startBat
$hive.WorkingDirectory = $PSScriptRoot
$hive.WindowStyle = 1
$hive.Description = 'Start Hive paper trading. No real orders.'
$hive.Save()

$stop = $shell.CreateShortcut((Join-Path $desktop 'Stop Hive.lnk'))
$stop.TargetPath = $stopBat
$stop.WorkingDirectory = $PSScriptRoot
$stop.WindowStyle = 1
$stop.Description = 'Stop Hive. The paper ledger is kept.'
$stop.Save()

Write-Host "Shortcuts are on the desktop: Hive, and Stop Hive."
Write-Host "Desktop folder: $desktop"

$programs = [Environment]::GetFolderPath('Programs')
if ($programs -and (Test-Path -LiteralPath $programs)) {
    $hiveMenu = $shell.CreateShortcut((Join-Path $programs 'Hive.lnk'))
    $hiveMenu.TargetPath = $startBat
    $hiveMenu.WorkingDirectory = $PSScriptRoot
    $hiveMenu.WindowStyle = 1
    $hiveMenu.Description = 'Start Hive paper trading. No real orders.'
    $hiveMenu.Save()

    $stopMenu = $shell.CreateShortcut((Join-Path $programs 'Stop Hive.lnk'))
    $stopMenu.TargetPath = $stopBat
    $stopMenu.WorkingDirectory = $PSScriptRoot
    $stopMenu.WindowStyle = 1
    $stopMenu.Description = 'Stop Hive. The paper ledger is kept.'
    $stopMenu.Save()
    Write-Host "Start Menu shortcuts: Hive, and Stop Hive."
    Write-Host "Start Menu folder: $programs"
} else {
    Write-Host "Start Menu folder was not found. Desktop shortcuts were still written."
}

Write-Host "Hive is paper trading only. The shortcuts do not place real orders."
Write-Host "Each shortcut opens start-hive.bat or stop-hive.bat. If start fails, that window stays open."
