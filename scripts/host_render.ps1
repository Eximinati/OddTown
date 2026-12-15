param(
    [Parameter(Mandatory=$true)][string]$Clip,
    [ValidateSet("preview","final","check","voice")][string]$Mode = "preview",
    [string]$Segs = "",
    [switch]$OnlyPost
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

$Python = "C:\Python314\python.exe"
if (-not (Test-Path $Python)) { $Python = "python" }

$ArgsList = @("make_video.py", $Mode, $Clip)
if ($Segs -ne "") { $ArgsList += @("--segs", $Segs) }
if ($OnlyPost) { $ArgsList += "--only-post" }

Write-Host "[Oddtown Host Render] Running: $Python $($ArgsList -join ' ')" -ForegroundColor Cyan
& $Python @ArgsList
exit $LASTEXITCODE
