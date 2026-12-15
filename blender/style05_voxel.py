"""Style 05 Voxel: people built from cubes, with the studio face drawn as hard pixels. Original procedural geometry.

Record (assets/style05/cast/<id>.json): skin.color, hair {color, shape: short|long|bun}, outfit {shirt, pants, shoes, trim},
accessories (acc-s05-scarf, colour = signature), optional "missing": {"Right Arm": layers, "cheek": true} to take the bottom cube
layers off a limb or a square out of the face (variant characters for stories where pieces of someone disappear),
outfit "coat" / "skirt" / "apron" colours, "hat" colour, "beard" colour.

Rig: the same R6 six-part rig as every studio character (see CHARACTERS.md): limb boxes 1 x 2 x 1 studs, no bending
elbows or knees; the elbow and knee are marked in the shape, and all movement comes from the shared engine.
"""
import json

import styles
from style02_cast import _head_material
from style02_materials import lin, shade, token_mat
from cast_rig import assemble, new_collection
import voxel_mesh as V

U = 0.25                      # body cube, studs (torso 8x4x8, limbs 4x4x8)
H = 1.25 / 8                  # head cube (8x8x8)
EDGE = "#9FF3FF"              # the lit edge where cubes are gone


def _record(cast_id):
    path = styles.find_record(cast_id)
    if path is None:
        raise ValueError("no identity record for %r" % cast_id)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _limb(name, col, rec, part, origin):
    o, skin = rec["outfit"], rec["skin"]["color"]
    arm = part.endswith("Arm")
    cells = {}
    V.fill(cells, 0, 4, 0, 4, 0, 8, o["shirt"] if arm else o["pants"])
    V.fill(cells, 0, 4, 0, 4, 0, 2, skin if arm else o["shoes"])
    if arm:
        V.fill(cells, 0, 4, 0, 4, 2, 3, o["trim"])                       # cuff
    else:
        V.fill(cells, 0, 4, 4, 5, 0, 2, o["shoes"])                      # toe cap
    band = shade(o["shirt"] if arm else o["pants"], 0.72)                # elbow / knee row, like the folds on
    for i in range(4):                                                   # the Roblox-like sleeves and trousers;
        for j in range(4):                                               # the corners are cut so it reads as a joint
            if (i in (0, 3)) and (j in (0, 3)):
                del cells[(i, j, 4)]
            else:
                cells[(i, j, 4)] = band
    if arm:
        cells[(-1 if part.startswith("Right") else 4, 3, 1)] = skin      # thumb, on the body side
    else:
        V.fill(cells, 0, 4, 0, 5, 0, 1, shade(o["shoes"], 0.6))          # sole
    gone = rec.get("missing", {}).get(part, 0)
    families = {skin: "skin"}
    if gone:
        cells = {k: c for k, c in cells.items() if k[2] >= gone}
        for (i, j, k) in list(cells):
            if k == gone and (i + j) % 2 == 0:
                cells[(i, j, k)] = EDGE
    ob = V.mesh_object("%s_%s" % (name, part), cells, U, origin, link=col, families=families,
                       vary=None if gone else (0.94, 1.0, 1.05))
    if gone:                                                             # light the broken edge
        glow = token_mat(name + "_edge", "painted_wood", EDGE, emission_strength=2.5)
        for i, m in enumerate(ob.data.materials):
            if tuple(round(x, 2) for x in m.diffuse_color[:3]) == tuple(round(x, 2) for x in lin(EDGE)):
                ob.data.materials[i] = glow
    return ob


def _torso(name, col, rec, scarf):
    o = rec["outfit"]
    cells = {}
    V.fill(cells, 0, 8, 0, 4, 0, 8, o["shirt"])
    V.fill(cells, 0, 8, 0, 4, 0, 1, o["trim"])                           # belt
    for k in (2, 4, 6):
        cells[(3, 3, k)] = o["trim"]                                     # buttons
    V.fill(cells, 2, 6, 3, 4, 7, 8, o["trim"])                           # collar
    if o.get("apron"):
        V.fill(cells, 1, 7, 4, 5, 0, 5, o["apron"])
    if o.get("coat"):                                                    # a long coat flaring below the waist
        V.fill(cells, -1, 9, -1, 5, -4, 0, o["coat"])
        V.fill(cells, 3, 5, 4, 5, -4, 0, o["trim"])
    if o.get("skirt"):                                                   # a too-long nightshirt or dress
        V.fill(cells, -1, 9, -1, 5, -3, 0, o["skirt"])
    if scarf:
        c = rec["signature"]
        V.fill(cells, 1, 7, -1, 5, 8, 9, c)                              # wrap around the neck
        V.fill(cells, 5, 6, 4, 5, 3, 8, c)                               # tail down the front
        V.fill(cells, 6, 7, 4, 5, 4, 8, shade(c, 0.85))
    return V.mesh_object(name + "_Torso", cells, U, (-1.0, -0.5, -1.0), link=col)


def _hair(cells, color, shape):
    V.fill(cells, 0, 8, -1, 8, 8, 9, color)                              # crown
    V.fill(cells, 0, 8, 8, 9, 7, 9, color)                               # fringe, above the brows
    for i in (1, 2, 5):
        cells[(i, 8, 6)] = color
    low = {"short": 3, "bun": 4, "long": -4, "bunches": 4, "fringe": 3}[shape]
    V.fill(cells, -1, 9, -1, 0, low, 9, color)                           # back
    for i in (-1, 8):
        V.fill(cells, i, i + 1, 0, 5 if shape == "long" else 4, 0 if shape == "long" else 4, 8, color)
    if shape == "bun":
        V.fill(cells, 2, 6, 0, 4, 9, 12, color)
    if shape == "bunches":                                               # two stubby bunches sticking out sideways
        V.fill(cells, -4, -1, 2, 5, 6, 9, color)
        V.fill(cells, 9, 12, 2, 5, 6, 9, color)
    if shape == "fringe":                                                # heavy fringe half over one eye
        V.fill(cells, 0, 3, 8, 9, 5, 7, color)


def _head(name, col, rec, face_path):
    skin, hair = rec["skin"]["color"], rec["hair"]
    cells = {}
    V.fill(cells, 0, 8, 0, 8, 0, 8, skin)
    _hair(cells, hair["color"], hair["shape"])
    if rec.get("beard"):
        V.fill(cells, 0, 8, 8, 9, -1, 2, rec["beard"])
        V.fill(cells, 2, 6, 8, 9, -3, -1, rec["beard"])
    if rec.get("hat"):                                                   # tall flat-topped hat
        V.fill(cells, -1, 9, -1, 9, 9, 10, rec["hat"])
        V.fill(cells, 1, 7, 1, 7, 10, 15, rec["hat"])
    face = _head_material(name + "_face", skin, face_path)
    for n in face.node_tree.nodes:
        if n.type == "TEX_IMAGE":
            n.interpolation = "Closest"
    y = 0.628
    corners = ((0.6, y, -0.6), (-0.6, y, -0.6), (-0.6, y, 0.5), (0.6, y, 0.5))     # facing +Y
    uvs = [(0.5 + x / 1.456, 0.45 + (z + 0.08) / 2.756) for x, _, z in corners]   # features 1.3x
    quads = [(corners, uvs, face)]
    if rec.get("missing", {}).get("cheek"):                              # a smooth square where the cheek was
        flat = token_mat(name + "_gone", "painted_wood", "#F6EBD2", emission_strength=0.9)
        yy = 0.634
        quads.append((((0.54, yy, -0.36), (0.22, yy, -0.36), (0.22, yy, -0.04), (0.54, yy, -0.04)), [(-1, -1)] * 4, flat))
    return V.mesh_object(name + "_Head", cells, H, (-0.625, -0.625, -0.625), link=col, families={skin: "skin"},
                         quads=quads)


def import_cast(cast_id, name=None, face_path=None):
    rec = _record(cast_id)
    name = name or cast_id
    if rec.get("design"):                                                # a detailed design of this look
        import style05_hero
        return style05_hero.build(cast_id, name, face_path)
    if face_path is None:
        raise ValueError("import_cast needs a composed face PNG (bounce/core/face_state.py)")
    col = new_collection(name)
    scarf = any(a["asset_id"] == "acc-s05-scarf" and a.get("default") for a in rec["accessories"])
    meshes = {"Torso": _torso(name, col, rec, scarf)}
    for part in ("Left Arm", "Right Arm"):
        meshes[part] = _limb(name, col, rec, part, (-0.5, -0.5, -1.0))
    for part in ("Left Leg", "Right Leg"):
        meshes[part] = _limb(name, col, rec, part, (-0.5, -0.5, -1.0))
    return assemble(rec, name, col, meshes, _head(name, col, rec, face_path))
