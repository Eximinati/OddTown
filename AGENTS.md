# Oddtown Studio — Agent & Production Guidelines

## Mission & Character Style Priorities
Produce original, high-quality, commercially monetizable 3D animated Shorts (~30s) and weekly episodes (5–10 min) on local hardware with zero paid API dependencies.

### Finalized Character Styles
- **Style 01**: Blocky characters
- **Style 02**: **Roblox-like characters — FIRST launch priority**
- **Style 03**: Fantasy characters
- **Style 04**: Robotic characters *(optional future series, e.g., The Forbidden Protocol — NOT primary launch objective)*
- **Style 05**: **Voxel characters — SECOND launch priority**
- **Style 06**: **Faceless characters — THIRD launch priority**

## Hardware & Render Environment
- **CPU**: Intel Core i7-4790 (4C/8T @ 3.60 GHz), **RAM**: 16 GB, **GPU**: AMD Radeon RX 590 GME, **OS**: Windows 10.
- **Blender**: Blender 5.3.0 (`C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`), FFmpeg 2026-09-10 (`C:\ffmpeg\bin\ffmpeg.exe`), Python 3.14 (`C:\Python314\python.exe`) / Python 3.12 (`oddtown-studio\.venv`).
- **Important Sandbox Note**: Antigravity's `run_command` executes in an isolated Windows desktop (`WinSta0\exebox-*`) where WGL ICD / Vulkan cannot bind to the GPU (`WGL_ARB_extensions_string` missing), causing `BLENDER_EEVEE` and GPU Compositor to crash.
  - Inside `run_command`: use Cycles CPU (`scene.render.engine = 'CYCLES'`, `scene.cycles.device = 'CPU'`, `scene.render.compositor_device = 'CPU'`) for keyframe visual inspection.
  - On the host interactive desktop (`WinSta0\Default`): `BLENDER_EEVEE` renders full animations rapidly (~0.2–0.5 s/frame).

### Update 2026-12-04 (Phase 1B): the RX 590 is dead
- Windows now lists only the **Intel HD Graphics 4600**. Blender 5.3 crashes on it (missing OpenGL extensions).
- **Blender 3.6** (`C:/Program Files/Blender Foundation/Blender 3.6/blender.exe`) runs on it: about 3 s per 540x960 frame.
  `settings.json` points `blender` at it and sets `gentle_gpu` false. Old copy: `renders/phase_1b/settings.before_igpu.json`.
- Blender 3.6 draws frame by frame (its animation mode ignores keyed `hide_render`) and has its own compositor path;
  see `docs/phase_1b/notes_blender36.md`. Do not mix Blender versions inside one video. 1080x1920 is not authorized.
- New Phase 1B systems: `docs/phase_1b/` (capability inventory, issue register, Phase 2 handoff, final report).

## Style 02 production candidates (Phase 1A, unapproved)
- Cast `s02:kai`, `s02:nora`, `s02:vance` (records `assets/style02/cast/`). Faces `bounce/core/face_state.py`; movement `bounce/moves/persona.py`; loader `blender/style02_cast.py`; interfaces `docs/phase_1a/CONTRACTS.md`.
- Extra plan verbs: `gaze`, `say` (that actor's dialogue only, never narration), `accent`, `pose: fear|cheer`; chalk words: `"style": "chalk"` on a sign.
- Checks: `python -m unittest discover tests`, `python tools/check_clearance.py <clip>`.

## Engineering Philosophy
1. Working end-to-end production > complex abstractions.
2. Reuse working engine code (`bounce/`); extend via `bounce/render/setlib/`, `bounce/clips/`, and `assets/` before modifying core modules.
3. Never use unknown-license or uncleared assets in publishable Oddtown series renders.
4. Always run `python make_video.py check <clip>` (must report `0 problem(s)`) and visually inspect rendered frames before finalizing.
5. Cache narration (`audio/vo.wav`), forced alignments (`timings.json`), and segment bakes (`segs/*/bake.json`).

## Key Commands
```powershell
python setup_check.py
python make_video.py cast
python make_video.py new <name> --text "..."
python make_video.py voice <name> --target 30
python make_video.py check <name>
python make_video.py preview <name>
python make_video.py final <name>
```

<!-- ARCHEUS:MEMORY:START -->
## Project memory (archeus — auto-maintained)
<!-- Written by archeus from this project's semantic memory graph. Do not edit here — the next pass replaces it. Rebuild: the project's Memory tab -> Build with Claude -->

- **oddtown-studio** — Module for converting real Roblox assets (models, avatars, animations, clothing) into render-ready geometry and textures for Blender by parsing…
  modules: rbx, docs/subphase_1_1b, renders, audio_tools, docs, docs/phase_1b (+17)
- lessons: 13 learned
  · Never fabricate approval or ratings; user must explicitly approve before marking — Project requirement: no approvals are real until the user states them explicitly. Test passes…
  · Independent code review catches render-blocking bugs early — Having Codex review code before rendering large batches found critical bugs (board text…
  · Render recovery with BOUNCE_RESUME — When renders interrupt, use `BOUNCE_RESUME=1 python bounce/tools/story_render.py` to resume…
- depends: tools → rbx, (root) → rbx, tools → (root)
Detail on demand: run `archeus recall "<topic>"` (Bash) for the task-relevant subgraph of this project's memory.
<!-- ARCHEUS:MEMORY:END -->
