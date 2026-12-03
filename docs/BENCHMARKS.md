# Oddtown Studio — Hardware & Rendering Benchmarks (Phase 0)

## Verified Machine & Toolchain
- **OS**: Microsoft Windows 10 Pro Education (`10.0.19045`)
- **CPU**: Intel Core i7-4790 @ 3.60 GHz (4 cores / 8 threads)
- **GPU**: AMD Radeon RX 590 GME (Driver `31.0.21927.4000`, Polaris architecture)
- **RAM**: 15.94 GB total (~5.08 GB free during active IDE session)
- **Storage**: Drive `C:` 19.62 GB free, Drive `D:` 118.11 GB free (all workspace, caches, and renders kept on `D:`)
- **Blender**: `5.3.0` (`C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`)
- **FFmpeg / FFprobe**: `2026-09-10-git-fd7c73d01e` (`C:\ffmpeg\bin\`)
- **Python**: `3.14.7` (system with all deps) & `3.12.10` (`oddtown-studio\.venv`)

## Measured Rendering Benchmarks (Cycles CPU — Sandbox)
> Note: Inside Antigravity's isolated `exebox-*` desktop (`WinSta0\exebox-*`), `BLENDER_EEVEE` and Blender's GPU Compositor crash (`EXCEPTION_ACCESS_VIOLATION` in `GPU_fence_signal` due to missing `WGL_ARB_extensions_string` and Vulkan init failure). Cycles HIP also reports `HIPEW initialization failed` (Polaris GFX803 is unsupported by Blender 5.3 HIP). All in-sandbox renders below were measured on **Cycles CPU** with `compositor_device='CPU'`.

| Test Scene | Renderer | Resolution | Samples | Measured Time / Frame | Extrapolated 30s (720f) |
|---|---|---|---|---|---|
| Default cube smoke | Cycles CPU | 320×240 | 4 | **1.95 s** | ~23.4 min (estimate) |
| Upstream `demo` | Cycles CPU | 540×960 | 8 | **20.59 s** | ~4.1 hrs (estimate) |
| Upstream `demo` | Cycles CPU | 540×960 | 4 | **15.26 s** | ~3.05 hrs (estimate) |
| Upstream `demo` | Cycles CPU | 1080×1920 | 4 | **45.48 s** | ~9.1 hrs (estimate) |
| `classroom` (`blackboard_10s`) | Cycles CPU | 540×960 | 4 | **8.75 – 17.16 s** (avg ~11.4 s) | ~2.3 hrs (estimate) |
| `classroom` (`echo_feasibility`) | Cycles CPU | 540×960 | 4 | **17.3 s** (total render job) | ~3.5 hrs (estimate) |

## Audio & Pipeline Timings (Measured)
- `make_video.py voice blackboard_10s --target 30`: `edge-tts` (`en-US-AndrewNeural`) + `pocketsphinx` forced alignment (`103` words, `29.9s`) completed in **~8 s**.
- `make_video.py check blackboard_10s`: **~4 s** across all 7 segments.
- `audio_tools/mix.py 29.864`: 38–39 SFX events + ducked music bed + `-14 LUFS` mastering completed in **~3 s**.

## Production Conclusion
Cycles CPU is practical inside the agent sandbox for **keyframe visual inspection** (10–17 frames in ~2 minutes), whereas full 720-frame Shorts (`preview` & `final`) must run with **EEVEE on the host interactive Windows desktop** (`WinSta0\Default`) where RX 590 OpenGL/Vulkan hardware acceleration is active.

## 2026-12-03 — EEVEE on the RX 590 is unstable
`blackboard_s02` (717 frames, 540x960) rendered several times from the Claude Code shell. Later the same day the
movement test crashed in all 7 parts and all 4 benchmark tests crashed (`EXCEPTION_ACCESS_VIOLATION`, 0 frames).
The owner reports screen lines and stops.

**Windows logs (read 2026-12-03):** repeated "Display driver amdwddmg stopped responding and has successfully
recovered" (event 4101) and "rebooted without cleanly shutting down" (Kernel-Power 41), on several days since at
least 2026-11-21, which is before this project was cloned. Driver resets today at 03:07-03:08 and 12:08-12:09
coincide with renders. `dwm.exe` also crashed once inside the AMD driver (`atidxx64.dll`, driver 31.0.21927.4000).
The Blender crash is in `GPU_fence_signal` during GPU context creation, so after a reset every new render fails at
start. Rendering can trigger the problem; the underlying cause (driver, heat, power, card) is not identified.
Render one job at a time at most, and only after the owner agrees.

**Gentle mode** (added 2026-12-03): `"gentle_gpu": true` in `settings.json` renders one
segment at a time, one frame at a time with a rest (`gpu_pause_seconds`), and stops at the first crash. Quality is
"medium" by the owner's choice (2026-12-03): compositor as in normal mode, at most 24 samples, and in final quality
ray tracing with 2 shadow rays and 8 shadow steps (normal final: 3 and 12). The final-quality setting is untested. `BOUNCE_RESUME=1` keeps frames
already drawn, only when the bake and render settings are unchanged.

Card tests 2026-12-03, 540x960, 8 samples, 0.5 s pause, no driver reset in any:
2 frames (29 s); 114 frames (677 s, compositor then on the processor); four runs of 17 frames with the compositor on
the card (114 s each, about 6.7 s per frame including start-up). Short runs do not show the card is stable.

