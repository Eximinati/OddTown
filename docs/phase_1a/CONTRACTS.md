# Phase 1A build contracts

Shared by every builder. Design authority: docs/subphase_1_1b/ (STYLE_02.md, LOOK_AND_SETS.md, tokens.json).
Units are studs. Z up. +Y is the character's face.

## Materials
Use `blender/style02_materials.py`: `token_mat(name, family, color=None, **over)`, `image_mat(name, family, png)`,
`palette("school")`, `shade(hex, f)`, `lin(hex)`. Hex is display sRGB; the helper decodes it once.
Families: skin hair cotton denim leather plastic painted_wood natural_wood painted_metal brushed_metal glass
ceramic paper chalkboard concrete painted_wall flooring stone vegetation magic.

## Character body (rigid 6-part rig; no elbows, knees or fingers)
Part boxes, in each part's local coords (origin = box centre):
- Torso 2.00 x 1.00 x 2.00 (x, y, z). Neck/head sits on top; head centre is at torso-local z = +1.58.
- Arm 0.98 x 0.98 x 2.00. Shoulder pivot is at the inner edge, 0.5 below the top. Lower ~0.5 reads as hand/skin.
- Leg 0.98 x 0.98 x 2.00. Sole at local z = -1.00 exactly (ground contact is computed from these boxes).
Garments may bulge at most 0.12 outside a box on outward faces, 0.00 on the faces that touch another part
(torso sides, arm inner face, leg inner faces, leg top), and 0.00 below the sole.

Head H1 (from `style02_import._make_capsule_head(..., head_variant="H1")`), head-local coords, origin = head
mesh centre: half-width x 0.64, half-depth y 0.58, z from -0.68 (neck stem) to +0.61 (crown), superellipse p=3
cross-section. Face art occupies the front (+Y) with brows up to about z = +0.30.

## Interfaces
- `blender/style02_hair.py`: `build(hair_id, color_hex, collection, head_variant="H1", name="hair") -> [objects]`
  objects unparented, head-local coords, linked into `collection`. Unknown id raises ValueError.
  Ids: hair-s02-kai-layered, hair-s02-short-textured, hair-s02-side-part, hair-s02-long-layered, hair-s02-teacher.
  Also export `HAIR` = {id: {"label", "heads": ["H1","H2"], "headphones_ok": bool}}.
- `blender/style02_wardrobe.py`: `build(outfit_id, skin_hex, collection, name) -> {part: [primary, extra...]}` for
  parts "Torso","Left Arm","Right Arm","Left Leg","Right Leg" (primary = one mesh per part, identity transform,
  origin at part centre; extras in the same coords). `build_accessory(acc_id, collection, name) -> (part_name, objs)`
  (part-local coords; part_name may be "Head"). Unknown ids raise ValueError. Export `OUTFITS`, `ACCESSORIES`.
  Ids: outfit-s02-kai-hoodie, outfit-s02-nora-cardigan, outfit-s02-vance-waistcoat; acc-s02-backpack,
  acc-s02-satchel, acc-s02-glasses, acc-s02-headphones-neck.
- Cast records: assets/style02/cast/{kai,nora,vance}.json. Assembler: blender/style02_cast.py (lead-owned).

## Classroom coordinates (Phase 1A, supersedes the old layout)
The engine's default camera sits on +Y looking -Y and yaw 0 faces +Y. So the set's "back wall you see" must be
at -Y. Room interior x in [-10.8, 10.8], y in [-9.8, 9.8].
- TEACHING WALL at y = -10 (board face about y = -9.76, board 9.6 wide centred x = 0, z 3.2..7.1).
- Windows on the -X wall. Entrance door on the +X wall centred y = -6.5 (teacher walks in along y = -6.5 from
  x = 11.5). Rear wall (coat hooks, art board) at y = +10.
- Teacher desk centred (7.8, -4.2), about 3.4 x 1.7, top surface z = 2.55 (a pizza box lands on it at (8.0, -4.4)).
- Student desks: 3 columns x = -6.6, 0, +6.6 and 3 rows y = 0.8, 4.2, 7.6; students face -Y so chairs are on the
  +Y side of each desk. Character width with arms is 4.0, so aisles between desk edges must be >= 4.0 for the two
  main aisles.
- Actor stage: x in [-8, 5], y in [-9.0, -2.0] stays free of furniture.
- bounce/render/setlib/classroom.json lists spots and "obstacles": [{"id","x":[min,max],"y":[min,max],"h"}] for every
  floor-standing object (used by the clearance test).
