"""Style 06 Faceless: smooth porcelain mannequin people with no face. Posture, one accent colour and the camera act.
Original procedural geometry. Record (assets/style06/cast/<id>.json): skin.color, outfit {shirt, pants, shoes},
signature (the accent), accessories (acc-s06-scarf | acc-s06-hood).
"""
import json

import bmesh
import bpy
from mathutils import Matrix

import styles
from style02_materials import token_mat
from cast_rig import assemble, new_collection


def _record(cast_id):
    path = styles.find_record(cast_id)
    if path is None:
        raise ValueError("no identity record for %r" % cast_id)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _object(name, col, bm, mat):
    for f in bm.faces:
        f.smooth = True
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


def _pill(name, col, size, mat, round_, at=(0.0, 0.0, 0.0), taper=1.0, parent=None):
    """Rounded box / capsule. taper < 1 narrows the bottom."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if taper != 1.0:
        for v in bm.verts:
            if v.co.z < 0:
                v.co.x *= taper
                v.co.y *= taper
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=round_, segments=8, profile=0.5, affect="EDGES", clamp_overlap=True)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(at), verts=bm.verts)
    ob = _object(name, col, bm, mat)
    if parent:
        ob.parent = parent
    return ob


def _ball(name, col, radii, mat, at=(0.0, 0.0, 0.0), parent=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=36, v_segments=24, radius=1.0)
    bmesh.ops.scale(bm, vec=radii, verts=bm.verts)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(at), verts=bm.verts)
    ob = _object(name, col, bm, mat)
    if parent:
        ob.parent = parent
    return ob


def _design(cast_id):
    import json
    import styles
    path = styles.find_record(cast_id)
    if path is None:
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f).get("design")


def import_cast(cast_id, name=None, face_path=None):
    if _design(cast_id):                                                 # a detailed design of this look
        import style06_hero
        return style06_hero.build(cast_id, name or cast_id, face_path)
    rec = _record(cast_id)
    name = name or cast_id
    col = new_collection(name)
    o, sig = rec["outfit"], rec["signature"]
    worn = {a["asset_id"] for a in rec["accessories"] if a.get("default")}
    porcelain = token_mat(name + "_skin", "ceramic", rec["skin"]["color"])
    shirt = token_mat(name + "_shirt", "cotton", o["shirt"])
    pants = token_mat(name + "_pants", "cotton", o["pants"])
    shoes = token_mat(name + "_shoes", "painted_wood", o["shoes"])
    accent = token_mat(name + "_accent", "cotton", sig)

    meshes = {"Torso": _pill(name + "_Torso", col, (2.02, 0.96, 2.04), shirt, 0.36, taper=0.80)}
    torso = meshes["Torso"]
    _pill(name + "_pelvis", col, (1.72, 0.90, 0.40), pants, 0.16, at=(0.0, 0.0, -0.90), parent=torso)   # closes the hips
    if "acc-s06-scarf" in worn:
        _pill(name + "_scarf", col, (1.12, 1.02, 0.34), accent, 0.16, at=(0.0, 0.02, 0.98), parent=torso)
        _pill(name + "_scarf_tail", col, (0.34, 0.14, 1.15), accent, 0.06, at=(0.42, 0.52, 0.40), parent=torso)
    if "acc-s06-hood" in worn:
        _ball(name + "_hood", col, (0.78, 0.50, 0.52), accent, at=(0.0, -0.44, 0.92), parent=torso)
        _pill(name + "_zip", col, (0.09, 0.06, 1.7), accent, 0.02, at=(0.0, 0.49, -0.05), parent=torso)
    for part in ("Left Arm", "Right Arm"):                  # same 1 x 2 x 1 rigid part as every R6 arm, shaped
        n = "%s_%s" % (name, part)                          # to read as shoulder, elbow, forearm, cuff and hand
        inner = -1.0 if part.startswith("Right") else 1.0   # thumb faces the body
        arm = _pill(n, col, (0.94, 0.80, 1.00), shirt, 0.36, at=(0.07 * inner, 0.0, 0.50), taper=0.80)
        # a ball on the shoulder pivot (0.5 toward the body, 0.5 up): it turns in place, so no pose can open a gap
        _ball(n + "_shoulder", col, (0.32, 0.37, 0.32), shirt, at=(0.46 * inner, 0.0, 0.50), parent=arm)
        _ball(n + "_elbow", col, (0.29, 0.29, 0.17), porcelain, at=(0.0, 0.0, -0.02), parent=arm)
        _pill(n + "_forearm", col, (0.70, 0.70, 0.66), shirt, 0.31, at=(0.0, 0.0, -0.39), taper=0.86, parent=arm)
        _pill(n + "_cuff", col, (0.70, 0.70, 0.13), accent, 0.06, at=(0.0, 0.0, -0.62), parent=arm)
        _ball(n + "_hand", col, (0.27, 0.24, 0.29), porcelain, at=(0.0, 0.0, -0.82), parent=arm)
        _ball(n + "_thumb", col, (0.10, 0.10, 0.16), porcelain, at=(0.22 * inner, 0.15, -0.77), parent=arm)
        meshes[part] = arm
    for part in ("Left Leg", "Right Leg"):                  # hip, knee, shin, ankle, shoe and sole
        n = "%s_%s" % (name, part)
        leg = _pill(n, col, (0.88, 0.88, 0.96), pants, 0.30, at=(0.0, 0.0, 0.51), taper=0.86)
        _ball(n + "_knee", col, (0.35, 0.35, 0.17), porcelain, at=(0.0, 0.0, 0.01), parent=leg)
        _pill(n + "_shin", col, (0.78, 0.78, 0.76), pants, 0.28, at=(0.0, 0.0, -0.40), taper=0.82, parent=leg)
        _ball(n + "_ankle", col, (0.25, 0.25, 0.12), porcelain, at=(0.0, 0.0, -0.77), parent=leg)
        _pill(n + "_shoe", col, (0.84, 1.16, 0.28), shoes, 0.13, at=(0.0, 0.14, -0.83), parent=leg)
        _pill(n + "_sole", col, (0.88, 1.20, 0.09), pants, 0.04, at=(0.0, 0.14, -0.955), parent=leg)
        meshes[part] = leg
    head = _ball(name + "_Head", col, (0.60, 0.57, 0.68), porcelain)
    _ball(name + "_neck", col, (0.24, 0.24, 0.26), porcelain, at=(0.0, 0.0, -0.64), parent=head)
    if o.get("crest"):                                  # a smooth cap of colour where hair would be
        cap = token_mat(name + "_cap", "painted_wood", o["crest"])
        _ball(name + "_cap", col, (0.64, 0.61, 0.40), cap, at=(0.0, -0.05, 0.36), parent=head)
    return assemble(rec, name, col, meshes, head)
