param(
  [string]$ProjectRoot = (Split-Path -Parent $MyInvocation.MyCommand.Path),
  [string]$OneDriveTarget = "$env:OneDrive\Hive\mobile-downloads",
  [string]$RcloneRemote = "",
  [string]$RcloneTarget = "hive/mobile-downloads"
)
$ErrorActionPreference = 'Stop'
$source = (Resolve-Path (Join-Path $ProjectRoot '..\..')).Path
$stage = Join-Path $source '.mobile-sync'
New-Item -ItemType Directory -Force -Path $stage | Out-Null

# Copy only the reproducible, non-secret mobile deliverables.
$items = @('README.md','docs\RUN_HIVE.md','docs\HIVE_WORKFLOW.md','docs\HIVE_PLATFORM_PLAN.md','dashboard','hive_python_scripts_mobile.zip')
foreach ($item in $items) {
  $path = Join-Path $source $item
  if (Test-Path -LiteralPath $path) {
    $destination = Join-Path $stage $item
    if ((Get-Item $path).PSIsContainer) { Copy-Item $path $destination -Recurse -Force }
    else { New-Item -ItemType Directory -Force -Path (Split-Path $destination) | Out-Null; Copy-Item $path $destination -Force }
  }
}

if (Test-Path $OneDriveTarget) {
  New-Item -ItemType Directory -Force -Path $OneDriveTarget | Out-Null
  robocopy $stage $OneDriveTarget /MIR /NFL /NDL /NJH /NJS /NP | Out-Null
  if ($LASTEXITCODE -gt 7) { throw "OneDrive copy failed with exit code $LASTEXITCODE" }
  Write-Output "Synced to OneDrive: $OneDriveTarget"
} else { Write-Warning "OneDrive target not found: $OneDriveTarget" }

if ($RcloneRemote) {
  if (-not (Get-Command rclone -ErrorAction SilentlyContinue)) { throw 'rclone is not installed or not on PATH.' }
  & rclone copy $stage "$RcloneRemote`:$RcloneTarget" --create-empty-src-dirs
  if ($LASTEXITCODE -ne 0) { throw "rclone copy failed with exit code $LASTEXITCODE" }
  Write-Output "Synced with rclone: $RcloneRemote`:$RcloneTarget"
}
