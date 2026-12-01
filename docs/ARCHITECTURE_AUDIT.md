# Upstream Architecture Audit — `town-story-engine`

- **Repository**: `https://github.com/CocajolaOffical/town-story-engine`
- **Inspected Commit**: `709befbdfc002d8065014fffa1e86fe174f5b930` ("Town Story Engine: make 'In this town...' story Shorts with Claude")
- **License**: MIT License (`LICENSE`)

---

## 1. End-to-End Video Pipeline
1. **Story Input**: `make_video.py new <name> --text/--script` creates `script.txt`, `story.py` stub, and starter `plan.json`.
2. **TTS & Forced Alignment**: `make_video.py voice` calls `audio_tools/make_voice.py` (`edge-tts` default, `kokoro-onnx` offline fallback, `elevenlabs` optional) -> `vo_raw.*`, then `bounce/tools/vo_prep.py` + `audio_tools/narrate.py` trims silences, adjusts `atempo`, and aligns every word via `pocketsphinx` -> `audio/vo.wav` + `timings.json`.
3. **Scene Planning & Validation**: `plan.json` (beats with `set`, `place`, `do`, `props`, `signs`, `shots`, `life`, `sfx`) is compiled by `bounce/tools/plan_story.py` into `anim.Scene` segments. `make_video.py check` runs `picture_check.py` (verifies named objects/actions appear on screen), `S.collisions()` (body overlap), `shot_check.py` (`BACK`, `BLOCK`, `INSIDE`, `EDGE`, `TINY`, `CLIP`), hook motion check (`>= 2.5` studs in 1.0s), and shot duration (`<= 3.05s`).
4. **Animation Core**: `bounce/core/anim.py` simulates a 480 Hz semi-implicit damped spring (`SPRING_CLASS`: `std`, `light`, `pop`, `heavy`) + additive procedural layers (`walk.py`, `jump.py`, `fall.py`, `sit.py`, `act.py`, `crowd.py`, `use.py`) + automatic ground-contact solver -> outputs `bake.json`.
5. **Camera Direction**: `bounce/camera/shots.py` frames subjects using projected head top (`~34%` from top) + lens shift, exponential ease-out (`0.85/fr`) into constant drift, and beat impulses (`punch`, `shout`, `kick`, `whip`, `fly`, `shake`).
6. **Rendering**: `bounce/render/blender_render.py` builds the set (`sets.py` / `sets_school.py` / `setlib/*.py`), imports `avatar.json` rigs (`blender/rbx_import.py`), swaps 2D face textures per frame, applies compositor bloom + sRGB color grade, auto-computes DOF, and renders PNGs via `BLENDER_EEVEE`.
7. **Post-Processing & Assembly**: `bounce/tools/story_render.py` joins segment frames, applies `grade.py` (`vivid`), burns word-by-word Fredoka Bold captions + flash overlays (`post.py`), builds foley (`foley.py`), mixes/ducks/normalizes audio to `-14 LUFS` (`audio_tools/mix.py`), builds contact sheets, and encodes `libx264` (`crf 17`, `yuv420p`) + AAC `192k` into `out.mp4`.

---

## 2. Character Architecture
- **Construction**: `blender/rbx_import.py` builds 6 rigid-mesh parts (`Torso`, `Head`, `Right Arm`, `Left Arm`, `Right Leg`, `Left Leg`) parented to `Empty` joint pivots (`joint.rotation_mode = "XZY"` for limbs, `"XYZ"` for Torso/Head).
- **Roblox Coupling**:
  - `assets/avatars_classic/*` uses Roblox meshes/textures (`avatar.json`, `body.png`, `face.png`, `acc_*.png`).
  - `new_character.py` depends on a local Roblox Desktop install + optional `ROBLOX_API_KEY`.
  - **Crucially**, `anim.py` (`Scene.bake`) is **100% mesh-agnostic**: it outputs root `(x, y, z, yaw)` and joint Euler angles (`Torso`, `Head`, `Right Arm`, `Left Arm`, `Right Leg`, `Left Leg`) into `bake.json`. Custom non-Roblox robotic rigs (hierarchical mechanical joints or custom `.blend`/`.gltf` armatures mapped to those 6 joint channels) can reuse the entire spring animation, camera, and audio pipeline by adapting `rbx_import.py` or writing a sibling `robot_import.py`.
- **Expressions**: 20+ PNG face decals (`assets/generated/faces/*.png`) swapped onto the head material's `ShaderNodeTexImage` via `frame_change_pre`.
- **Accessories & Props**: Static accessories parented at import time (`avatar.json`); dynamic hand props (`_hand_item` / `proplib.py`) parented to `Right Arm` with per-frame `hide_render` windows.

---

## 3. Environment Architecture
- **Representation**: Procedural Blender meshes via `sets.py` (`Batch` merged geometry, `plane`, `box`, `tex_mat` ambientCG textures) and `setlib/<name>.py` + `<name>.json` metadata (`core/setinfo.py`).
- **External Assets**: Supports importing `.blend`/`.glb`/`.fbx` easily inside `setlib/` or `proplib.py` (currently `sets_school.py` uses `assets/models/` converted Roblox assets).
- **Cutaways & Occlusion**: Indoor rooms register walls/ceiling with `sets.cutaway(objs, point, normal)` and foreground obstacles with `sets.occluder(objs)` so cameras never get trapped behind walls or desks.
- **Lighting & Looks**: Named presets in `sets.py` (`day`, `night`, `interior`, `hall`, `hall_night`, `room`, `dusk`, `fog`, `aerial`).
- **Reusability**: Any `setlib/<name>.py` + `<name>.json` is automatically discovered across all future episodes.

---

## 4. Output Architecture & Limitations
- **Portrait-Only Assumptions Found**:
  1. `bounce/camera/shots.py:49`: `ASPECT = 9 / 16.0` hardcoded.
  2. `bounce/tools/shot_check.py:16`: `ASPECT = 9 / 16.0` hardcoded.
  3. `bounce/tools/post.py:30-46`: Caption `cap` height and `stroke` scale proportionally to frame width `W` (`34.0 / 540 * W`), which makes captions ~3.55× oversized at `1920x1080` landscape unless scaled by `min(W, H)` or reference height!
- **Resumability / Caching**: `story_render.py` renders segment-by-segment (`--segs 0,3,5` and `--only-post` already supported!), making interrupted long-form renders resumable per segment.

---

## 5. Capability Classification

| Status | Components |
|---|---|
| **Verified Working** | `make_video.py` CLI (`new`, `voice`, `check`, `cast`), `edge-tts` narration, `pocketsphinx` forced alignment (`vo_prep.py`), `plan_story.py` compiler, `anim.py` 480 Hz springs, `shot_check.py` + `picture_check.py`, `sets.py` / `setlib` extension loader, `audio_tools/mix.py` (-14 LUFS mastering + ducking), `post.py` captions + `ffmpeg` encoding, Blender 5.3 Cycles CPU rendering |
| **Available but Untested** | `kokoro-onnx` offline TTS (`make_voice.py --provider kokoro`), `dub` workflow (`dub.py`), `thumb_blender.py`, `BLENDER_EEVEE` on host interactive desktop (`WinSta0\Default` — blocked inside `exebox` agent sandbox) |
| **Requires Modification (Phase 0.5–4)** | Host desktop EEVEE workflow + `AgX` cinematic lighting/material defaults; commercially cleared Style 02 Roblox-like character importer (`stylized_import.py` / modular clothing & hair); landscape `16:9` aspect ratio in `shots.py`, `shot_check.py`, and `post.py` caption scaling; optional `--engine CYCLES` fallback flag in `blender_render.py` for headless diagnostics |
| **Missing** | Commercially cleared Style 02 (Roblox-like) production character pack (Phase 0.5/1); upgraded lived-in modern classroom & residential sets (Phase 0.5/2); multi-character dialogue TTS speaker switching; Style 05 (Voxel) & Style 06 (Faceless) packs (later phases) |
| **Unnecessary for Launch** | Web UI, Electron app, cloud DB, microservices, `mcp-for-blender` |
