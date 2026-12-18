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


def import_cast(cast_id, name=None, face_path=None, accessories=None):
    """-> rig dict. `accessories` overrides the record's default set (list of asset ids)."""
    rec = load_record(cast_id)
    name = name or cast_id
    if face_path is None:
        raise ValueError("import_cast needs a composed face PNG (tools: bounce/core/face_state.py)")
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)

    outfit = style02_wardrobe.build(rec["outfit"]["asset_id"], rec["skin"]["color"], col, name)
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
    return dict(root=root, joints=joints, parts=parts, collection=col, height=1.0, type="R6", root_part="Torso",
                data={"name": name, "style": rec["style"], "cast_id": cast_id, "record": rec})
