# Blender 3.6 on the Intel HD 4600 (Phase 1B)

Date: 2026-12-04. Facts measured on this computer, not assumptions.

## Why
The dedicated AMD RX 590 stopped working (Display 4101 driver resets on 2026-12-03, then the card no longer appears in
Windows). The only graphics chip left is the Intel HD Graphics 4600 (driver 20.19.15.5171, 1 GB shared).

## What was tried
| Blender | Result on the HD 4600 |
|---|---|
| 5.3 (EEVEE) | crash at start: OpenGL lacks `ARB_shader_draw_parameters` / `ARB_get_texture_sub_image`; shader compile errors, access violation (`renders/phase_1b/logs/igpu_test.log`) |
| 5.3 (Cycles CPU, `--engine cpu`) | works, about 28 s per 540x960 frame, 8 threads |
| 3.6 LTS (legacy EEVEE) | works; about 3 s per 540x960 frame after a ~19 s first-frame shader compile; no driver resets seen |

Blender's own requirements list Intel Broadwell or newer for current releases, so a newer Blender is not expected to
help. 3.6 was already installed.

## Code changes (all no-ops on Blender 4.0 and newer)
- `bounce/render/blender_render.py`: `BC_IN()` (builtin) maps Principled BSDF socket names for Blender < 4.0
  (Emission Color -> Emission, Specular IOR Level -> Specular, Subsurface Weight -> Subsurface);
  `build_compositor_legacy()` = built-in EEVEE bloom + HueSat + BrightContrast + lift, used only on < 4.0.
- `bounce/render/sets.py`, `sets_school.py`, `blender/props.py`, `blender/style02_import.py`,
  `blender/style02_materials.py`: socket names go through `BC_IN()`.
- `bounce/render/lighting_presets.py`: AgX falls back to Standard when the view transform does not exist.
- `settings.json`: `blender` = the 3.6 exe, `gentle_gpu` = false (a copy of the old file:
  `renders/phase_1b/settings.before_igpu.json`).
- `tools/try_b36.sh`: one-frame probe.

## Known differences from the Blender 5.3 look
- Legacy EEVEE has no ray-traced GI / shadow-ray quality settings; bloom is the built-in one; colour grading is applied
  in linear instead of sRGB display space; depth-of-field/bokeh settings may not match. Side-by-side of one frame:
  `renders/phase_1b/igpu_test36/compare_36_vs_53cpu.jpg` (left 3.6, right 5.3 CPU): close, 3.6 a little brighter.
- Segments rendered with 5.3 are NOT mixed with 3.6 ones: changing the renderer sources changed every cache key, so
  the whole clip is drawn by one Blender version.
- Phase 1B frames in this repo before 2026-12-04 afternoon (Gentle-mode RX 590 renders) are Blender 5.3 images.
- The Phase 1B "EEVEE-Next" quality claims in earlier notes apply to 5.3 only.

## Not verified
- Long-run stability of the HD 4600 under continuous load (it also drives the display).
- Whether every effect (fx.py glow/shockwave/light_pulse) looks the same on 3.6: judged only from frames viewed.
