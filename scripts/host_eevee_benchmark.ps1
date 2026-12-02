<#
Runs the 4 Phase 0.5 EEVEE Rendering Acceptance Tests on the normal Windows desktop (WinSta0\Default).
Records: renderer, graphics backend, GPU utilization (when available), render time/frame, peak memory,
resolution, frame count, output file size, and errors into renders\benchmarks\host_eevee_report.json.
#>
$ErrorActionPreference = "Continue"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

$Blender = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
$Python  = "C:\Python314\python.exe"
$OutDir  = Join-Path $RepoRoot "renders\benchmarks\host_eevee"
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

function Run-BlenderBench {
    param(
        [string]$Name,
        [string]$Backend,
        [string]$ScriptPath,
        [string[]]$ExtraArgs,
        [int]$FrameCount,
        [string]$Resolution,
        [string]$OutputGlob
    )
    Write-Host "`n=== [$Name] Backend=$Backend Res=$Resolution Frames=$FrameCount ===" -ForegroundColor Yellow
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    $peakMemMB = 0.0
    $gpuSamples = @()

    # stale frames from an earlier run must never count as this run's output
    Remove-Item -Path $OutputGlob -Force -Confirm:$false -ErrorAction SilentlyContinue

    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = $Blender
    $argStr = "-b --gpu-backend $Backend -P `"$ScriptPath`" -- $($ExtraArgs -join ' ')"
    $psi.Arguments = $argStr
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true

    $proc = [System.Diagnostics.Process]::Start($psi)
    while (-not $proc.HasExited) {
        try {
            $proc.Refresh()
            $ws = $proc.WorkingSet64 / 1MB
            if ($ws -gt $peakMemMB) { $peakMemMB = [math]::Round($ws, 1) }
            $gpu = (Get-Counter '\GPU Engine(*engtype_3D)\Utilization Percentage' -ErrorAction SilentlyContinue).CounterSamples |
                   Measure-Object -Property CookedValue -Sum
            if ($gpu -and $gpu.Sum -gt 0) { $gpuSamples += [math]::Round($gpu.Sum, 1) }
        } catch {}
        Start-Sleep -Milliseconds 300
    }
    $stdout = $proc.StandardOutput.ReadToEnd()
    $stderr = $proc.StandardError.ReadToEnd()
    $sw.Stop()

    $totalSec = [math]::Round($sw.Elapsed.TotalSeconds, 3)
    $files = @(Get-ChildItem -Path $OutputGlob -ErrorAction SilentlyContinue | Where-Object { $_.Length -gt 0 })
    $written = $files.Count
    $ok = ($proc.ExitCode -eq 0) -and ($written -eq $FrameCount)
    # a failed or partial run has no per-frame time: requested frames are not rendered frames
    $perFrame = if ($ok) { [math]::Round($totalSec / $written, 3) } else { $null }
    $totalBytes = ($files | Measure-Object -Property Length -Sum).Sum
    if (-not $totalBytes) { $totalBytes = 0 }
    $avgGpu = if ($gpuSamples.Count -gt 0) { [math]::Round(($gpuSamples | Measure-Object -Average).Average, 1) } else { $null }

    $errSummary = ""
    if ($proc.ExitCode -ne 0) {
        $errSummary = ($stderr -split "`n" | Select-Object -Last 8) -join " | "
    }

    Write-Host "Exit=$($proc.ExitCode) Frames=$written/$FrameCount Total=${totalSec}s PerFrame=${perFrame}s PeakMem=${peakMemMB}MB Size=${totalBytes}B AvgGPU3D=$avgGpu%"
    return [ordered]@{
        name = $Name
        renderer = "BLENDER_EEVEE"
        graphics_backend = $Backend
        gpu_utilization_3d_pct = $avgGpu
        total_seconds = $totalSec
        render_time_per_frame_s = $perFrame
        peak_memory_mb = $peakMemMB
        resolution = $Resolution
        frames_requested = $FrameCount
        frames_written = $written
        success = $ok
        output_bytes = $totalBytes
        exit_code = $proc.ExitCode
        errors = $errSummary
    }
}

$results = @()
# Test 1: Representative single-frame EEVEE render (classroom + hero prototype)
$results += Run-BlenderBench -Name "1_single_frame_eevee_opengl" -Backend "opengl" `
    -ScriptPath (Join-Path $RepoRoot "scripts\bench_eevee_runner.py") `
    -ExtraArgs @("--mode","single","--out",(Join-Path $OutDir "test1_single")) -FrameCount 1 -Resolution "540x960" `
    -OutputGlob (Join-Path $OutDir "test1_single*.png")

# Test 2: 48-frame animation benchmark (540x960)
$results += Run-BlenderBench -Name "2_anim_48f_eevee_opengl" -Backend "opengl" `
    -ScriptPath (Join-Path $RepoRoot "scripts\bench_eevee_runner.py") `
    -ExtraArgs @("--mode","anim48","--out",(Join-Path $OutDir "test2_48f")) -FrameCount 48 -Resolution "540x960" `
    -OutputGlob (Join-Path $OutDir "test2_48f\*.png")

# Test 3: 5-second (120-frame) representative classroom animation (540x960)
$results += Run-BlenderBench -Name "3_classroom_120f_eevee_opengl" -Backend "opengl" `
    -ScriptPath (Join-Path $RepoRoot "scripts\bench_eevee_runner.py") `
    -ExtraArgs @("--mode","anim120","--out",(Join-Path $OutDir "test3_120f")) -FrameCount 120 -Resolution "540x960" `
    -OutputGlob (Join-Path $OutDir "test3_120f\*.png")

# Test 4: Final-resolution benchmark (1080x1920, 24 frames)
$results += Run-BlenderBench -Name "4_final_res_24f_eevee_opengl" -Backend "opengl" `
    -ScriptPath (Join-Path $RepoRoot "scripts\bench_eevee_runner.py") `
    -ExtraArgs @("--mode","final24","--out",(Join-Path $OutDir "test4_final24")) -FrameCount 24 -Resolution "1080x1920" `
    -OutputGlob (Join-Path $OutDir "test4_final24\*.png")

$reportPath = Join-Path $RepoRoot "renders\benchmarks\host_eevee_report.json"
$results | ConvertTo-Json -Depth 4 | Set-Content -Path $reportPath -Encoding UTF8
Write-Host "`nSaved host EEVEE benchmark report to $reportPath" -ForegroundColor Green
