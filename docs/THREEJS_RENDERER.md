# Three.js renderer (Phase 2)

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
world colour as ambient `pi * strength`, and the exposure as `2^exposure`. Blender 3.6 has no AgX, so the curve is linear.
Cache: `renderers/threejs/assets/cache/<id>-<key>.glb` + `.asset.json`. The key hashes the sources, parameters, exporter and
Blender version. Legacy Roblox-origin assets are never exportable.

**Which export is drawn** (`bounce/core/glb_select.py`, Phase 2 closeout; never the newest file): the one whose sidecar is for
this asset id and kind, made by the current exporter version from today's source files (its key recomputes to its own name),
with this bake's parameters: a set must have been exported for the bake's lighting preset (aliases resolved), and its
recorded lights must belong to that preset. A bake with no lighting preset is refused. Two current exports that differ only by
Blender version are refused as ambiguous until `ODDTOWN_GLB_BLENDER` names one. Every rejected export is named with its reason.
Stale-export report (reads only, deletes nothing): `python bounce/core/glb_select.py`. Each lighting preset needs its own set
export: `blender -b --factory-startup --python tools/export_glb.py -- --assets set:classroom --lighting <preset>`.

## Setup (isolated, nothing global)
`npm ci` in `renderers/threejs` (pinned `three` 0.187.0, `playwright-core` 1.66.1; lockfile committed). Browser: an installed
Edge or Chrome (`--browser msedge|chrome`), or Playwright's headless shell downloaded into `renderers/threejs/.browsers`
(`--browser bundled`). `ODDTOWN_NODE` may point at a portable `node.exe`.

## Use
- Project: `"renderer": "threejs"` in project.json -> `python make_video.py preview <name> [--allow-missing]`.
- One bake: `python bounce/tools/threejs_render.py <bake.json> <frames dir> --res 540x960 [--frames 1-3] [--allow-missing]`.
- Finals: blocked (`renderer_choice.backend`). A Blender reference preview needs `--blender-reference`, on the user's ask only.

## Limits (read before promising anything)
Drawn effects: `light_pulse` (a point light whose power per frame is fx.py's curve) and the floor `shockwave` ring (scale and
glow per frame); the values are computed in `threejs_scene.effect_tracks`. Missing: the other fx kinds (`glyph_burst` ...),
camera-facing rings, held items, depth of field, motion blur, the look grade/bloom/haze, floating signs, `girth`/`bug`, and
props other than the pizza box (library props without an export, `bus`, `model`, `turkey`): all listed missing, drawn only with
`--allow-missing`. Refused outright: jointed-10 rigs, non-Style-02 characters and sets without an export. `frame` props are
invisible framing boxes for the camera planner; neither renderer draws them. Brightness: `renderers/threejs/calibration/<preset>.json` holds an exposure scale measured against
Blender's frames by `tools/phase2_benchmark.py calibrate`, which leaves out frames with an effect on screen.
Chalk writing uses Montserrat 800 on a canvas, where Blender uses a 3D text object. Material bump/noise detail is flattened.

## Adopted from open-3d-skills (MIT, commit abb53d2)
Exact frames without a clock or loop, fatal page/console/network errors with their addresses, the blank-frame check, the
GPU-versus-software check, draw-call and triangle counts, shader pre-compilation and two quality levels. Notice:
`renderers/threejs/THIRD_PARTY_NOTICES.md`. No upstream skill file is loaded by OddTown.
