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

## Hardware & Render Environment (current, 2026-12-05)
- **CPU** Intel Core i7-4790 (4C/8T), **RAM** 16 GB, **GPU** Intel HD Graphics 4600 (the only GPU Windows lists; do not investigate the old RX 590), Windows 10.
- **Renderer**: **Blender 3.6.23** legacy EEVEE (`C:/Program Files/Blender Foundation/Blender 3.6/blender.exe`, set in `settings.json`): about 3-20 s per 540x960 frame.
  Blender 5.3 crashes on this GPU (missing OpenGL extensions): do not use it. Never mix Blender versions inside one video. Details: `docs/phase_1b/notes_blender36.md`.
- **One Blender job at a time** (the tools take a GPU lock); previews are 540x960 (960x540 landscape). **1080p is unqualified**: it needs its own bounded authorization, and a full final is not run without it.
- FFmpeg `C:/ffmpeg/bin/ffmpeg.exe`, Python 3.12 (`oddtown-studio/.venv`) or the system Python.
- Antigravity's `run_command` runs in an isolated desktop where Blender cannot open a GPU context: launch renders from a normal terminal, or let the person run them.

## The /oddtown master skill (Phase 2)
- **Claude Code**: type `/oddtown <what you want>` (`.claude/skills/oddtown/SKILL.md`). **Codex / Antigravity**: `.agents/skills/oddtown/SKILL.md` and `.agent/skills/oddtown/SKILL.md` point at the same file; both use the same tools.
  Discovery is verified for Claude Code and Antigravity (`.agent/skills/oddtown/SKILL.md`); Codex discovery is unverified here.
- Deterministic tools: `python tools/oddtown.py route|assets|styles|prefs|project|script|ideas|lessons|performance|series|estimate` (docstring lists every command).
- Knowledge (load only what the task needs): `production/README.md`. Memory: `memory/*.json`, `series/<id>/`, `bounce/clips/<name>/project.json`. Guide: `docs/phase_2/oddtown_guide.md`.
- Gates: user approvals are the user's own words only; paid/large downloads/new render workloads/commercial asset approval/final approval/publication need a question first; nothing is pushed or published automatically.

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
python make_video.py final <name> --authorize-1080p   # unqualified: only with the user's explicit authorization
python tools/oddtown.py project resume
```

<!-- ARCHEUS:MEMORY:START -->
## Project memory (archeus — auto-maintained)
<!-- Written by archeus from this project's semantic memory graph. Do not edit here — the next pass replaces it. Rebuild: the project's Memory tab -> Build with Claude -->

- **oddtown-studio** — Module for converting real Roblox assets (models, avatars, animations, clothing) into render-ready geometry and textures for Blender by parsing…
  modules: rbx, docs/subphase_1_1b, renders, series, production/writing, production (+22)
- lessons: 40 learned
  · Never fabricate approval or ratings; user must explicitly approve before marking — Project requirement: no approvals are real until the user states them explicitly. Test passes…
  · Independent code review catches render-blocking bugs early — Having Codex review code before rendering large batches found critical bugs (board text…
  · Render recovery with BOUNCE_RESUME — When renders interrupt, use `BOUNCE_RESUME=1 python bounce/tools/story_render.py` to resume…
- depends: tools → rbx, (root) → rbx, tests → bounce/core
Detail on demand: run `archeus recall "<topic>"` (Bash) for the task-relevant subgraph of this project's memory.
<!-- ARCHEUS:MEMORY:END -->
