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

### First quality fixes (proposed, not pushed)
1. Black rectangle (likely metallic materials lit without an environment map): light with a uniform world environment instead of an ambient light.
2. Jagged floor shadows (one 2048 map over a fixed 36x36-stud box): fit the shadow box per frame to the view, snapped to texels, with softer filtering.
