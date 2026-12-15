"""Oddtown Studio — Independent Style 02 (Roblox-like) Character Builder.

100% original, commercially cleared procedural bmesh + Pillow decals.
Drop-in compatible with bounce/core/anim.py & rbx_import.py's 6-joint R6 rig:
  root (0,0,0) -> Torso_joint (0,0,3.0) -> Torso
    -> Head_joint, Right Arm_joint, Left Arm_joint, Right Leg_joint, Left Leg_joint
Avatar faces Blender +Y. 1 stud = 1 Blender unit.
"""
import math
import os

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

FACES = ("neutral", "happy", "surprised", "angry", "fearful", "confused", "suspicious")


def _lin(hex_or_rgb):
    if isinstance(hex_or_rgb, str):
        h = hex_or_rgb.lstrip("#")
        c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    else:
        c = list(hex_or_rgb[:3])
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c)


def _mat_stylized(name, color, roughness=0.72, specular=0.32, sss=0.0,
                  bump_scale=0.0, bump_strength=0.0, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    r, g, b = _lin(color)
    bsdf.inputs["Base Color"].default_value = (r, g, b, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    if sss > 0 and "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = sss
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.08
    if bump_strength > 0 and bump_scale > 0:
        coord = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 6.0
        noise.inputs["Roughness"].default_value = 0.65
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.02
        nt.links.new(coord.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _head_face_material(name, skin_color, face_path):
    """Skin material with alpha-blended 1024x1024 cartoon face decal on front UVs."""
    mat = _mat_stylized(name, skin_color, roughness=0.58, specular=0.28, sss=0.08)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    r, g, b = _lin(skin_color)

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(face_path, check_existing=True)
    tex.interpolation = "Cubic"
    tex.extension = "CLIP"

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = (r, g, b, 1.0)
    nt.links.new(tex.outputs["Alpha"], mix.inputs[0])
    nt.links.new(tex.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    return mat


def _bevel_box(bm, size, offset=(0, 0, 0), rot=(0, 0, 0), bevel=0.06, segs=3, mat_idx=0):
    prev_faces = set(bm.faces)
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    sx, sy, sz = size
    for v in verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    edges = list({e for v in verts for e in v.link_edges})
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=segs, affect="EDGES", clamp_overlap=True)
    new_faces = [f for f in bm.faces if f not in prev_faces]
    for f in new_faces:
        f.material_index = mat_idx
        f.smooth = True

    new_verts = list({v for f in new_faces for v in f.verts})
    mat_xf = Matrix.Translation(offset) @ Euler(rot, "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=mat_xf, verts=new_verts)
    return set(new_faces)


def _new_part_obj(name, col, mats, bm, parent=None, loc=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    if parent:
        ob.parent = parent
    ob.location = loc
    return ob


def _build_head_mesh(name, col, face_mat, hair_mat, loc):
    """Beveled stylized blocky-avatar head + dedicated front-face UV quad + sculpted hair clumps."""
    bm = bmesh.new()
    # Slightly rounded blocky head (1.22 x 1.20 x 1.24)
    _bevel_box(bm, (1.22, 1.18, 1.22), offset=(0, 0, 0), bevel=0.18, segs=4, mat_idx=0)

    # Project front face UVs cleanly onto the +Y face (face looks toward +Y)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        if f.normal.y > 0.72:
            for l in f.loops:
                u = (l.vert.co.x / 0.96) * 0.5 + 0.5
                v = (l.vert.co.z / 0.98) * 0.5 + 0.5
                l[uv_layer].uv = (u, v)
        else:
            for l in f.loops:
                l[uv_layer].uv = (0.01, 0.01)  # transparent skin border

    # Sculpted stylized hair clumps (mat_idx=1) - clean fit above brow, zero eye intersection
    hair_clumps = [
        # Main crown volume
        ((1.30, 1.26, 0.44), (0.0, -0.04, 0.46), (0.0, 0.0, 0.0), 0.11),
        # Back hair curtain
        ((1.28, 0.34, 1.05), (0.0, -0.49, 0.12), (0.06, 0.0, 0.0), 0.09),
        # Left & right temple locks
        ((0.24, 0.78, 0.74), (-0.56, -0.16, 0.24), (0.0, 0.05, 0.0), 0.07),
        ((0.24, 0.78, 0.74), (0.56, -0.16, 0.24), (0.0, -0.05, 0.0), 0.07),
        # Swept stylized front bangs (sitting high on forehead z >= 0.46 so brows stay visible)
        ((0.46, 0.34, 0.26), (-0.34, 0.48, 0.52), (-0.18, 0.0, -0.18), 0.08),
        ((0.52, 0.38, 0.28), (0.06, 0.52, 0.54), (-0.22, 0.0, 0.10), 0.08),
        ((0.42, 0.32, 0.26), (0.42, 0.44, 0.50), (-0.16, 0.0, 0.24), 0.07),
        # Layered back hair clumps (tapered nape, not a flat slab)
        ((1.24, 0.32, 0.68), (0.0, -0.49, 0.26), (0.08, 0.0, 0.0), 0.10),
        ((0.96, 0.28, 0.44), (0.0, -0.52, -0.10), (0.14, 0.0, 0.0), 0.09),
        # Top tuft silhouette accent
        ((0.58, 0.54, 0.24), (-0.08, 0.06, 0.68), (-0.08, 0.10, 0.12), 0.07),
    ]
    for sz, off, rot, bev in hair_clumps:
        _bevel_box(bm, sz, offset=off, rot=rot, bevel=bev, segs=3, mat_idx=1)

    return _new_part_obj(name, col, [face_mat, hair_mat], bm, loc=loc)


def _build_torso_mesh(name, col, hoodie_mat, trim_mat, skin_mat, metal_mat, loc):
    """Layered hoodie torso: body, collar rim, draped hood, kangaroo pocket, hem, drawstrings."""
    bm = bmesh.new()
    # Neck bridge (skin) so head never floats with a gap
    _bevel_box(bm, (0.56, 0.56, 0.30), offset=(0, 0, 1.04), bevel=0.06, segs=2, mat_idx=2)
    # Main hoodie torso
    _bevel_box(bm, (2.00, 1.06, 1.98), offset=(0, 0, 0.0), bevel=0.09, segs=3, mat_idx=0)
    # Ribbed bottom hem band (trim)
    _bevel_box(bm, (2.04, 1.10, 0.22), offset=(0, 0, -0.90), bevel=0.05, segs=3, mat_idx=1)
    # Collar / hood neck ring
    _bevel_box(bm, (1.26, 0.96, 0.24), offset=(0, -0.04, 0.96), bevel=0.07, segs=3, mat_idx=1)
    # Draped hood at the back (raised cleanly above backpack)
    _bevel_box(bm, (1.22, 0.44, 0.48), offset=(0, -0.60, 0.78), rot=(0.24, 0, 0), bevel=0.11, segs=3, mat_idx=0)
    # Front kangaroo pocket + upper seam trim
    _bevel_box(bm, (1.34, 0.14, 0.62), offset=(0, 0.52, -0.46), bevel=0.04, segs=3, mat_idx=1)
    _bevel_box(bm, (1.36, 0.06, 0.05), offset=(0, 0.56, -0.17), bevel=0.015, segs=2, mat_idx=0)
    # Two drawstrings + metallic aglets on chest
    for sx in (-0.18, 0.18):
        _bevel_box(bm, (0.05, 0.05, 0.48), offset=(sx, 0.54, 0.62), rot=(0.06, 0, 0), bevel=0.015, segs=2, mat_idx=1)
        _bevel_box(bm, (0.06, 0.06, 0.09), offset=(sx, 0.55, 0.36), bevel=0.015, segs=2, mat_idx=3)

    return _new_part_obj(name, col, [hoodie_mat, trim_mat, skin_mat, metal_mat], bm, loc=loc)


def _build_arm_mesh(name, col, side_sign, hoodie_mat, trim_mat, skin_mat, loc):
    """Layered hoodie sleeve, ribbed cuff, seam detail, and beveled hand."""
    bm = bmesh.new()
    # Shoulder cap (overlap slightly into torso for zero gap)
    _bevel_box(bm, (0.94, 0.96, 1.44), offset=(0, 0, 0.22), bevel=0.08, segs=3, mat_idx=0)
    # Sleeve seam accent strip on outer arm
    _bevel_box(bm, (0.06, 0.24, 1.32), offset=(side_sign * 0.46, 0, 0.22), bevel=0.02, segs=2, mat_idx=1)
    # Ribbed wrist cuff
    _bevel_box(bm, (0.96, 0.98, 0.18), offset=(0, 0, -0.52), bevel=0.05, segs=3, mat_idx=1)
    # Stylized hand
    _bevel_box(bm, (0.78, 0.78, 0.46), offset=(0, 0, -0.78), bevel=0.10, segs=3, mat_idx=2)
    return _new_part_obj(name, col, [hoodie_mat, trim_mat, skin_mat], bm, loc=loc)


def _build_leg_mesh(name, col, pants_mat, shoe_mat, sole_mat, lace_mat, loc):
    """Trousers with cuff + sculpted sneaker with rubber outsole, toe cap, and laces."""
    bm = bmesh.new()
    # Trouser leg
    _bevel_box(bm, (0.94, 0.96, 1.48), offset=(0, 0, 0.26), bevel=0.07, segs=3, mat_idx=0)
    # Trouser cuff fold
    _bevel_box(bm, (0.98, 1.00, 0.14), offset=(0, 0, -0.44), bevel=0.04, segs=2, mat_idx=0)
    # Sneaker upper
    _bevel_box(bm, (0.94, 1.14, 0.36), offset=(0, 0.08, -0.68), bevel=0.07, segs=3, mat_idx=1)
    # White/cream rubber outsole
    _bevel_box(bm, (0.98, 1.20, 0.15), offset=(0, 0.09, -0.92), bevel=0.04, segs=3, mat_idx=2)
    # Toe cap
    _bevel_box(bm, (0.88, 0.34, 0.22), offset=(0, 0.54, -0.78), bevel=0.05, segs=2, mat_idx=2)
    # Two lace bars
    for lz, ly in ((-0.56, 0.32), (-0.64, 0.44)):
        _bevel_box(bm, (0.46, 0.08, 0.05), offset=(0, ly, lz), bevel=0.015, segs=2, mat_idx=3)
    return _new_part_obj(name, col, [pants_mat, shoe_mat, sole_mat, lace_mat], bm, loc=loc)


def _build_backpack_mesh(name, col, pack_mat, trim_mat, metal_mat):
    """Interchangeable student backpack attached cleanly to Torso (no pocket overlap)."""
    bm = bmesh.new()
    # Main pack body (lowered slightly so hoodie hood remains visible above)
    _bevel_box(bm, (1.42, 0.60, 1.38), offset=(0, -0.84, -0.10), bevel=0.10, segs=3, mat_idx=0)
    # Front zippered pocket
    _bevel_box(bm, (1.14, 0.24, 0.72), offset=(0, -1.14, -0.34), bevel=0.06, segs=3, mat_idx=1)
    # Zipper pull & bar
    _bevel_box(bm, (0.92, 0.05, 0.05), offset=(0, -1.24, -0.06), bevel=0.015, segs=2, mat_idx=2)
    # Top carry loop
    _bevel_box(bm, (0.40, 0.14, 0.18), offset=(0, -0.82, 0.64), bevel=0.04, segs=2, mat_idx=1)
    # Twin shoulder straps wrapping over shoulders and curving outward above kangaroo pocket
    for sx in (-0.64, 0.64):
        _bevel_box(bm, (0.20, 1.18, 0.10), offset=(sx, -0.02, 1.01), bevel=0.03, segs=2, mat_idx=1)
        _bevel_box(bm, (0.20, 0.10, 1.02), offset=(sx, 0.56, 0.48), bevel=0.03, segs=2, mat_idx=1)
    return _new_part_obj(name, col, [pack_mat, trim_mat, metal_mat], bm)


def _build_cap_mesh(name, col, cap_mat, trim_mat):
    """Optional interchangeable baseball cap accessory attached cleanly to Head."""
    bm = bmesh.new()
    _bevel_box(bm, (1.32, 1.28, 0.42), offset=(0, -0.02, 0.56), bevel=0.10, segs=3, mat_idx=0)
    _bevel_box(bm, (1.22, 0.72, 0.10), offset=(0, 0.68, 0.40), rot=(0.08, 0, 0), bevel=0.04, segs=2, mat_idx=1)
    return _new_part_obj(name, col, [cap_mat, trim_mat], bm)


def _empty(name, col, size=0.3):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = size
    col.objects.link(e)
    return e


def import_stylized_character(name="kai_v2", spec=None):
    """Build an R6-compatible Style 02 (Roblox-like) character in Blender."""
    spec = spec or {}
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    faces_dir = os.path.join(root_dir, "assets", "stylized", "faces")
    if not all(os.path.exists(os.path.join(faces_dir, f"{f}.png")) for f in FACES):
        raise FileNotFoundError(f"Missing stylized faces in {faces_dir}; run stylized_faces.py first")

    skin = spec.get("skin", "#D69E76")
    hoodie = spec.get("hoodie", "#E3A638")
    hoodie_trim = spec.get("hoodie_trim", "#C88422")
    pants = spec.get("pants", "#334257")
    shoe = spec.get("shoe", "#2B323D")
    sole = spec.get("sole", "#EAE6DC")
    hair = spec.get("hair", "#26201D")
    pack = spec.get("backpack", "#2E5469")
    pack_trim = spec.get("backpack_trim", "#1E3847")
    face_expr = spec.get("face", "happy")
    accessory = spec.get("accessory", "backpack")  # "backpack", "cap", or None

    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)

    m_face = _head_face_material(f"{name}_head", skin, os.path.join(faces_dir, f"{face_expr}.png"))
    m_skin = _mat_stylized(f"{name}_skin", skin, roughness=0.58, specular=0.28, sss=0.08)
    m_hoodie = _mat_stylized(f"{name}_hoodie", hoodie, roughness=0.84, specular=0.18, bump_scale=55.0, bump_strength=0.06)
    m_trim = _mat_stylized(f"{name}_trim", hoodie_trim, roughness=0.86, specular=0.16, bump_scale=75.0, bump_strength=0.05)
    m_pants = _mat_stylized(f"{name}_pants", pants, roughness=0.82, specular=0.16, bump_scale=65.0, bump_strength=0.05)
    m_shoe = _mat_stylized(f"{name}_shoe", shoe, roughness=0.62, specular=0.30)
    m_sole = _mat_stylized(f"{name}_sole", sole, roughness=0.48, specular=0.35)
    m_hair = _mat_stylized(f"{name}_hair", hair, roughness=0.55, specular=0.38)
    m_metal = _mat_stylized(f"{name}_metal", "#C6CCD4", roughness=0.28, specular=0.60, metallic=0.85)
    m_pack = _mat_stylized(f"{name}_pack", pack, roughness=0.78, specular=0.20, bump_scale=50.0, bump_strength=0.05)
    m_pack_trim = _mat_stylized(f"{name}_pack_trim", pack_trim, roughness=0.72, specular=0.22)

    root = _empty(f"{name}_root", col, 1.0)
    joints, parts = {}, {}

    # 1. Torso (center at z = 3.0 above feet)
    j_torso = _empty(f"{name}_Torso_joint", col)
    j_torso.parent = root
    j_torso.location = (0.0, 0.0, 3.0)
    p_torso = _build_torso_mesh(f"{name}_Torso", col, m_hoodie, m_trim, m_skin, m_metal, (0, 0, 0))
    p_torso.parent = j_torso
    joints["Torso"], parts["Torso"] = j_torso, p_torso

    # 2. Head (pivot at neck z = +1.0, center at +0.62 above pivot -> 4.62)
    j_head = _empty(f"{name}_Head_joint", col)
    j_head.parent = p_torso
    j_head.location = (0.0, 0.0, 1.0)
    p_head = _build_head_mesh(f"{name}_Head", col, m_face, m_hair, (0.0, 0.0, 0.66))
    p_head.parent = j_head
    joints["Head"], parts["Head"] = j_head, p_head

    # 3. Arms (shoulder pivot at x = ±1.48, z = +0.52 relative to Torso)
    for side, sx in (("Right Arm", 1.0), ("Left Arm", -1.0)):
        j_arm = _empty(f"{name}_{side}_joint", col)
        j_arm.parent = p_torso
        j_arm.location = (sx * 1.48, 0.0, 0.52)
        p_arm = _build_arm_mesh(f"{name}_{side}", col, sx, m_hoodie, m_trim, m_skin, (0.0, 0.0, -0.50))
        p_arm.parent = j_arm
        joints[side], parts[side] = j_arm, p_arm

    # 4. Legs (hip pivot at x = ±0.50, z = -1.00 relative to Torso -> world z = 2.00; shoe sole bottom = -1.00 -> world z = 0.00)
    for side, sx in (("Right Leg", 0.50), ("Left Leg", -0.50)):
        j_leg = _empty(f"{name}_{side}_joint", col)
        j_leg.parent = p_torso
        j_leg.location = (sx, 0.0, -1.00)
        p_leg = _build_leg_mesh(f"{name}_{side}", col, m_pants, m_shoe, m_sole, m_sole, (0.0, 0.0, -1.00))
        p_leg.parent = j_leg
        joints[side], parts[side] = j_leg, p_leg

    # 5. Interchangeable Accessory
    if accessory == "backpack":
        acc = _build_backpack_mesh(f"{name}_backpack", col, m_pack, m_pack_trim, m_metal)
        acc.parent = p_torso
    elif accessory == "cap":
        acc = _build_cap_mesh(f"{name}_cap", col, m_pack, m_pack_trim)
        acc.parent = p_head

    return dict(
        root=root, joints=joints, parts=parts, collection=col,
        height=1.0, type="R6", root_part="Torso",
        data={"name": name, "style": "style_02_roblox_like", "faces_dir": faces_dir},
    )
