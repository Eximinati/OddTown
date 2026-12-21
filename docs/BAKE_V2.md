# Bake v2: the shared per-frame contract (Blender and Three.js)

Code: `bounce/core/bake_v2.py` (pure Python). Tests: `tests/test_bake_v2.py`. Read one section at a time:
`python tools/oddtown.py docs docs/BAKE_V2.md --section "<heading words>"`. Never load a whole bake into a conversation: use the tools.

```
python bounce/core/bake_v2.py export <bake.json> <out.v2.json> [--clip NAME --segment N --first-frame F]
python bounce/core/bake_v2.py check <bake.json> [--files]      # v1 or v2; --files also needs every referenced file
```

## 1. How v1 and v2 relate

- **Bake v1** is what `Scene.bake()` + `face_state.apply` produce and `bounce/run.py` writes as `segs/<n>/bake.json`. It is unchanged:
  the segment cache hashes its bytes, so no existing clip re-renders because of Bake v2.
- **Bake v2** is exported from a v1 bake (`from_v1`) and converts back to the identical v1 dict (`to_v1`). Verified byte-identical
  (`json.dumps`) for all 258 segment bakes of the 23 clips in the repository on 2026-12-20.
- **Reader:** `bake_v2.load(bytes_or_dict)` returns a v1 bake untouched and converts a v2 bake to v1. `bounce/render/blender_render.py`
  reads every bake through it, so Blender accepts both. A v2 file of an unknown schema or version is refused with the reason.
- v2 never silently drops data: a v1 field it does not model, an unknown set, lighting preset, prop, effect kind, joint or rig is
  refused with a message naming the file or registry to update.

## 2. Top-level layout

| key | contents |
|---|---|
| `schema`, `version` | `"oddtown.bake"`, `2` |
| `source` | `bake_version` 1, segment `name`; optional `clip`, `segment` |
| `coords` | the coordinate system and units (section 3), declared in every file |
| `threejs` | the conversion rules of section 4, declared in every file |
| `timing` | `fps` (1-240), `frame_count`, `duration_s` = frame_count / fps, `first_frame` 1; optional `clip_first_frame`, `clip_start_s` |
| `scene` | `set` (a setinfo / setlib name), `look` (name or overrides dict, optional), `lighting` (a preset of `bounce/render/lighting_presets.py`, optional) |
| `joint_order` | Blender euler mode per joint (`Torso`/`Head` XYZ, limbs XZY) |
| `characters` | per actor: `asset` (`s02:kai` or a legacy avatar), `style`, `rig` (`R6-6joint`, `jointed-10`, `legacy-r6`), `record` (repo-relative identity record), `asset_ref` |
| `assets` | dependency table: `id`, `kind` (character, legacy_avatar, face_textures, set, lighting, prop), `ref` (repo-relative), `provenance` (manifest asset ids) |
| `textures` | one entry per distinct face picture and state: `character`, `kind` (`face` = composed Style 02 PNG, `legacy_face` = a name), `ref`, `state` {emotion, intensity, gaze, blink, mouth, accent}, `asset_ref` |
| `frames` | per frame: `t` (s), `cut` (shot number), `cam` {pos, target, roll, fov, sx, sy}, `actors` {name: {loc, yaw, joints, face (texture index or null), vis, optional scale, girth, bug}} |
| `props`, `effects`, `captions`, `events`, `held` | the v1 scene lists, kinds validated against the renderer registries |

Provenance: the bake carries only manifest **ids**, never a clearance status. The commercial gate (`provenance.py`, and the Blender
renderer's own checks on every face picture) still decides at render time, so a stale bake cannot carry an old clearance forward.

## 3. Coordinates and units (Blender, the source of truth)

- Right-handed, **+Z up**, 1 unit = 1 **stud**. Actor forward for yaw: `(-sin yaw, cos yaw, 0)`; yaw 0 faces +Y.
- Actor `loc` is the feet base; the renderer places the root at `(x, y, z * scale)` with uniform `scale` (Blender does exactly this).
- `yaw` and joint eulers are **radians**; each joint's euler uses its `joint_order` mode, local to the torso.
  Blender modes apply the axes in the order named: `XYZ` = Rz Ry Rx.
- Camera: `pos`, `target` in studs; `roll` and `fov` in **degrees**; `fov` is **vertical** (Blender `sensor_fit` VERTICAL);
  `sx`, `sy` are Blender lens shift. The camera looks along its local -Z with local +Y up, then rolls about the view axis.
- Frame `i` (0-based) is renderer frame `i + 1` and time `i / fps` (stored rounded to 5 places).
- File references are repo-relative POSIX paths (`assets/style02/face_cache/kai/...png`): no drive letters, backslashes, leading
  `/` or `..`. `portable_ref` converts Windows and Linux absolute paths inside the project; a path outside the project is refused.

## 4. Conversion to three.js (Y-up)

| quantity | rule |
|---|---|
| position | `(x, y, z)` -> `(x, z, -y)` |
| rotation | `C R C^-1`, C = -90 degrees about X (as quaternions) |
| euler order | Blender `XYZ` = three.js `ZYX`; Blender `XZY` = three.js `YZX` (full table in `bake_v2.THREEJS`) |
| camera | quaternion from `camera_quat(pos, target, roll)`, converted with `C R` (`to_threejs_camera_quat`), **not** `C R C^-1`: a three.js `PerspectiveCamera` has the same local axes as Blender's camera (looks along local -Z, local +Y is the picture's up), so only the world basis changes. `PerspectiveCamera.fov` = `fov` (both vertical) |
| frames | `threejs_frame(v2, i)` converts one frame: node positions, `[x, y, z, w]` quaternions keyed by GLB node name, camera, face index |

Checked numerically in the tests (euler orders, vector and rotation consistency, camera aiming; on all 114 benchmark frames the
converted camera's local -Z points at the converted target, local +Y and +X match Blender's picture up and right, and roll is kept).
GLB nodes (actors, joints) keep `C R C^-1` because the glTF exporter converts their local axes too. **Not visually verified**:
lens shift (`sx`, `sy`) -> three.js `setViewOffset`, and Blender's track-to fallback when a camera looks straight up or down
(the engine clamps elevation to +-85 degrees, so it does not occur today).

## 5. Reusable asset interchange (GLB / glTF 2.0): minimum requirements

Built once and cached, never per episode. Exporter: Blender's built-in glTF exporter, run by a small script in the next phase.

- **Cache:** `assets/interchange/<kind>/<id>/<key>.glb` plus `<key>.asset.json` (git-ignored, regenerated). The key is the sha256 of
  the builder source files, the identity or prop record, the exporter script and the Blender version. A changed input gives a new key.
- **Units and axes:** 1 glTF unit = 1 stud, exported **+Y up** (the glTF standard; same conversion as section 4).
- **Characters (Style 02, R6-6joint):** node tree `root` (feet base) -> `joint_Torso` (Blender (0, 0, 3)) -> `part_Torso`;
  `joint_Head` (0, 0, 1) under `part_Torso` -> `part_Head` (0, 0, 0.58); `joint_Left_Arm` / `joint_Right_Arm` (-+1, 0, 0.5) ->
  `part_*` (-+0.5, 0, -0.5); `joint_Left_Leg` / `joint_Right_Leg` (-+0.5, 0, -1) -> `part_*` (0, 0, -1). Joint nodes have identity
  rest rotation, so a frame's quaternion is set directly. Names use `_` because three.js's GLTFLoader rewrites spaces.
  `jointed-10` rigs (12 records) also need elbows, knees and the foot-lift solve now done in `blender/jointed_rig.py`: not in v2 yet.
  **R6-10joint** (Phase 3B leads): the same tree plus `joint_Left_Elbow` / `joint_Right_Elbow` under `part_*_Arm` and
  `joint_Left_Knee` / `joint_Right_Knee` under `part_*_Leg`, each at its part's origin (the box centre) with identity rest
  rotation; the lower sleeve, hand, lower trouser and shoe meshes hang under them. Bends are baked (`core/anim.py
  resolve_bends`), so the frame's Elbow/Knee quaternions are applied as they are. The optional bake key `wardrobe`
  ({actor: outfit variant}) selects the GLB `character:s02:<id>@<variant>`.
- **Outfits, hair, accessories:** children of their part node, named `acc_<asset_id>` / `hair_<asset_id>`; one GLB per outfit variant.
  Materials: metallic-roughness only; any procedural Blender node setup is baked to an image first (not verified for Style 02 yet).
- **Face:** (Phase 2: exported this way by `tools/export_glb.py`; the skin colour is in the material extras and the sidecar) the head mesh keeps Blender's UVs and has a material named `face`; its base-colour texture is swapped per frame from
  `textures[...].ref` (PNG, sRGB; three.js `flipY = false` for glTF). Faces are never re-exported: the PNG cache is shared.
- **Props:** one GLB per `propinfo.PROPS` id, origin at the base centre, Blender front +Y; bounds must match `propinfo` size.
- **Classroom and other sets:** one GLB for static geometry; walls the camera cuts away per shot as separate nodes `cutaway_<wall>`;
  lights are **not** exported (the renderer builds them from the lighting preset id).
- **Sidecar `<key>.asset.json`:** `schema` `oddtown.asset/1`, id, kind, source refs with sha256, manifest provenance ids,
  Blender and exporter versions, units, up axis, node names, triangle count, texture list, bounds.

## 6. What v2 deliberately does not carry

Renderer settings (resolution, samples, quality, look overrides from the command line), cache keys, absolute paths, clearance
statuses, Blender object names. Those stay with each renderer.
