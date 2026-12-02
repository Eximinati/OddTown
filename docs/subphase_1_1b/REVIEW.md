# Subphase 1.1B · Review package

Start with [Foundation](FOUNDATION.md) and the [pending approval registry](APPROVALS.md). The source checkpoint is `282a776` and the delivery branch is `subphase-1.1b-art-direction`. The phase is ready for user review.

## Evidence

| File | What to review | Evidence type |
|---|---|---|
| [Studio principles](../../renders/phase_1_1b/00_studio.png) | Story emphasis, world organization and silhouette | Existing Oddtown renders with notes and external reference study cues |
| [Six identities](../../renders/phase_1_1b/01_styles.png) | Distinction in outline and acting language | Original conceptual diagrams |
| [Style 02 art direction](../../renders/phase_1_1b/02_style_02.png) | C1 and C2 at the same style and wardrobe baseline | Existing Subphase 1.1 Blender renders, annotated |
| [Shape and proportions](../../renders/phase_1_1b/03_shape.png) | Landmarks, acceptable silhouette hierarchy and unacceptable equal-box assembly | Original conceptual diagrams with source measurements |
| [Palette comparison](../../renders/phase_1_1b/04_palettes.png) | Nine color families and 12 roles each under sRGB vs AgX | Token colors and Cycles CPU chips from [raw palette](../../renders/phase_1_1b/palette_render.png) |
| [Material response](../../renders/phase_1_1b/05_materials.png) | Ten test materials under neutral and warm/cool setups | Actual Blender 5.3 Cycles CPU from [neutral](../../renders/phase_1_1b/swatches_neutral.png) and [warm/cool](../../renders/phase_1_1b/swatches_window.png) |
| [Environment hierarchy](../../renders/phase_1_1b/06_environment.png) | Existing wide/desk crops and the proposed hero chalk tier | Existing Blender renders with original prop diagram |
| [Cinematography](../../renders/phase_1_1b/07_camera.png) | Space, insert and current reveal framing, 180° axis and safe areas | Existing render evidence and original conceptual diagrams |
| [Kai and classroom](SAMPLES.md) | Character record and scene design with a three-beat color script | Observed asset/plan fields and proposed values identified in context |
| [Research](RESEARCH.md) | Model sheet, turnaround, environment study, color script and production references | External credited artwork links and observations |

## Validation and limitations

- Ran `python make_video.py check blackboard_10s`. Seven beats covering 29.86 seconds checked, with `0 problem(s)`.
- Ran `python tools/validate_art_direction.py`. `0 problem(s)` for schema and tokens. Exercised inheritance and palette reset, then verified rejection of incompatible style capability, unknown style/palette/role/light, invalid hex, scene capability change and duplicate JSON key.
- Compiled the three Python scripts, regenerated all boards and inspected the resulting board set and raw stills. Blender 5.3.0, Cycles CPU with CPU compositor, 20 samples and denoising, sRGB display with AgX/None, exposure 0 and gamma 1. Render size is 960×500 for both swatch passes and 960×720 for the palette. The swatch passes change light hue and fill energy only. Palette chips use neutral studio lighting.
- Rendered color shifts, especially reduced saturation in the school accent and shadow contrast under AgX, need a shot-specific check with skin and context. Strong softbox shapes distinguish glass and metal. Spheres give broad response evidence. Hair curvature, directional grain and fabric weave, tangent alignment and glass window thickness need asset-level tests. Unrendered recipes are proposals.
- The guide is documentation plus review tooling. Engine behavior remains on the current assets and plans. For release, verify asset-specific manifest evidence and exact font distribution notices. Current benchmarks produced no EEVEE frames. GPU timing, integrated performance, audiovisual playtest, and user art approval remain open.

Regenerate the evidence from the repository root with Blender 5.3 and the project’s Pillow environment.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' -b --python-exit-code 1 --python tools/render_art_direction.py
python tools/build_art_direction_boards.py
```

## Decisions for user review

1. Confirm the studio direction and the separation of studio, style and series identities. Flag the style or visual qualities you want revised.
2. Choose whether the 1.2 proof should lead with C1, lead with C2 or carry both at equal priority. The proposed comparison includes restrained emotion, intensity and mobile readability before any expansion.
3. Review softer matte highlights with localized hardware sheen, the school-to-mystery value shift and the proposed priority of construction, materials and staging in the classroom.
4. Confirm or adjust the visual review gate before [Subphase 1.2](FACE_1_2.md).

## Repository changes

- `docs/subphase_1_1b/` contains the foundation, Style 02, look/set, shot/sound, research, approvals, samples, 1.2 handoff, review index and JSON tokens.
- `docs/ROADMAP.md` adds the 1.1B review gate and independent R1.
- `.agents/skills/` adds oddtown-art-direction and updates scene-builder and visual QA to use the system.
- `tools/` adds token validation, Cycles still rendering and reference-board generation.
- `renders/phase_1_1b/` contains the eight boards and three raw Blender stills. Existing art and animation source assets remain preserved.
