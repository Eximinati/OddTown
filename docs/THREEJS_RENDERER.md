# Three.js renderer (Phase 2, Phase 3A)

On-demand manual. Status of each feature: `docs/RENDERER_MATRIX.md`. The owner's measured run: `docs/PHASE2_PC_RUN.md`.

## How a frame is made
1. **Bake** (unchanged engine) -> Bake v2 (`bounce/core/bake_v2.py`).
2. **Scene data** (`bounce/core/threejs_scene.py`, Python): per frame, the Y-up node quaternions and positions, visibility, face
   picture index, camera quaternion (`C q`), vertical fov, lens shift as `setViewOffset` pixels, hidden wall/occluder groups
   (the `render/sets.py` rules), the pizza-box path and the chalk letter count. Missing features are listed; drawing anyway
   needs `--allow-missing`. Unsupported rigs and sets are refused. Per-frame actor features (`girth`, `bug`) are checked on
   every frame, not only the first.
3. **Player** (`renderers/threejs/player.html`, `player.js`): loads the GLBs and face pictures once, then only *applies* frame N
   on `renderFrame(N)`. No animation loop, no clock, no randomness, so the same input gives the same frames.
4. **Capture** (`renderers/threejs/capture.mjs`, Playwright): serves the repository on 127.0.0.1, drives the page in a headless
   browser, writes `NNNN.png` exactly like Blender. Any page error, console error, failed request, lost WebGL context or blank
   frame stops the render. Also stops past `--max-minutes` or below `--min-free-gb`. Writes a report (GPU string, software
   fallback flag, time to first frame, per-frame times, draw calls, triangles, memory).
5. **Pipeline**: `bounce/run.py` routes a Three.js segment to `bounce/tools/threejs_render.py`. Cache, captions, contact sheet
   and FFmpeg are the existing ones. Three.js segments have their own cache keys, and Blender keys are unchanged. The key's
   `threejs_build` covers the renderer code, the calibrations, the quality level and browser choice, the scene format and, for
   that bake, each chosen export's whole sidecar (lights, world, cutaways, parameters) plus its GLB hash. The draw step
   recomputes it and stops if anything changed after the key was made.
6. **`--only-post`** reuses a segment's frames only when they were drawn by this video's renderer, in the same mode, over the
   same frames, and, for Three.js, without a diagnostic `--allow-missing` acceptance that this run does not give.

## Assets
`tools/export_glb.py` runs inside Blender once and exports Kai, Nora, the classroom (for one lighting preset) and the pizza box with
the existing builders. Node names follow `docs/BAKE_V2.md` section 5. The face picture is not embedded: material `face` + skin
colour, and the player mixes the per-frame face picture over the skin by its alpha, like Blender's node setup. Procedural material
inputs are flattened to one representative value each and listed per material in the sidecar (`flattened`). Lights are written
to the set sidecar and rebuilt by the player: sun strength as directional irradiance, area power as `P / (pi * area)` radiance,
the set look's flat ambient as the environment (Blender's world has two backgrounds: the preset recolours only the one the
camera sees, which three.js uses as the backdrop), and the look's exposure over the preset's, as Blender 3.6's compositor
does (`blender_look.world_light`). The brightness calibration scales the lights and ambient only; emission keeps Blender's
units (lighting model 3). Blender 3.6 has no AgX, so the curve is linear.
Cache: `renderers/threejs/assets/cache/<id>-<key>.glb` + `.asset.json`. The key hashes the sources, parameters, exporter and
Blender version. Legacy Roblox-origin assets are never exportable.

**Which export is drawn** (`bounce/core/glb_select.py`, Phase 2 closeout; never the newest file): the one whose sidecar is for
this asset id and kind, made by the current exporter version from today's source files (its key recomputes to its own name),
with this bake's parameters: a set must have been exported for the bake's lighting preset (aliases resolved), and its
recorded lights must belong to that preset. A bake with no lighting preset is refused. Two current exports that differ only by
Blender version are refused as ambiguous until `ODDTOWN_GLB_BLENDER` names one. Every rejected export is named with its reason.
Stale-export report (reads only, deletes nothing): `python bounce/core/glb_select.py`. Each lighting preset needs its own set
export: `blender -b --factory-startup --python tools/export_glb.py -- --assets set:classroom --lighting <preset>`.

## Profiles and look (Phase 3A)
`bounce/core/threejs_profiles.py`, chosen with `--threejs-quality` and decided once per render (written into the scene file,
part of the cache key; the player never changes quality while recording):

| profile | antialiasing | shadow map | bloom | grade | depth of field | use |
|---|---|---|---|---|---|---|
| `preview` | yes | 2048 | no | no | no | Phase 2's drawing path, the regression baseline (now with glow/motes/glyph burst) |
| `fast` | no | 1024 | no | yes | no | drafts, timing checks |
| `balanced` | 4x MSAA | 2048 | yes | yes | no | default preview |
| `high` | 4x MSAA | 4096 | yes | yes | yes (48 taps) | finals |

`--threejs-effects bloom=off,grade=off,dof=on` switches one effect for one render, so each cost can be measured alone. A
switched-off effect that the look asks for is listed as missing (never dropped silently).

**The look** (`bounce/core/blender_look.py`) is read from `bounce/render/sets.py` (LOOKS, SET_LOOK) and
`bounce/render/lighting_presets.py` (look_mix) without Blender, with Blender's merge rules. The post chain follows Blender
3.6 (the owner's PC): scene-linear render -> depth of field -> bloom -> saturation (HSV), contrast (Bright/Contrast node
formula), lift x 0.5 in linear light -> exposure, clip, sRGB. The bloom is EEVEE 3.6's own algorithm (effect_bloom_frag):
on Blender-equivalent light (the calibration scales the lights), a soft-knee bright pass that keeps only the light above
the threshold (knee 0.5), a half-resolution first level, `(radius - 8) + log2(smaller side)` box downsamples, tent upsamples that add
each level (the leftover fraction widens the tent), added to the image x intensity (`min(1, 0.6 bloom)`, radius `6.5 size`).
Phase 3A's first try used UnrealBloomPass, which keeps the whole colour of anything above the threshold, on uncalibrated
light: the whole whiteboard wall bloomed on the PC. A browser test now fails if bloom raises a frame's mean brightness or
clipped highlights beyond a small margin on a scene whose only light above the threshold is a small emissive patch. Depth of field uses Blender's automatic f-stop (`blender_render.auto_fstop`) per frame as a thin-lens
circle of confusion, `coc = scale x |1 - focus / depth|`, gathered on a golden-angle disc.

**Romantic lighting** uses the existing Blender presets, so both renderers keep one look: warm romantic =
`emotional_closeup`, golden hour = `warm_afternoon`, soft moonlight = `night_interior`. Each needs its own set export
(`--lighting <preset>`) and, for finals, a brightness calibration measured on the same picture path (`by_pipeline` in
`renderers/threejs/calibration/<preset>.json`). Area lights do not cast shadows in three.js (the sun does).

**Magic effects** (`bounce/core/threejs_fx.py`): `glow` (a soft camera-facing disc), `motes` (four-point stars rising,
bursting or gathering, with Blender's random sequence) and `glyph_burst` (the board glow lying flat, four frame bars and a
mote burst), evaluated per frame with fx.py's timing, curves and emission strengths and spread by bloom. The floor
`shockwave` ring and `light_pulse` are unchanged; with bloom they read wider and brighter, as in Blender.

## Assets registry (Phase 3A)
`renderers/threejs/assets/registry.json`: every original Style 02 record with an R6 rig is exportable (sources: the
registry's `character_sources` plus its record); sets and props are listed with the files their builder reads. Adding one
needs no code change and leaves every other export's key unchanged. Exporting is not approving. Phase 3A changed
`glb_assets.py`, so every Phase 2 export is stale once: `tools/phase3a_benchmark.py export` makes them again (no frames).
`tools/export_glb.py --for-bake <bake.json>` exports exactly what one bake draws.

## Commercial finals (Phase 3A)
`bounce/core/threejs_final.py`, wired into `renderer_choice.backend` (plan-level checks) and `story_render.py` (per bake
before drawing, per frame after drawing, the encoded file after post). All must pass: owner-approved original characters
(status `production-approved`, written only on the owner's words) cleared by `provenance.check_actor`; each export's
provenance ids and the files Blender loaded while exporting cleared in `assets/manifest.json`; exports current
(`glb_select`); a final profile; an empty missing list without `--allow-missing`; a calibration measured on the same picture
path; face pictures and the chalk font cleared; every frame present, complete and equal to the sha256 the capture wrote on a
real GPU in commercial mode (`render_record.json`); `ffprobe` finds H.264 at the right size, frame rate and length, one audio
stream and the caption step. The existing final path still adds the owner's look/audio/final approvals, voice and music
clearance, 1080p authorisation and the story bible gate. A diagnostic render is never certified; without
`out.threejs_certificate.json` matching `out.mp4`, `out.provenance.json` says not publishable.

## Setup (isolated, nothing global)
`npm ci` in `renderers/threejs` (pinned `three` 0.187.0, `playwright-core` 1.66.1; lockfile committed). Browser: an installed
Edge or Chrome (`--browser msedge|chrome`), or Playwright's headless shell downloaded into `renderers/threejs/.browsers`
(`--browser bundled`). `ODDTOWN_NODE` may point at a portable `node.exe`.

## Use
- Project: `"renderer": "threejs"` in project.json -> `python make_video.py preview <name> [--allow-missing]`.
- One bake: `python bounce/tools/threejs_render.py <bake.json> <frames dir> --res 540x960 [--frames 1-3] [--allow-missing]`.
- Finals: blocked (`renderer_choice.backend`). A Blender reference preview needs `--blender-reference`, on the user's ask only.

## Limits (read before promising anything)
Drawn effects: `light_pulse`, the floor `shockwave` ring, `glow`, `motes` and `glyph_burst`. Missing: the other fx kinds
(`vanish_burst`, `appear_burst`, `clock`, `time_reset`, the cube effects), camera-facing rings, held items, motion blur (only
when asked for), haze, depth of field and bloom/grade where the profile leaves them out, floating signs, `girth`/`bug`, and
props other than the pizza box (library props without an export, `bus`, `model`, `turkey`): all listed missing, drawn only with
`--allow-missing`. Refused outright: jointed-10 rigs, non-Style-02 characters and sets without an export. `frame` props are
invisible framing boxes for the camera planner; neither renderer draws them. Brightness: `renderers/threejs/calibration/<preset>.json` holds an exposure scale measured against
Blender's frames by `tools/phase2_benchmark.py calibrate`, which leaves out frames with an effect on screen.
Chalk writing uses Montserrat 800 on a canvas, where Blender uses a 3D text object. Material bump/noise detail is flattened.

## Adopted from open-3d-skills (MIT, commit abb53d2)
Exact frames without a clock or loop, fatal page/console/network errors with their addresses, the blank-frame check, the
GPU-versus-software check, draw-call and triangle counts, shader pre-compilation and two quality levels. Notice:
`renderers/threejs/THIRD_PARTY_NOTICES.md`. No upstream skill file is loaded by OddTown.
