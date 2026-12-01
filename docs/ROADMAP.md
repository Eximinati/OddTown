# Oddtown Studio — Development Roadmap

## Character Style Priorities
- **FIRST Launch Priority**: Style 02 — Roblox-like characters (independently designed / commercially cleared)
- **SECOND Launch Priority**: Style 05 — Voxel characters
- **THIRD Launch Priority**: Style 06 — Faceless characters
- **Future Styles**: Style 01 (Blocky), Style 03 (Fantasy), Style 04 (Robotic — *The Forbidden Protocol* is an optional future series)

## Phases
- **Phase 0 (Foundation & Benchmark — COMPLETE, `cd8df63`)**: Standalone repo cloned (`709befb`), hardware/Blender 5.3 diagnosed, upstream pipeline audited, initial `classroom` set & `blackboard_10s` Short compiled/validated (`0 problem(s)`).
- **Phase 0.5 (Visual Quality & Rendering Recovery — CURRENT, branch `phase-0.5-visual-recovery`)**:
  - Establish user-authorized host desktop EEVEE render & benchmark workflow (`WinSta0\Default`).
  - Overhaul **Roblox-like character prototype** (Style 02) with layered hoodie/clothes, stylized hair clumps, 7 readable expressions, matte stylized materials, and interchangeable accessory — commercially cleared.
  - Overhaul **classroom environment** (architecture, furniture, lived-in props, reusable `setlib` spots) & **cinematic AgX lighting presets** (bright daytime + dramatic mystery).
  - Upgrade `blackboard_10s` camera composition, story visualization, pacing/captions, and Kokoro commercial-use evaluation.
  - Deliver before/after comparisons, 3 hero frames, and 5–10s motion test for visual approval.
- **Phase 1 (Roblox-like Production Pack — Dec 2–3)**: Expand approved Style 02 prototype into full reusable cast (students, teachers, townsfolk) + outfit/hair library + host EEVEE production verification.
- **Phase 2 (Environment Production Pack — Dec 3–4)**: Build reusable modern/suburban story locations (hallway, home/bedroom, town street, cafe/park) with daytime/mystery lighting presets.
- **Phase 3 (Shorts Launch Production — Dec 4–5)**: Produce publishable 30s Roblox-like Shorts using 100% cleared assets + Kokoro offline TTS + host EEVEE `1080×1920` renders.
- **Phase 4 (Long-Form 16:9 Support — Dec 5)**: Parameterize `ASPECT` in `shots.py` & `shot_check.py` and height-normalize captions in `post.py`; produce 5–10 min episode pilot (`1920×1080`).
- **Phase 5 (Weekend Launch — Dec 5–6, 2026 & Beyond)**: Launch recurring cadence (2 daily Shorts + 1 weekly episode); later phases introduce Style 05 (Voxel), Style 06 (Faceless), and optional Style 04 (*The Forbidden Protocol*).
