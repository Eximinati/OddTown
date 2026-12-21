# Renderer compatibility matrix

Blender and Three.js are independent renderer choices (R9). This table says what each can draw today. It never authorises a
silent downgrade: a video needing a feature its renderer lacks is reported (R6) and the user decides. Update a row only with evidence.

Statuses: **Full** = fully supported, **Partial** = partially supported, **None** = not implemented, **Unverified** = data or code exists
but nobody has looked at rendered frames. Phase 2 rows updated 2026-12-20 after the owner's PC run (Intel HD 4600; frames 1-3, 40,
80, 114 inspected by the PC session, `docs/PHASE2_BENCHMARK_RESULTS.md`). "Seen" = matched Blender in those frames. Phase 3A
rows (2026-12-20) are code and tests only until the PC run in `docs/PHASE3A_PC_RUN.md`.

| feature | Blender | Three.js | notes |
|---|---|---|---|
| Bake v1 input | Full | Unverified | what every existing clip uses |
| Bake v2 input | Full (data), Unverified (pixels) | Unverified | Blender reads v2 through `bake_v2.load` -> identical v1 data (tested); no Blender frame drawn from v2 yet |
| Actor position, yaw, body scale | Full | Seen | `threejs_frame` values applied to the GLB `root` node |
| R6-6joint rigs (Style 02 Kai, Nora; 23 records) | Full | Seen (Kai, Nora exported); the other Style 02 R6 records Unverified | Phase 3A: every Style 02 R6 record is in the registry automatically; each needs its own export (`--assets` or `--for-bake`) |
| R6-10joint rigs (Phase 3B leads Elio, Iris: elbows and knees baked by the engine, one GLB per outfit variant) | Full | Partial (GLBs exported and checked with `joint_*_Elbow/Knee` nodes; frames drawn Unverified until the Colab or PC parity run) | bends are resolved in Python and baked, so both renderers apply the same quaternions; `character:s02:<id>@<variant>` |
| Phase 3B sets (rowan_lane, rowan_home, petal_square, lanternfall) | Full | Unverified (registered, petal_square exported and checked) | each look needs its own set export, like the classroom |
| jointed-10 rigs (elbows, knees, foot lift; 12 records) | Full | None (refused) | the elbow/knee/foot solve lives in `blender/jointed_rig.py`; not in v2 yet |
| Legacy Roblox-origin avatars | Partial (diagnostic only) | None | blocked commercially (R7); not planned for Three.js |
| Style 02 face pictures, blink, gaze, mouth, accent | Full | Unverified | v2 texture table with structured state; three.js swaps the `face` material texture |
| Camera position, aim, roll, vertical fov | Full | Seen | camera quaternion `C q` (Phase 1B fix), tested on all 114 frames |
| Lens shift (framing offset) | Full | Seen | `threejs_view_offset`, equal to Blender's view window in a test |
| Depth of field (auto f-stop table) | Full | Partial, Unverified (`high` profile) | Blender's per-frame automatic f-stop as a thin-lens blur on a depth buffer; other profiles list it missing |
| Motion blur | Full | None (listed missing when asked for) | Blender previews and finals use blur 0 by default |
| Sets (classroom and setlib/procedural sets) | Full | Partial (classroom: geometry matches; walls flatter and slightly cooler; metal fixed in fix1) | procedural materials flattened to one colour each in the GLB |
| Per-shot wall cutaways and extras hiding | Full | Unverified | same rules in Python (`threejs_scene`, compared with `sets.py` in tests) |
| Lighting presets (12, plus 3 aliases) | Full | Partial (`bright_everyday` seen, brightness matched within 0.2% median without effects; post path (`balanced`) calibrated 0.7062 on the PC, not yet redrawn with it; `emotional_closeup`, `warm_afternoon`, `night_interior` Unverified: need their export and calibration) | each preset needs its own set export; a bake is drawn only with the export made for its own preset (`glb_select`), and a bake with no preset is refused; calibration is per picture path (`plain`, `post`) |
| Look grade (bloom, saturation, contrast, lift) | Full | Partial, Unverified (`fast`: grade; `balanced`/`high`: grade + bloom) | read from sets.py and lighting_presets.py without Blender; Blender 3.6 order and formulas; bloom filter differs (UnrealBloomPass) |
| Render profiles (fast, balanced, high; preview = Phase 2) | n/a | Unverified | fixed per render, part of the cache key; each costly effect can be switched off |
| Props: library (`lib`) | Full | Seen (pizza box only; other library props listed missing until exported) | v2 validates lib ids against `propinfo` |
| Props: `bus`, `model`, `turkey` | Full | None (listed missing) | |
| Framing boxes (`frame` props) | not drawn (invisible) | not drawn (invisible) | aim targets for the camera planner only |
| Props: signs, chalk writing on the board | Full | Partial, Unverified (chalk writing; floating signs listed missing) | animated chalk text is Blender-built |
| Held items (hand props) | Full | None (listed missing) | |
| Belly (girth), cooties (bug) | Full | None (listed missing; checked on every frame) | v2 carries the values; geometry is Blender-built |
| Visual effects: dust, sparkle, impact + 12 `fx.KINDS` | Full | Partial (`light_pulse` seen; floor `shockwave` drawn, wider with bloom (Unverified); `glow`, `motes`, `glyph_burst` drawn, Unverified; the rest listed missing) | v2 validates kinds; unknown kinds are refused |
| Captions, sound effects, music, grade pass | Full | Full (renderer-independent) | drawn and mixed after rendering (post, FFmpeg) |
| Commercial gate on assets and faces | Full | Full in code (`threejs_final.py`), Unverified on a real final; blocked today (no owner-approved character, no `post` calibration) | characters, GLB provenance, current exports, profile, missing features, calibration, frame sha256, ffprobe output; diagnostic output never certified |
| Frame cache and resume | Full | Unverified | own cache keys (`renderer`, `threejs_build` over code, calibration, profile and effect switches, browser and each export's whole sidecar); Blender keys unchanged; `--only-post` never reuses the other renderer's frames |
| Frame integrity record | Full (`render_record.json`) | Unverified | `render_record.json` per segment: profile, exports, GPU, mode and every PNG's sha256 as captured |

The benchmark scene (`blackboard_1b` segment 0) needs: two R6-6joint Style 02 characters, faces, camera with 6 shots, the
classroom with cutaways, `bright_everyday` lighting, a chalk sign and an invisible framing box, a pizza box moving on a path, chalk held by Kai,
and the effects `glyph_burst`, `light_pulse`, `shockwave` (plus five sound effects, which are renderer-independent).

"Unverified" for Three.js means the code and tests exist and no rendered frame has been inspected. Three.js previews of a
bake with any "listed missing" feature need `--allow-missing` (the user's acceptance of a diagnostic preview), including props
without an export; jointed-10 rigs and sets without an export are refused outright. Details: `docs/THREEJS_RENDERER.md`.
