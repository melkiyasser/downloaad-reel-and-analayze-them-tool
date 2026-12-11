# ReelKit launcher for Windows.
# First start: installs everything ReelKit needs into .\.runtime (nothing is installed system-wide).
# Every start: checks for updates once a day, then opens ReelKit in your browser.
$ErrorActionPreference = "Stop"
$App = Split-Path -Parent $PSScriptRoot
Set-Location $App
$RT = Join-Path $App ".runtime"
New-Item -ItemType Directory -Force -Path $RT | Out-Null
$env:UV_INSTALL_DIR = Join-Path $RT "uv"
$env:UV_NO_MODIFY_PATH = "1"
$env:INSTALLER_NO_MODIFY_PATH = "1"
$env:UV_PYTHON_INSTALL_DIR = Join-Path $RT "python"
$env:UV_CACHE_DIR = Join-Path $RT "cache"
$env:UV_PYTHON_PREFERENCE = "only-managed"

function Say($m) { Write-Host "  $m" }
function Fail($m) {
  Write-Host ""
  Write-Host "  X $m" -ForegroundColor Red
  Say "Check your internet connection and start ReelKit again."
  Say "If it keeps happening, delete the .runtime folder inside the ReelKit folder and retry."
  exit 1
}

Write-Host ""
Write-Host "  ReelKit" -ForegroundColor White
Write-Host "  -------"

function Find-Uv {
  foreach ($p in @((Join-Path $RT "uv\uv.exe"), (Join-Path $RT "uv\bin\uv.exe"))) { if (Test-Path $p) { return $p } }
  return $null
}
$UV = Find-Uv
if (-not $UV) {
  Say "First start: setting ReelKit up. This takes a few minutes, only this once."
  Say "1/3  Getting the installer..."
  try {
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    $script = Invoke-RestMethod "https://astral.sh/uv/install.ps1"
    Invoke-Expression $script *> (Join-Path $RT "uv-install.log")
  } catch { Fail "Couldn't download the installer: $($_.Exception.Message)" }
  $UV = Find-Uv
  if (-not $UV) { Fail "Couldn't download the installer (details in .runtime\uv-install.log)." }
}
$env:REELKIT_UV = $UV
$ErrorActionPreference = "Continue"

$Venv = Join-Path $RT "venv"
$Py = Join-Path $Venv "Scripts\python.exe"
if (-not (Test-Path $Py)) {
  Say "2/3  Getting Python (private to ReelKit)..."
  & $UV venv -q --python 3.12 $Venv
  if ($LASTEXITCODE -ne 0) { Fail "Couldn't set up Python." }
}

function Install-Deps {
  $want = (Get-FileHash requirements.txt -Algorithm SHA256).Hash
  $stampFile = Join-Path $RT ".deps"
  $have = if (Test-Path $stampFile) { (Get-Content $stampFile -Raw).Trim() } else { "" }
  if ($have -ne $want) {
    Say "3/3  Installing the video engine and converter..."
    & $UV pip install -q --python $Py -r requirements.txt
    if ($LASTEXITCODE -ne 0) { Fail "Couldn't install ReelKit's parts." }
    Set-Content -Path $stampFile -Value $want
  }
}
Install-Deps

& $Py -m reelkit.updates --auto
if ($LASTEXITCODE -eq 10) { Install-Deps }

$flag = @()
while ($true) {
  & $Py -m reelkit @flag
  $code = $LASTEXITCODE
  if ($code -ne 3) { break }   # 3 = restart after an update
  Say "Restarting ReelKit..."
  Install-Deps
  $flag = @("--no-browser")
}
if ($code -ne 0) { Fail "ReelKit stopped unexpectedly (code $code)." }
exit 0
