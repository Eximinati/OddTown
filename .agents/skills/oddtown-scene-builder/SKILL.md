---
name: oddtown-scene-builder
description: >-
  Build reusable procedural or CC0-cleared Blender environments in bounce/render/setlib/
  with cutaway walls, occluder props, and Oddtown lighting presets. Use when a story
  needs a new location or environment update.
---

# Oddtown Scene Builder

## Steps
1. Verify all external models/textures in `assets/manifest.json` are CC0 or studio-owned (`commercial_usage_status: cleared-*`).
2. Create `bounce/render/setlib/<name>.json` declaring `use`, `look`, `surface`, `stage`, `lanes` (`[]` for indoor sets), and `spots`.
3. Create `bounce/render/setlib/<name>.py` implementing `build(rng, lk, variant=...)`:
   - Register all 4 walls and ceiling with `sets.cutaway(objs, point, inward_normal)`.
   - Keep the central `+y` camera corridor clear of tall furniture, and register foreground desks/props with `sets.occluder(objs)`.
   - Call `lighting_presets.add_classroom_lights(...)` or `lighting_presets.apply_color_management(...)` (`AgX`, controlled area/sun lights, never blown-out `Standard` ceiling lights).
   - Use `sets.Batch` merged geometry and matte roughness (`0.55–0.90`) per `docs/ART_DIRECTION.md`.
4. Test with `python make_video.py check <clip>` and inspect keyframe renders from multiple camera azimuths (`az: 0, +-25, +-45`).
