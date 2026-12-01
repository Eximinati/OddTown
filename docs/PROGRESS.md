# Oddtown Studio — Progress Log

## 2026-12-01 — Phase 0.5 Visual Quality & Rendering Recovery (`phase-0.5-visual-recovery`)
- Branched `phase-0.5-visual-recovery` from `cd8df63177f13affa3d9d13418c7933d4f11864a` (preserving Phase 0 narration, bakes, audio mix, and `classroom` story).
- Corrected project scope & docs (`AGENTS.md`, `ROADMAP.md`, `ART_DIRECTION.md`, `ARCHITECTURE_AUDIT.md`, `.agents/skills/*`): Style 02 (Roblox-like) is FIRST launch priority; Style 05 (Voxel) SECOND; Style 06 (Faceless) THIRD; *The Forbidden Protocol* (robotic) is optional future series.
- Built host desktop EEVEE render & 4-test benchmark workflow (`scripts/host_render.{ps1,bat}`, `scripts/host_eevee_benchmark.{ps1,bat}`, `scripts/bench_eevee_runner.py`).
- Built independent Style 02 character prototype (`blender/stylized_import.py`, `blender/stylized_faces.py`): 100% cleared, R6 6-joint compatible, layered hoodie/pockets/drawstrings/cuffs/trousers/sneakers, sculpted hair clumps, 7 expressions, matte stylized materials, interchangeable backpack/cap.
- Overhauled `classroom.py` + `classroom.json` and added `bounce/render/lighting_presets.py` (`AgX`, `bright_daytime_classroom` & `dramatic_mystery_classroom`).
- Upgraded `blackboard_10s/plan.json` camera blocking, chalk-writing action, and coffee-mug insert reveal (`make_video.py check` -> `0 problem(s)`).

## 2026-12-01 — Phase 0 + Classroom Short Production
- Cloned `CocajolaOffical/town-story-engine` (`709befbdfc002d8065014fffa1e86fe174f5b930`, MIT) into `d:\3d_animation_videoo\oddtown-studio`.
- Verified toolchain: Windows 10 (10.0.19045), i7-4790, RX 590 GME, 16 GB RAM, Blender 5.3.0, FFmpeg 2026-09-10, Python 3.14.7 & 3.12.10 (`.venv`).
- Diagnosed sandbox GPU constraint: `BLENDER_EEVEE` and GPU Compositor crash inside `WinSta0\exebox-*` due to missing WGL ICD (`WGL_ARB_extensions_string`) / Vulkan init failure; verified Cycles CPU (`compositor_device='CPU'`) renders cleanly for keyframe QA (~11.4 s/frame at 540×960).
- Created original procedural `classroom` set (`bounce/render/setlib/classroom.{py,json}`).
- Produced 30s Short `blackboard_10s`:
  - `script.txt` (103 words, 7 beats, 29.86s), `vo.wav` (`edge-tts` `en-US-AndrewNeural`), `timings.json` (`pocketsphinx` aligned).
  - `plan.json` validated to `0 problem(s)` via `make_video.py check`.
  - `audio/final_audio.wav` mastered (`-14 LUFS`, 39 SFX events + ducked music bed).
  - Rendered and visually inspected key frames across all 7 beats; fixed desk occlusion, clock bezel, blackboard sign height, and teacher expression triggers.
- Executed Section 13.E original-character feasibility test (`echo_feasibility.png`, 17.3 s Cycles CPU at 540×960): verified a beveled-box procedural robot (`Echo`) driven cleanly by `anim.py` walk/bounce keyframes inside `classroom`.
- Authored `AGENTS.md`, `assets/manifest.json`, `docs/{ARCHITECTURE_AUDIT,ASSET_LICENSES,ART_DIRECTION,PRODUCTION_GUIDE,BENCHMARKS,ROADMAP}.md`, `series/forbidden-protocol/*`, and 3 workspace skills under `.agents/skills/`.
- **Next**: Run `python make_video.py preview blackboard_10s` and `python make_video.py final blackboard_10s` on host interactive desktop (`WinSta0\Default`) for full 717-frame EEVEE encoding, then begin Phase 1.
