# Renderer compatibility matrix

Blender and Three.js are independent renderer choices (R9). This table says what each can draw today. It never authorises a
silent downgrade: a video needing a feature its renderer lacks is reported (R6) and the user decides. Update a row only with evidence.

Statuses: **Full** = fully supported, **Partial** = partially supported, **None** = not implemented, **Unverified** = data or code exists
but nobody has looked at rendered frames. Updated 2026-12-20 (Phase 1B, no renders were run).

| feature | Blender | Three.js | notes |
|---|---|---|---|
| Bake v1 input | Full | None | what every existing clip uses |
| Bake v2 input | Full (data), Unverified (pixels) | None | Blender reads v2 through `bake_v2.load` -> identical v1 data (tested); no Blender frame drawn from v2 yet |
| Actor position, yaw, body scale | Full | None | in Bake v2; three.js conversion tested numerically |
| R6-6joint rigs (Style 02 Kai, Nora; 23 records) | Full | None | six joints in v2; GLB node spec in `docs/BAKE_V2.md` section 5 |
| jointed-10 rigs (elbows, knees, foot lift; 12 records) | Full | None | the elbow/knee/foot solve lives in `blender/jointed_rig.py`; not in v2 yet |
| Legacy Roblox-origin avatars | Partial (diagnostic only) | None | blocked commercially (R7); not planned for Three.js |
| Style 02 face pictures, blink, gaze, mouth, accent | Full | None | v2 texture table with structured state; three.js swaps the `face` material texture |
| Camera position, aim, roll, vertical fov | Full | None | v2 + `camera_quat`, tested numerically |
| Lens shift (framing offset) | Full | None, Unverified mapping | `setViewOffset` mapping written, not checked in pixels |
| Depth of field (auto f-stop table) | Full | None | Blender-only computation from the look's `dof` table |
| Motion blur | Full | None | |
| Sets (classroom and setlib/procedural sets) | Full | None | classroom GLB export is the next phase's first step |
| Per-shot wall cutaways and extras hiding | Full | None | `render/sets.py` decides per shot; GLB needs `cutaway_<wall>` nodes |
| Lighting presets (12, plus 3 aliases) | Full | None | v2 carries the preset id; three.js needs its own light rig per preset |
| Look grade (bloom, saturation, contrast, lift) | Full | None | Blender compositor |
| Props: library (`lib`), frame, bus, model | Full | None | v2 validates lib ids against `propinfo` |
| Props: signs, chalk writing on the board | Full | None | animated chalk text is Blender-built |
| Held items (hand props) | Full | None | |
| Belly (girth), cooties (bug), floor holes | Full | None | v2 carries the values; geometry is Blender-built |
| Visual effects: dust, sparkle, impact + 12 `fx.KINDS` | Full | None | v2 validates kinds; unknown kinds are refused |
| Captions, sound effects, music, grade pass | Full | Full (renderer-independent) | drawn and mixed after rendering (post, FFmpeg) |
| Commercial gate on assets and faces | Full | None | a Three.js render must reuse `provenance.py` before any final |
| Frame cache and resume | Full | None | segment cache keys hash v1 bytes |

The benchmark scene (`blackboard_1b` segment 0) needs: two R6-6joint Style 02 characters, faces, camera with 6 shots, the
classroom with cutaways, `bright_everyday` lighting, a chalk sign and a frame, a pizza box moving on a path, chalk held by Kai,
and the effects `glyph_burst`, `light_pulse`, `shockwave` (plus five sound effects, which are renderer-independent).
