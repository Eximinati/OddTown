---
name: oddtown-scene-builder
description: >-
  Build reusable procedural or CC0-cleared Blender environments in bounce/render/setlib/
  with cutaway walls, occluder props, and Oddtown lighting presets. Use when a story
  needs a new location or environment update.
---

# Oddtown Scene Builder

## Steps
1. **Commercial Provenance First**: Verify every character mesh, curved hair, outfit texture, poster, and prop in `assets/manifest.json` (`cleared-*`). Keep Style 01 (Blocky) and Style 02 (Roblox-like) strictly separate: Style 02 uses continuous `p=3.0` superellipsoid R6 heads (`H1`/`H2` seated at `min_world_z=3.9`), tapered curved hair ribbons, crisp minimalist graphic faces (`F1` close-set pill eyes & deep arc mouths, zero realistic irises/lips), and hybrid textured outfits (`blender/style02_import.py`).
2. **Functional Room Layout**: Design a top-down floor plan first (`setlib/<name>.json` with `lanes: []` for indoor sets and explicit `spots` for doors, desks, windows, standing zones). Size rooms to character scale with clear walking aisles and no empty voids.
3. **Environmental Storytelling & Materials**: Pair clean architectural trim (wainscoting, baseboards, bay windows with sills/blinds + exterior depth) with coherent lived-in furniture and props. Use matte calibrated roughness (`0.55–0.90`), no shiny plastic surfaces.
4. **Motivated Lighting & Cutaways**: Register all 4 walls, ceiling, and wall-mounted boards with `sets.cutaway(...)`, and desks/props with `sets.occluder(...)`. Drive lighting via `lighting_presets.py` (motivated sun/window portals + readable mystery board glow — never pitch black).
4. Test with `python make_video.py check <clip>` and inspect keyframe renders from multiple camera azimuths (`az: 0, +-25, +-45`).
