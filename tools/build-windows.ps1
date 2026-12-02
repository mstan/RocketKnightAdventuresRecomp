# Product inputs for the shared MinGW build command.
param(
  [string]$Version = '1.0.3',
  [string]$BuildDir = 'build-release',
  [string]$Rom = '',
  [string]$Python = 'python',
  [string]$EngineRoot = '',
  [int]$Jobs = 3,
  [switch]$NoPackage
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$engine = if ($EngineRoot) { $EngineRoot } elseif ($env:GENESIS_RECOMP_ROOT) { $env:GENESIS_RECOMP_ROOT } else { Join-Path $root 'segagenesisrecomp' }
if (-not $Rom) { $Rom = Join-Path $root 'game/rka.bin' }
$profile = if ($NoPackage) { 'quick' } else { 'release' }
& "$engine/tools/build_windows.ps1" -ProjectRoot $root -BuildDir $BuildDir -Profile $profile `
  -Python $Python -EngineRoot $engine -Jobs $Jobs -CMakeArgs @("-DRKA_BUILD_VERSION=$Version") -Rom @($Rom) -Prefix @('rka') -Target @('RKARecomp')
if (-not $NoPackage) {
  $build = if ([IO.Path]::IsPathRooted($BuildDir)) { $BuildDir } else { Join-Path $root $BuildDir }
  & "$PSScriptRoot/make_release.ps1" -Version $Version -BuildDir "$build/bin" -Python $Python -EngineRoot $engine
}
