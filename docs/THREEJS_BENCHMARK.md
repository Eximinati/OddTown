# Three.js and Blender benchmark plan (prepared in Phase 0, not run)

Nothing here was run in Phase 0: the cloud container has no Blender, no GPU and no Node toolchain, and the owner's rules exclude expensive renders and unreviewed tools. Every number this plan produces must be recorded as **measured**, with machine, versions and date. Until then, all speed and memory statements about Three.js are unknown.

## 1. The benchmark scene (prepared)

| Item | Value |
|---|---|
| Clip | `bounce/clips/blackboard_1b`, segment 0 (Style 02, already passes `make_video.py check`) |
| Cast | `s02:kai`, `s02:nora` (both cleared and locked) |
| Set | `classroom` (cleared) |
| Length | 114 frames at 24 fps (4.75 s) |
| Lighting | `bright_everyday` |
| Prepared data | a bake file (137 KB, kept with the Phase 0 deliverables outside the repository; regenerate it with `run.bake_scene(..., read_only=True)`): the exact per-frame camera, joints, positions and face-picture names both renderers must reproduce. Generated deterministically with `run.bake_scene(..., read_only=True)`; repo paths made relative |
| Resolutions | 540x960 (preview) and 1080x1920 (final, only with the owner's bounded authorisation) |

Why this scene: two characters, a real cleared set, camera cuts and face changes, and it is short. It represents a dialogue Short without needing any romance verbs that are still broken.

## 2. Bounds (stop rules)

- One renderer job at a time on the owner's PC; nothing else heavy running.
- Each run has a wall-clock cap: preview 30 min, final segment 60 min. Stop and record "did not finish" if exceeded.
- Stop at once if free RAM drops below 1.5 GB, the GPU driver resets, or the display freezes.
- No full video, no publishing, no paid services.

## 3. Steps

### T0: Baseline Blender (no new tools)
```
python make_video.py check blackboard_1b
set SEG=0   (PowerShell: $env:SEG="0")    # segment 0 only
python bounce/run.py bounce/clips/blackboard_1b/story.py --res 540x960 --samples 8 --frames 1-114 --out <tmp>
```
Record: start-up seconds to first frame (from the log), seconds per frame for frames 2-114, peak RAM of the Blender process, GPU memory (Task Manager), total wall time. Repeat once to see shader-cache effect.

### T1: Export the assets to GLB (Blender, needs the owner's go-ahead for a new small script)
A Phase 1 script `tools/export_glb.py` run inside Blender 3.6: builds `s02:kai`, `s02:nora` and the `classroom` set exactly as the renderer does, then writes `kai.glb`, `nora.glb`, `classroom.glb` with the built-in glTF exporter (rigid part nodes named after `joint_order`; materials as base colour textures). Record: export time, file sizes, which materials or lights did not export (exporter warnings), triangle counts.

### T2: Minimal Three.js player (needs the owner's approval to install Node 22 LTS and three.js)
A single static page in `renderers/threejs/bench/` that loads the three GLBs and the bake, and for frame N: places actors (`loc`, `yaw`), rotates the six part nodes (`joints`), swaps each face texture (`face`), sets the camera (`cam`, converting Blender Z-up to Y-up), and renders one frame at the requested size. No story logic in JavaScript.

### T3: Frame capture (pick one after a 30-minute trial of each)
- (a) In-house: headless Chrome through a small Puppeteer script that calls `renderFrame(n)` and saves the canvas PNG.
- (b) HyperFrames (Apache-2.0) with its Three.js adapter, using its seek-per-frame renderer.
Record per option: setup time, whether WebGL ran on the GPU or fell back to software (check `chrome://gpu` equivalent in headless mode), seconds per frame, determinism (two runs byte-identical or not).

### T4: Compare
Run T2+T3 at 540x960 for the same 114 frames, then encode both frame sets with the existing FFmpeg step.

## 4. What to measure

| Metric | How | Blender | Three.js |
|---|---|---|---|
| Visual quality | side-by-side stills at frames 1, 40, 80, 114, owner scores 1-5 (faces, lighting, materials, edges) | | |
| Motion match | per-frame pixel difference of silhouettes (mask from alpha) and camera framing; target: same framing on every frame | | |
| Setup time | hours to first correct frame (one-time) | 0 (exists) | |
| Start-up | seconds to first frame | | |
| Render time | seconds per frame, frames 2-114, median and 90th percentile | | |
| Memory | peak process RAM; GPU memory | | |
| GPU use | Task Manager GPU % during frames | | |
| Consistency | two runs identical? (hash of frame PNGs) | | |
| Failure behaviour | what happens on a driver reset or out-of-memory | | |
| Maintenance cost | files and lines per look/effect that must exist twice | | |

## 5. What the benchmark decides (and what it does not)

Blender and Three.js are both approved, long-term renderer options (owner decision, 2026-12-20). The benchmark does **not** decide whether Three.js may be used. It decides:

1. **Correctness gaps to close first:** any frame where framing, pose, face or position differs from Blender is a compatibility bug to fix in the Three.js backend (or in bake v2), listed in the capability matrix until fixed.
2. **Suitable usage today, per machine:** for example "Three.js for fast previews on the RX 590 machine, Blender for finals on the HD 4600" if that is what the numbers show.
3. **Implementation priority:** if Three.js is slower on one machine, that is reported plainly with the numbers, and the next steps are optimisation (instancing, texture sizes, capture method) and compatibility work, done incrementally. It is not a reason to remove the option.

Report each result as measured on a named machine, with versions. Do not generalise one machine's result to another.

## 6. Blender-only benchmarks still owed from the audit

The audit's B1-B8 (resolution scaling, start-up per beat, parallel jobs versus RAM, final profile, RX 590 path, Cycles CPU fallback, final file properties, loudness) remain valid and are listed with exact commands in the audit test results (section 5), kept outside the repository. B2 (start-up per beat) should run first, because it decides whether a build-once set cache is worth more than a second renderer for speed.
