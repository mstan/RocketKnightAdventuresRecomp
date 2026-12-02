<# Adapted from SuperMarioWorldRecomp/tools/make_release.ps1.
   Stage only the native binary, its dependency closure and allowlisted data.
   Never archive a build directory: CMake places the private ROM there.
#>
param(
  [Parameter(Mandatory = $true)][string]$Version,
  [string]$BuildDir = 'build-release/bin',
  [string]$Python = 'python',
  [string[]]$RuntimeBinDir = @(),
  [string]$EngineRoot = ''
)
$ErrorActionPreference = 'Stop'
if ($Version -notmatch '^\d+\.\d+\.\d+(-[A-Za-z0-9.]+)?$') { throw 'Invalid version' }
$root = Split-Path -Parent $PSScriptRoot
$build = if ([IO.Path]::IsPathRooted($BuildDir)) { $BuildDir } else { Join-Path $root $BuildDir }
$profileEngine = if ($EngineRoot) { $EngineRoot } elseif ($env:GENESIS_RECOMP_ROOT) { $env:GENESIS_RECOMP_ROOT } else { Join-Path $root 'segagenesisrecomp' }
. "$profileEngine/tools/release/GenesisRelease.ps1"
Assert-GenesisReleaseBuild -BuildDir $build
$out = Join-Path $root 'release-stage'
$name = "RocketKnightAdventuresRecomp-windows-x64-v$Version"
$stage = Join-Path $out "$name-$([Guid]::NewGuid().ToString('N'))"
$zip = Join-Path $out "$name.zip"
New-Item -ItemType Directory -Path $stage -Force | Out-Null
Copy-Item -LiteralPath (Join-Path $build 'RKARecomp.exe') -Destination $stage
Copy-Item -LiteralPath (Join-Path $build 'SDL2.dll') -Destination $stage
& $Python "$PSScriptRoot/release/stage_payload.py" --build $build --dest $stage --version $Version
if ($LASTEXITCODE) { throw 'Release payload validation failed' }
$engine = if ($EngineRoot) { $EngineRoot } elseif ($env:GENESIS_RECOMP_ROOT) { $env:GENESIS_RECOMP_ROOT } else { Join-Path $root 'segagenesisrecomp' }
. "$engine/tools/release/GenesisRelease.ps1"
Complete-GenesisReleaseStage -BuildDir $build -StageDir $stage -Archive $zip -SearchDirs (@($build) + $RuntimeBinDir)
