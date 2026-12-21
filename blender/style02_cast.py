"""Assemble a Style 02 production-candidate character from its identity record (assets/style02/cast/<id>.json).

Same rig dict as rbx_import.import_avatar, with the SAME joint pivots core/anim.py assumes (shoulder at the torso
edge, x = +-1.0; hip at x = +-0.5, z = -1.0), so ground contact, bounds and framing stay correct.

Module contracts used here:
    style02_hair.build(hair_id, color_hex, collection, head_variant, name) -> [objects]   head-local coords
    style02_wardrobe.build(outfit_id, skin_hex, collection, name) -> {part: [primary, extra...]}
        part-local coords (origin = part box centre); primary has an identity transform; extras follow it
    style02_wardrobe.build_accessory(acc_id, collection, name) -> (part_name, [objects])  part-local coords
A missing record, hair, outfit or accessory is an error: nothing silently falls back to an upstream avatar.
"""
import json
import math
import os

import bpy

import style02_hair
import style02_import
import style02_wardrobe
from style02_materials import ROOT, token_mat

CAST_DIR = os.path.join(ROOT, "assets", "style02", "cast")
PARTS = ("Torso", "Left Arm", "Right Arm", "Left Leg", "Right Leg")


def load_record(cast_id):
    path = os.path.join(CAST_DIR, cast_id + ".json")
    if not os.path.exists(path):
        raise FileNotFoundError("no Style 02 identity record for %r (%s)" % (cast_id, path))
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _head_material(name, skin, face_path):
    mat = token_mat(name, "skin", skin)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(face_path, check_existing=True)
    tex.interpolation = "Linear"
    tex.extension = "CLIP"
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = bsdf.inputs["Base Color"].default_value[:]
    nt.links.new(tex.outputs["Alpha"], mix.inputs[0])
    nt.links.new(tex.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    return mat


def _empty(name, col):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.3
    col.objects.link(e)
    return e


def _attach(objs, parent):
    for ob in objs:
        if ob.parent is None:
            ob.parent = parent


def outfit_id(rec, variant=None):
    """The outfit to build: the record's default, or a named variant from its `outfits` table (casual, date, ...)."""
    if not variant:
        return rec["outfit"]["asset_id"]
    table = rec.get("outfits") or {}
    if variant in table:
        return table[variant]
    if variant in table.values():
        return variant
    raise ValueError("%s has no outfit %r (has: %s)" % (rec["id"], variant, ", ".join(sorted(table)) or "none"))


def import_cast(cast_id, name=None, face_path=None, accessories=None, outfit=None):
    """-> rig dict. `accessories` overrides the record's default set (list of asset ids); `outfit` picks a variant."""
    rec = load_record(cast_id)
    name = name or cast_id
    if face_path is None:
        raise ValueError("import_cast needs a composed face PNG (tools: bounce/core/face_state.py)")
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)

    outfit = style02_wardrobe.build(outfit_id(rec, outfit), rec["skin"]["color"], col, name)
    missing = [p for p in PARTS if not outfit.get(p)]
    if missing:
        raise ValueError("outfit %s has no mesh for %s" % (rec["outfit"]["asset_id"], missing))

    tint = rec["outfit"].get("tint")          # optional colour for the top (torso and arms)
    if tint:
        mat = style02_wardrobe._flat("Tint", "cotton", tint)
        for part in ("Torso", "Left Arm", "Right Arm"):
            for ob in outfit.get(part, [])[:1]:
                if ob.data.materials:
                    ob.data.materials[0] = mat

    root = _empty(name + "_root", col)
    joints, parts = {}, {}
    for part in PARTS:
        primary = outfit[part][0]
        joint = _empty("%s_%s_joint" % (name, part), col)
        primary.parent = None
        _attach(outfit[part][1:], primary)
        if part == "Torso":
            joint.parent, joint.location = root, (0.0, 0.0, 3.0)
            primary.parent = joint
        else:
            sx = 1.0 if part.startswith("Right") else -1.0
            joint.parent = parts["Torso"]
            if part.endswith("Arm"):
                joint.location, offset = (sx * 1.0, 0.0, 0.5), (sx * 0.5, 0.0, -0.5)
            else:
                joint.location, offset = (sx * 0.5, 0.0, -1.0), (0.0, 0.0, -1.0)
            primary.parent = joint
            primary.location = offset
        joints[part], parts[part] = joint, primary

    head_joint = _empty(name + "_Head_joint", col)
    head_joint.parent = parts["Torso"]
    head_joint.location = (0.0, 0.0, 1.0)
    variant = rec["head"]["variant"]
    head = style02_import._make_capsule_head(
        name + "_Head", col, _head_material(name + "_face", rec["skin"]["color"], face_path), head_variant=variant)
    head.parent = head_joint
    head.location = (0.0, 0.0, 0.58)
    joints["Head"], parts["Head"] = head_joint, head

    hair = style02_hair.build(rec["hair"]["asset_id"], rec["hair"]["color"], col, variant, name + "_hair")
    _attach(hair, head)

    if accessories is None:
        accessories = [a["asset_id"] for a in rec["accessories"] if a.get("default")]
    for acc in accessories:
        part, objs = style02_wardrobe.build_accessory(acc, col, "%s_%s" % (name, acc))
        _attach(objs, parts[part])

    root.rotation_mode = "XYZ"
    rig = dict(root=root, joints=joints, parts=parts, collection=col, height=1.0, type="R6", root_part="Torso",
               data={"name": name, "style": rec["style"], "cast_id": cast_id, "record": rec})
    if rec.get("body", {}).get("rig") == "R6-10joint":
        split_limbs(rig, col, name)
    return rig


# ------------------------------------------------------------------ R6-10joint: elbows and knees (Phase 3B)
# Same pivots as R6 (anim.PARTS), so framing, ground contact and every existing move keep working. Each arm and leg
# part is cut at its centre (part-local z = 0): the elbow sits half way down the arm box, the knee half way down the
# leg box (bounce/core/anim.py SEGMENTS). A rounded cuff of the garment's own cloth hides the cut when the joint bends.
# Bends come from the bake (resolved once in Python, so Blender and Three.js draw the same angles).

def _cut(ob, keep_upper):
    import bmesh
    from mathutils import Vector
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    res = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=Vector((0, 0, 0)), plane_no=Vector((0, 0, 1)),
                                 clear_inner=keep_upper, clear_outer=not keep_upper)
    cut_edges = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
    if cut_edges:
        bmesh.ops.holes_fill(bm, edges=cut_edges, sides=0)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()


def _span(ob):
    zs = [v.co.z for v in ob.data.vertices]
    return (min(zs), max(zs)) if zs else (0.0, 0.0)


def _joint_cover(col, label, part, mat, depth_hint=0.49, width_hint=0.49):
    """A short rounded cylinder across the limb (axis = x) at the joint, in the garment's cloth."""
    import bmesh
    from mathutils import Matrix
    bm = bmesh.new()
    xs = [v.co.x for v in part.data.vertices if abs(v.co.z) < 0.25] or [-width_hint, width_hint]
    ys = [v.co.y for v in part.data.vertices if abs(v.co.z) < 0.25] or [-depth_hint, depth_hint]
    half_w = max(0.3, (max(xs) - min(xs)) / 2 - 0.012)
    radius = max(0.3, (max(ys) - min(ys)) / 2 - 0.004)
    bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=radius, radius2=radius, depth=2 * half_w,
                          matrix=Matrix.Translation(((max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2, 0.0))
                          @ Matrix.Rotation(math.pi / 2, 4, "Y"))
    mesh = bpy.data.meshes.new(label)
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = True
    ob = bpy.data.objects.new(label, mesh)
    col.objects.link(ob)
    mesh.materials.append(mat)
    mod = ob.modifiers.new("Soft edge", "BEVEL")
    mod.width, mod.segments, mod.limit_method = 0.05, 3, "ANGLE"
    return ob


def split_limbs(rig, col, name):
    rig["baked_bends"] = True                    # blender_render applies the bake's Elbow/Knee joints directly
    rig["rig_type"] = "R6-10joint"
    for part, label in (("Left Arm", "Left Elbow"), ("Right Arm", "Right Elbow"),
                        ("Left Leg", "Left Knee"), ("Right Leg", "Right Knee")):
        upper = rig["parts"][part]
        joint = _empty("%s_%s_joint" % (name, label.replace(" ", "_")), col)
        joint.parent, joint.location = upper, (0.0, 0.0, 0.0)      # the part's origin is the box centre = the joint
        joint.rotation_mode = "XYZ"
        cloth = None
        for ob in [upper] + [c for c in upper.children if c.type == "MESH"]:
            low, high = _span(ob)
            if low >= -1e-4:
                continue                                           # wholly above the joint: stays on the upper segment
            if high <= 1e-4 and ob is not upper:
                ob.parent = joint                                  # wholly below (cuffs, hands, shoes)
                continue
            lower = ob.copy()
            lower.data = ob.data.copy()
            lower.name = ob.name + " lower"
            col.objects.link(lower)
            _cut(ob, keep_upper=True)
            _cut(lower, keep_upper=False)
            lower.parent = joint
            lower.matrix_parent_inverse.identity()
            lower.location = ob.location if ob is not upper else (0.0, 0.0, 0.0)
            if cloth is None and ob.data.materials:
                cloth = ob.data.materials[0]
        if cloth is not None:
            cover = _joint_cover(col, "%s %s cover" % (name, label), upper, cloth)
            cover.parent = upper
        rig["joints"][label] = joint
    return rig
