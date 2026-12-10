<#
  PS2Recomp-Port: install the local Windows 11 toolchain (optional; CI does the builds).
  Right-click > Run with PowerShell, or:  powershell -ExecutionPolicy Bypass -File scripts\setup-windows.ps1 [-DryRun]

  Installs with winget: Git, CMake, Ninja, Python 3.12, Temurin JDK 21 (Ghidra), Temurin JDK 17 (Android/Gradle),
  Visual Studio 2022 Build Tools (C++ workload + clang-cl), Android Studio.
  Downloads into %USERPROFILE%\PS2Port\tools: Ghidra 12.2 + the matching EmotionEngine Reloaded extension.
#>
param([switch]$DryRun)
$ErrorActionPreference = 'Stop'
$GhidraVersion = '12.2'
$Tools = Join-Path $env:USERPROFILE 'PS2Port\tools'

function Step($msg) { Write-Host "== $msg" -ForegroundColor Cyan }
function Winget($id, $extra = @()) {
  Step "winget $id"
  if ($DryRun) { return }
  winget install --id $id -e --accept-source-agreements --accept-package-agreements @extra
  if ($LASTEXITCODE -ne 0 -and $LASTEXITCODE -ne -1978335189) { throw "winget $id failed ($LASTEXITCODE)" }
}

if (-not (Get-Command winget -ErrorAction SilentlyContinue)) { throw 'winget not found (install "App Installer" from the Microsoft Store)' }

Winget 'Git.Git'
Winget 'Kitware.CMake'
Winget 'Ninja-build.Ninja'
Winget 'Python.Python.3.12'
Winget 'EclipseAdoptium.Temurin.21.JDK'
Winget 'EclipseAdoptium.Temurin.17.JDK'
Winget 'Microsoft.VisualStudio.2022.BuildTools' @('--override', '--wait --passive --add Microsoft.VisualStudio.Workload.VCTools --add Microsoft.VisualStudio.Component.VC.Llvm.Clang --add Microsoft.VisualStudio.Component.VC.CMake.Project --includeRecommended')
Winget 'Google.AndroidStudio'

Step "Ghidra $GhidraVersion + EmotionEngine Reloaded -> $Tools"
if (-not $DryRun) {
  New-Item -ItemType Directory -Force -Path $Tools | Out-Null
  $h = @{ 'User-Agent' = 'PS2Recomp-Port' }
  $g = Invoke-RestMethod -Headers $h "https://api.github.com/repos/NationalSecurityAgency/ghidra/releases/tags/Ghidra_${GhidraVersion}_build"
  $ga = $g.assets | Where-Object { $_.name -like "ghidra_${GhidraVersion}_PUBLIC_*.zip" } | Select-Object -First 1
  $gz = Join-Path $Tools $ga.name
  if (-not (Test-Path $gz)) { Invoke-WebRequest -Headers $h $ga.browser_download_url -OutFile $gz }
  Expand-Archive -Force $gz $Tools
  $ghidra = Get-ChildItem $Tools -Directory | Where-Object { $_.Name -like "ghidra_${GhidraVersion}_PUBLIC*" } | Select-Object -First 1
  $e = Invoke-RestMethod -Headers $h 'https://api.github.com/repos/chaoticgd/ghidra-emotionengine-reloaded/releases/latest'
  $ea = $e.assets | Where-Object { $_.name -like "ghidra_${GhidraVersion}_*" } | Select-Object -First 1
  if (-not $ea) { throw "no EmotionEngine Reloaded build for Ghidra $GhidraVersion in $($e.tag_name)" }
  $ez = Join-Path $Tools $ea.name
  Invoke-WebRequest -Headers $h $ea.browser_download_url -OutFile $ez
  Expand-Archive -Force $ez (Join-Path $ghidra.FullName 'Ghidra\Extensions')
  [Environment]::SetEnvironmentVariable('GHIDRA_INSTALL_DIR', $ghidra.FullName, 'User')
  Write-Host "Ghidra: $($ghidra.FullName)  (GHIDRA_INSTALL_DIR set for your user)"
}
Step 'done. Open a new "x64 Native Tools Command Prompt for VS 2022" before building locally.'
