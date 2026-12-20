# Phase 2 benchmark results (owner's PC, PC-session reported)

**Source:** every number below was reported by the Claude Code session on the owner's PC, read from its `out\phase2\*.json`.
I haven't seen the raw files. They stay on the PC under `D:\3d_animation_videoo\oddtown-phase2\out\phase2\` and aren't committed.
Commits: export and Blender preview at `ead7158`; Three.js preview at `dbf1091` (capture fix only, same renderer code paths).

Machine: Windows 10, Intel Core i7-4790, Intel HD 4600 (integrated), 16 GB RAM. Blender 3.6.23, Node 24.21.0, Microsoft Edge
159 (reused, nothing downloaded). Scene: `blackboard_1b` segment 0, 114 frames, 540x960, 24 fps, 4.75 s.

| measure | Blender 3.6.23 (EEVEE, 8 samples) | Three.js 0.187.0 (Edge, WebGL 2) |
|---|---|---|
| GPU actually used | HD 4600 | HD 4600 through ANGLE/D3D11 (hardware, not software) |
| dependency install | already installed | `npm ci` 11.6 s (three 24 MB + playwright-core 14 MB; size measured in the cloud workspace) |
| benchmark bake check | 4.8 s, matches the golden Bake v2 on all 114 frames | same bake |
| asset export (one Blender session, 4 assets) | 22.1 s, peak RAM 371 MB | uses that export |
| asset cache | not applicable | classroom GLB 5.93 MB, 206,114 triangles (other assets not reported) |
| start to first frame | 23-26 s | 6.4-6.7 s (page ready, then first frame 4.2 s) |
| per frame, median | 5.0 s | 10 ms drawing; 93 ms including PNG saving |
| per frame, 90th percentile | not reported | 14.7 ms drawing; 113 ms with saving |
| total for 114 frames | 602 s (38 s for frames 1-3 + 563.5 s for 4-114) | about 25.6 s (7.8 s + 17.9 s) |
| peak memory | Blender 1,266 MB | Node 147 MB (browser processes not measured) |
| lowest free RAM | 9.27 GB | 10.24 GB |
| GPU memory | not measured | not measured |
| frames completed | 114 / 114, no stops | 114 / 114, no stops (after the capture fix) |
| errors | none | first attempt stopped before frame 1 on the browser's favicon request; fixed in `dbf1091` |

**On this PC, the Three.js preview took about 25.6 s and Blender about 602 s, roughly 23 times faster.** That is not a fair
quality-for-quality comparison:
- **Three.js skips several effects:** three visual effects (including the pizza-box light pulse and its bloom), the held chalk,
  depth of field, motion blur and the colour grade.
- **Lighting is simpler in Three.js:** one pass with antialiasing and one shadow-casting light, and no ambient occlusion or
  indirect light.
- **Blender does more per frame:** EEVEE takes 8 samples per frame with soft shadows and fast GI, and it may have been resting
  between frames under the machine's gentle-GPU setting (not reported).

Each renderer ran once, so repeatability is not claimed. Output file sizes for the PNG frames and MP4s are in the PC's
`results.json` and weren't reported back.

## Visual comparison

**Source:** observations and numbers reported by the Claude Code session on the owner's PC, which looked at the frames. I
haven't seen the images. The side-by-side images (`compare\frame_001.png`, `frame_040.png`, `frame_080.png`, `frame_114.png`)
and both MP4 previews are on the PC under `D:\3d_animation_videoo\oddtown-phase2\out\phase2\`.

This is a **diagnostic preview**, not visual parity and not production-ready.

### What matches
- **Frames 1-3:** the same pose and framing as Blender.
- **Frame 80:** geometry, camera and the oven label line up with Blender.
- The camera fix (`C q`), lens shift, rig joints, positions and cuts look right in the inspected frames. No missing or blank
  frames, and no stops during capture.

### What differs
- **Lighting:** brighter and flatter, softer shadows, slightly more saturated. Expected: the light units are converted by
  formula and untuned, and Three.js has no ambient occlusion or indirect light.
- **No depth of field.** Expected; listed as missing.
- **Frame 80, missing glow:** Blender shows a strong yellow glow and bloom from the pizza box's `light_pulse` effect, Three.js
  shows none. Expected; the effect is listed as missing.
- **Frame 80, jagged floor shadows** in Three.js. **Defect.**
- **Frame 80, a black rectangle at the left edge** in Three.js. **Defect.**
- Flatter wall surfaces. Expected: procedural wall detail is flattened to one colour per material.

### Pixel comparison (`results.json`)
| frame | mean absolute difference (0-255) | edge overlap (IoU) |
|---|---|---|
| 1 | 21.4 | 0.76 |
| 40 | 30.9 | 0.72 |
| 80 | 43.3 | 0.49 |
| 114 | 31.0 | 0.54 |

Frame 80 differs most, which fits the missing glow, the black rectangle and the jagged shadows. These numbers only flag large
differences; judging the frames stays with the owner.

### First quality fixes (done in fix1-fix3, below)
1. Black rectangle (likely metallic materials lit without an environment map): light with a uniform world environment instead of an ambient light.
2. Jagged floor shadows (one 2048 map over a fixed 36x36-stud box): fit the shadow box per frame to the view, snapped to texels, with softer filtering.

## Fixes after the first run (owner's PC, PC-session reported)

| run | commit | change |
|---|---|---|
| fix1 | 3bca88c | metal lit by a world environment (the black rectangle is gone) |
| fix2 | 98c85fe | shadow box covers the whole view, soft VSM shadows, brightness check and calibration |
| fix3 | e6d4017 | pizza-box light flash and floor ring drawn; calibration leaves out effect frames; shadow records kept |

Pixel comparison against Blender (mean absolute difference / edge IoU):

| frame | first run | fix1 | fix2 | fix3 |
|---|---|---|---|---|
| 1 | 21.4 / 0.76 | 26.5 / 0.78 | 14.5 / 0.79 | 13.1 / 0.80 |
| 40 | 30.9 / 0.72 | 36.0 / 0.73 | 13.9 / 0.82 | 13.1 / 0.82 |
| 80 | 43.3 / 0.49 | 37.4 / 0.49 | 61.2 / 0.61 | 17.3 / 0.71 |
| 114 | 31.0 / 0.54 | 36.3 / 0.56 | 11.9 / 0.66 | 11.5 / 0.66 |

Brightness, Blender/three.js mean linear luminance (1.0 = equal), fix3 at exposure scale 0.6838: all 114 frames median 1.033
(p10 0.991, p90 1.195); the 54 frames with no effect on screen 1.002 (0.975 / 1.036); the 60 effect frames 1.054 (0.997 /
1.200), with frames 74-90 at about 1.13-1.21.

fix3 timings: first frame 3.4-3.5 s, median draw 10.7-12.6 ms, p90 18.3 ms, 101-143 ms per frame with saving the PNG, wall
4.7 s (frames 1-3) + 15.8 s (frames 4-114), Node 149 MB, lowest free RAM 10.02 GB, no stops. Each frame's record holds its
shadow box (for example frame 80: half-size 9, blur radius 20.48).

What the PC saw in fix3: floor shadows smooth and reaching the foreground; the warm flash on the box lid and wall matches well.
Still different: Blender's warm floor wash in frames 78-84 is wider and brighter and the three.js ring is hard to see; the box
label is flatter and more orange-red; the cardboard grain and the dark smudge under the box are missing; wall and floor read
slightly cooler and flatter; the pizza slightly greener.

## Backlog for the next phase (priority order)
1. Floor wash and ring strength in effect frames (Blender's ring and light read wider and brighter in frames 78-84).
2. Bloom halo around bright pixels (Blender 3.6 EEVEE bloom, threshold 0.9).
3. Colour grade (the look's saturation, contrast and lift).
4. `glyph_burst` on the chalkboard.
5. Chalk held in Kai's hand.
6. Depth of field.
7. Motion blur.
8. Cardboard and other procedural texture detail (flattened to one colour per material in the GLB export).

Phase 2 stops here: the Three.js renderer works on the same Bake v2 and is efficient. These are look improvements, not
blockers for previews. Three.js finals stay blocked until the commercial safeguards are in place.
