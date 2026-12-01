# Oddtown Studio — Progress Log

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
