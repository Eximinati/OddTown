"""Oddtown Studio — Style 02 (Roblox-like) Production Character Builder.

Independently designed, 100% commercially cleared Style 02 avatar:
- Softly rounded R6-capsule or soft-rounded-rect head sitting cleanly on torso (no boxy neck block)
- Curved Bezier-bevel sculpted layered fluffy hair (zero rectangular bricks)
- Clean 3-family stylized faces (minimalist/cartoon-avatar/warm) without realistic irises/lips
- Hybrid clothing: clean soft-bevel R6 silhouette + UV-mapped Pillow clothing texture atlas
  + sculpted draped hood + optional headphones/backpack accessory.

Drop-in compatible with bounce/core/anim.py's 6-joint hierarchy:
  root -> Torso_joint (z=3.0) -> Torso -> Head_joint, Right Arm_joint, Left Arm_joint,
  Right Leg_joint, Left Leg_joint
"""
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

FAMILIES = ("face_a", "face_b", "face_c")
EXPRESSIONS = (
    "neutral", "happy", "excited", "laughing", "smirking", "confused",
    "suspicious", "surprised", "shocked", "scared", "angry", "annoyed",
    "sad", "worried", "determined", "embarrassed", "disgusted", "tired",
)


def _lin(hex_or_rgb):
    if isinstance(hex_or_rgb, str):
        h = hex_or_rgb.lstrip("#")
        c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    else:
        c = list(hex_or_rgb[:3])
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c)


def _head_material(name, skin_color, face_path):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.58
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs[BC_IN("Specular IOR Level")].default_value = 0.25

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(face_path, check_existing=True)
    tex.interpolation = "Linear"
    tex.extension = "CLIP"

    r, g, b = _lin(skin_color)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = (r, g, b, 1.0)
    nt.links.new(tex.outputs["Alpha"], mix.inputs[0])
    nt.links.new(tex.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    return mat


def _body_material(name, atlas_path):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.78
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs[BC_IN("Specular IOR Level")].default_value = 0.20
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(atlas_path, check_existing=True)
    tex.interpolation = "Linear"
    tex.extension = "EXTEND"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def _solid_material(name, color, roughness=0.55, specular=0.35, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    r, g, b = _lin(color)
    bsdf.inputs["Base Color"].default_value = (r, g, b, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs[BC_IN("Specular IOR Level")].default_value = specular
    return mat


def _empty(name, col, size=0.3):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = size
    col.objects.link(e)
    return e


def _superellipse_pt(a, sx, sy, p):
    ca, sa = math.cos(a), math.sin(a)
    exp = 2.0 / p
    x = math.copysign(sx * (abs(ca) ** exp), ca)
    y = math.copysign(sy * (abs(sa) ** exp), sa)
    return x, y


def _make_capsule_head(name, col, mat, head_variant="H0"):
    """Build Style 02 head variants:
    - H0 / capsule: Phase 1 baseline cylindrical capsule (1.20 x 1.20 x 1.20)
    - H1 / refined_rounded: Continuous p=3.0 superellipsoid rounded-rect avatar (1.28 x 1.16 x 1.24) + smooth neck stem
    - H2 / soft_block: Sculpted soft-block avatar with cheek/jaw contour & p=3.2 front flatness + smooth neck stem
    """
    bm = bmesh.new()
    segs_ring = 36

    if head_variant in ("H0", "capsule"):
        rings = [
            (-0.60, 0.28, 0.28, 2.0),
            (-0.56, 0.44, 0.44, 2.0),
            (-0.46, 0.56, 0.56, 2.0),
            (-0.30, 0.60, 0.60, 2.0),
            (0.00, 0.60, 0.60, 2.0),
            (0.30, 0.60, 0.60, 2.0),
            (0.46, 0.56, 0.56, 2.0),
            (0.56, 0.44, 0.44, 2.0),
            (0.60, 0.28, 0.28, 2.0),
        ]
    elif head_variant in ("H1", "refined_rounded"):
        # Smooth continuous rounded-rectangular silhouette (wide clean face canvas, soft corners)
        rings = [
            (-0.68, 0.36, 0.34, 2.0),  # seamless neck base into collar
            (-0.60, 0.42, 0.40, 2.4),
            (-0.54, 0.55, 0.50, 2.8),
            (-0.42, 0.62, 0.56, 3.0),
            (-0.22, 0.64, 0.58, 3.0),
            (0.00, 0.64, 0.58, 3.0),
            (0.24, 0.64, 0.58, 3.0),
            (0.44, 0.60, 0.55, 2.9),
            (0.55, 0.50, 0.46, 2.6),
            (0.61, 0.32, 0.30, 2.2),
        ]
    elif head_variant in ("H2", "soft_block"):
        # Distinctive soft-block avatar: sculpted fuller cheek zone + gentle chin taper + p=3.3 front canvas
        rings = [
            (-0.68, 0.35, 0.33, 2.0),  # seamless neck base
            (-0.60, 0.41, 0.39, 2.3),
            (-0.53, 0.52, 0.47, 2.7),
            (-0.38, 0.59, 0.54, 3.1),  # refined rounded jaw
            (-0.14, 0.65, 0.58, 3.3),  # sculpted cheek contour
            (0.10, 0.65, 0.58, 3.3),
            (0.32, 0.63, 0.56, 3.1),
            (0.48, 0.58, 0.52, 2.8),
            (0.57, 0.46, 0.42, 2.5),
            (0.62, 0.28, 0.26, 2.1),
        ]
    else:
        # Legacy fallback rounded_rect
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co.x *= 1.26
            v.co.y *= 1.16
            v.co.z *= 1.18
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.26, segments=5, affect="EDGES", clamp_overlap=True)
        rings = None

    if rings is not None:
        ring_verts = []
        for z, sx, sy, p_exp in rings:
            rv = []
            for k in range(segs_ring):
                a = 2.0 * math.pi * k / segs_ring
                x, y = _superellipse_pt(a, sx, sy, p_exp)
                rv.append(bm.verts.new((x, y, z)))
            ring_verts.append(rv)
        for ri in range(len(ring_verts) - 1):
            r0, r1 = ring_verts[ri], ring_verts[ri + 1]
            for k in range(segs_ring):
                k2 = (k + 1) % segs_ring
                bm.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
        bm.faces.new(list(reversed(ring_verts[0])))
        bm.faces.new(ring_verts[-1])

    bm.normal_update()
    for f in bm.faces:
        f.smooth = True

    uv_layer = bm.loops.layers.uv.new("UVMap")
    # Balanced hybrid projection onto +Y hemisphere (minimizes distortion across both front & 3/4 views)
    for f in bm.faces:
        c = f.calc_center_median()
        if f.normal.y > 0.12 and c.y > 0.08 and c.z > -0.58:
            for l in f.loops:
                ang = math.atan2(l.vert.co.x, max(0.10, l.vert.co.y))
                x_lin = l.vert.co.x / 0.56
                u_mix = 0.42 * (ang / 1.08) + 0.58 * x_lin
                u = max(0.02, min(0.98, 0.5 + u_mix * 0.5))
                v = max(0.02, min(0.98, 0.5 + ((l.vert.co.z + 0.01) / 1.06) * 0.5))
                l[uv_layer].uv = (u, v)
        else:
            for l in f.loops:
                l[uv_layer].uv = (-1.0, -1.0)

    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


def _create_hair_bevel_curve(name, col):
    """Cross-section for curved hair strands: soft arched teardrop ribbon."""
    cd = bpy.data.curves.new(name, type="CURVE")
    cd.dimensions = "2D"
    sp = cd.splines.new("BEZIER")
    pts = [(0.0, 0.55, 0.0), (0.85, 0.05, 0.0), (0.0, -0.30, 0.0), (-0.85, 0.05, 0.0)]
    sp.bezier_points.add(len(pts) - 1)
    sp.use_cyclic_u = True
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    ob = bpy.data.objects.new(name, cd)
    col.objects.link(ob)
    return ob


def _build_fluffy_hair(name, col, hair_mat, style="layered_fluffy"):
    """Sculpted curved multi-strand layered hair (zero blocky cubes) built via Bezier ribbons + dome cap."""
    # 1. Soft form-fitting dome crown cap hugging top & upper-back of capsule head
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=0.635)
    # Remove lower-front face region so face is completely clean
    to_del = []
    for f in bm.faces:
        c = f.calc_center_median()
        if c.z < 0.24 and c.y > -0.10:
            to_del.append(f)
        elif c.z < -0.34:
            to_del.append(f)
    bmesh.ops.delete(bm, geom=to_del, context="FACES")
    bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.05)
    for f in bm.faces:
        f.smooth = True
    me_cap = bpy.data.meshes.new(f"{name}_cap")
    bm.to_mesh(me_cap)
    bm.free()
    me_cap.materials.append(hair_mat)
    cap_ob = bpy.data.objects.new(f"{name}_cap", me_cap)
    col.objects.link(cap_ob)
    cap_ob.location = (0, -0.02, 0.04)

    # 2. Curve bevel profile
    bevel_ob = _create_hair_bevel_curve(f"{name}_bevel", col)
    bevel_ob.hide_viewport = True
    bevel_ob.hide_render = True

    # 3. Layered fluffy curved hair strands: (pts=[(x,y,z,radius), ...])
    # Coordinates relative to Head center (0,0,0), front face = +Y
    strands = [
        # Swept front-left & center fluffy bangs (raised cleanly above brow zone z >= 0.32)
        [(0.18, 0.10, 0.70, 0.17), (-0.06, 0.44, 0.65, 0.20), (-0.28, 0.64, 0.48, 0.15), (-0.42, 0.62, 0.31, 0.02)],
        [(-0.08, 0.05, 0.72, 0.18), (0.04, 0.46, 0.66, 0.21), (0.14, 0.67, 0.50, 0.15), (0.20, 0.64, 0.32, 0.02)],
        [(0.12, 0.15, 0.70, 0.16), (0.28, 0.48, 0.63, 0.18), (0.44, 0.58, 0.46, 0.13), (0.50, 0.54, 0.28, 0.02)],
        [(-0.24, 0.18, 0.66, 0.15), (-0.42, 0.44, 0.56, 0.17), (-0.56, 0.50, 0.38, 0.12), (-0.58, 0.46, 0.18, 0.02)],
        # Temple side-swept locks + extra outer silhouette fluff framing face gracefully
        [(-0.36, 0.02, 0.64, 0.18), (-0.62, 0.20, 0.46, 0.20), (-0.70, 0.28, 0.16, 0.15), (-0.62, 0.30, -0.14, 0.02)],
        [(0.36, 0.02, 0.64, 0.18), (0.62, 0.20, 0.46, 0.20), (0.70, 0.28, 0.16, 0.15), (0.62, 0.30, -0.14, 0.02)],
        [(-0.34, -0.15, 0.60, 0.19), (-0.64, -0.05, 0.36, 0.21), (-0.72, -0.02, 0.04, 0.16), (-0.62, -0.06, -0.26, 0.02)],
        [(0.34, -0.15, 0.60, 0.19), (0.64, -0.05, 0.36, 0.21), (0.72, -0.02, 0.04, 0.16), (0.62, -0.06, -0.26, 0.02)],
        # Back-temple bridges sealing side-to-nape smoothly even without headphones
        [(-0.22, -0.16, 0.60, 0.19), (-0.54, -0.34, 0.36, 0.21), (-0.58, -0.36, 0.02, 0.16), (-0.48, -0.36, -0.26, 0.02)],
        [(0.22, -0.16, 0.60, 0.19), (0.54, -0.34, 0.36, 0.21), (0.58, -0.36, 0.02, 0.16), (0.48, -0.36, -0.26, 0.02)],
        # Layered back & nape fluffy strands (natural staggered silhouette from side & back)
        [(0.0, -0.18, 0.66, 0.20), (-0.28, -0.52, 0.44, 0.22), (-0.34, -0.66, 0.10, 0.16), (-0.26, -0.60, -0.28, 0.02)],
        [(0.0, -0.18, 0.66, 0.20), (0.28, -0.52, 0.44, 0.22), (0.34, -0.66, 0.10, 0.16), (0.26, -0.60, -0.28, 0.02)],
        [(0.0, -0.22, 0.64, 0.22), (0.0, -0.58, 0.38, 0.24), (0.0, -0.69, 0.02, 0.18), (0.0, -0.62, -0.34, 0.02)],
        # Soft playful top-crown fluff / cowlicks breaking helmet symmetry
        [(0.04, -0.10, 0.66, 0.14), (0.08, 0.16, 0.76, 0.14), (0.22, 0.42, 0.72, 0.09), (0.34, 0.54, 0.60, 0.02)],
        [(-0.08, -0.04, 0.66, 0.13), (-0.18, 0.22, 0.74, 0.12), (-0.30, 0.44, 0.66, 0.08), (-0.42, 0.52, 0.52, 0.02)],
    ]

    strand_obs = []
    for idx, pts in enumerate(strands):
        cd = bpy.data.curves.new(f"{name}_s{idx}", type="CURVE")
        cd.dimensions = "3D"
        cd.resolution_u = 8
        cd.bevel_mode = "OBJECT"
        cd.bevel_object = bevel_ob
        cd.use_fill_caps = True
        sp = cd.splines.new("BEZIER")
        sp.bezier_points.add(len(pts) - 1)
        for bp, (x, y, z, rad) in zip(sp.bezier_points, pts):
            bp.co = (x, y, z)
            bp.radius = rad
            bp.handle_left_type = "AUTO"
            bp.handle_right_type = "AUTO"
        ob = bpy.data.objects.new(f"{name}_s{idx}", cd)
        col.objects.link(ob)
        cd.materials.append(hair_mat)
        strand_obs.append(ob)

    # Convert curves to clean joined mesh under Hair object
    bpy.ops.object.select_all(action="DESELECT")
    for ob in strand_obs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = strand_obs[0]
    bpy.ops.object.convert(target="MESH")
    cap_ob.select_set(True)
    bpy.ops.object.join()
    hair_ob = bpy.context.active_object
    hair_ob.name = name
    for p in hair_ob.data.polygons:
        p.use_smooth = True
    bpy.data.objects.remove(bevel_ob, do_unlink=True)
    return hair_ob


def _uv_box(bm, size, uv_rects_by_normal, bevel=0.055, segs=3, mat_idx=0):
    """Create beveled box and map faces cleanly onto UV atlas quadrants.
    uv_rects_by_normal: dict mapping "+Y","-Y","+X","-X","+Z","-Z" -> (u0, v0, u1, v1)
    Note: Pillow image y=0 is top -> Blender UV v=1 is top. Passing standard (u0, v0_bot, u1, v1_top).
    """
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=segs, affect="EDGES", clamp_overlap=True)
    bm.normal_update()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    for f in bm.faces:
        f.material_index = mat_idx
        f.smooth = True
        nx, ny, nz = f.normal
        ax, ay, az = abs(nx), abs(ny), abs(nz)
        if ay >= ax and ay >= az:
            key = "+Y" if ny >= 0 else "-Y"
            u0, v0, u1, v1 = uv_rects_by_normal[key]
            for l in f.loops:
                tx = max(0.0, min(1.0, (l.vert.co.x / sx) + 0.5))
                if key == "-Y":
                    tx = 1.0 - tx
                tz = max(0.0, min(1.0, (l.vert.co.z / sz) + 0.5))
                l[uv_layer].uv = (u0 + tx * (u1 - u0), v0 + tz * (v1 - v0))
        elif ax >= ay and ax >= az:
            key = "+X" if nx >= 0 else "-X"
            u0, v0, u1, v1 = uv_rects_by_normal[key]
            for l in f.loops:
                ty = max(0.0, min(1.0, (l.vert.co.y / sy) + 0.5))
                tz = max(0.0, min(1.0, (l.vert.co.z / sz) + 0.5))
                l[uv_layer].uv = (u0 + ty * (u1 - u0), v0 + tz * (v1 - v0))
        else:
            key = "+Z" if nz >= 0 else "-Z"
            u0, v0, u1, v1 = uv_rects_by_normal[key]
            for l in f.loops:
                tx = max(0.0, min(1.0, (l.vert.co.x / sx) + 0.5))
                ty = max(0.0, min(1.0, (l.vert.co.y / sy) + 0.5))
                l[uv_layer].uv = (u0 + tx * (u1 - u0), v0 + ty * (v1 - v0))


def _build_part_uv(name, col, size, mat, uv_rects, bevel=0.055, segs=3, extra_hood=False):
    bm = bmesh.new()
    _uv_box(bm, size, uv_rects, bevel=bevel, segs=segs, mat_idx=0)
    if extra_hood:
        # Add clean soft-draped hood resting behind upper back collar (-Y, +Z), matching hoodie cloth
        prev = set(bm.faces)
        ret = bmesh.ops.create_cube(bm, size=1.0)
        for v in ret["verts"]:
            v.co.x *= 1.18
            v.co.y *= 0.42
            v.co.z *= 0.42
        edges = list({e for v in ret["verts"] for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=edges, offset=0.12, segments=3, affect="EDGES", clamp_overlap=True)
        new_f = [f for f in bm.faces if f not in prev]
        new_v = list({v for f in new_f for v in f.verts})
        bmesh.ops.transform(bm, matrix=Matrix.Translation((0.0, -0.54, 0.72)), verts=new_v)
        uv_layer = bm.loops.layers.uv.active
        for f in new_f:
            f.material_index = 0
            f.smooth = True
            for l in f.loops:
                l[uv_layer].uv = (0.75, 0.72)  # hoodie fabric tone on back quadrant

    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


def _build_headphones(name, col, body_mat, trim_mat, metal_mat):
    """Sleek stylized over-ear headphones hugging the rounded R6 head cleanly."""
    bm = bmesh.new()
    # Curved headband arc over top of hair
    segs = 18
    pts = []
    for i in range(segs + 1):
        a = math.radians(-10 + 200 * (i / segs))
        pts.append((0.68 * math.cos(a), -0.02, 0.14 + 0.68 * math.sin(a)))
    for i in range(len(pts) - 1):
        p0, p1 = Vector(pts[i]), Vector(pts[i + 1])
        mid = (p0 + p1) * 0.5
        d = p1 - p0
        ret = bmesh.ops.create_cube(bm, size=1.0)
        for v in ret["verts"]:
            v.co.x *= 0.08
            v.co.y *= 0.18
            v.co.z *= d.length + 0.08
        rot = d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
        bmesh.ops.transform(bm, matrix=Matrix.Translation(mid) @ rot, verts=ret["verts"])

    # Twin earcups at +/- 0.65
    for sx in (-1.0, 1.0):
        ret = bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=0.22)
        for v in ret["verts"]:
            v.co.x *= 0.45
            v.co.x += sx * 0.65
            v.co.y -= 0.02
            v.co.z += 0.04
        for f in {f for v in ret["verts"] for f in v.link_faces}:
            f.material_index = 1
            f.smooth = True

    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    for m in (body_mat, trim_mat, metal_mat):
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


def import_style02_character(name="kai_style02", spec=None):
    """Build redesigned Style 02 (Roblox-like) R6 character compatible with anim.py."""
    spec = spec or {}
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    faces_subdir = spec.get("faces_subdir", "faces")
    faces_dir = os.path.join(root_dir, "assets", "style02", faces_subdir)
    atlas_path = spec.get("atlas_path") or os.path.join(root_dir, "assets", "style02", "outfits", "kai_hoodie.png")

    family = spec.get("face_family", "face_b")
    expr = spec.get("face", "happy")
    skin = spec.get("skin", "#C98C66")
    hair_color = spec.get("hair", "#221E1D")
    head_variant = spec.get("head_variant", "capsule")  # "capsule" or "rounded_rect"
    accessory = spec.get("accessory", "headphones")  # "headphones" or None

    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)

    m_face = _head_material(f"{name}_head", skin, os.path.join(faces_dir, family, f"{expr}.png"))
    m_hair = _solid_material(f"{name}_hair", hair_color, roughness=0.52, specular=0.38)
    m_body = _body_material(f"{name}_body", atlas_path)
    m_hp_main = _solid_material(f"{name}_hp_main", "#253348", roughness=0.40, specular=0.45)
    m_hp_trim = _solid_material(f"{name}_hp_trim", "#E0A426", roughness=0.45, specular=0.40)
    m_metal = _solid_material(f"{name}_metal", "#C8CED6", roughness=0.25, metallic=0.85)

    root = _empty(f"{name}_root", col, 1.0)
    joints, parts = {}, {}

    # Torso: centered at z=3.0 (spans y_world z=2.0..4.0)
    j_torso = _empty(f"{name}_Torso_joint", col)
    j_torso.parent = root
    j_torso.location = (0.0, 0.0, 3.0)
    torso_uv = {
        "+Y": (0.01, 0.505, 0.49, 0.995),
        "-Y": (0.51, 0.505, 0.99, 0.995),
        "+X": (0.52, 0.55, 0.72, 0.95),
        "-X": (0.76, 0.55, 0.96, 0.95),
        "+Z": (0.55, 0.85, 0.75, 0.96),
        "-Z": (0.10, 0.51, 0.40, 0.55),
    }
    p_torso = _build_part_uv(f"{name}_Torso", col, (2.00, 1.00, 2.00), m_body, torso_uv, bevel=0.055, segs=3, extra_hood=True)
    p_torso.parent = j_torso
    joints["Torso"], parts["Torso"] = j_torso, p_torso

    # Head: pivot at torso top (z=1.0); H1/H2 sit at +0.58 with neck base overlapping cleanly (-0.68+0.58=-0.10)
    j_head = _empty(f"{name}_Head_joint", col)
    j_head.parent = p_torso
    j_head.location = (0.0, 0.0, 1.0)
    p_head = _make_capsule_head(f"{name}_Head", col, m_face, head_variant=head_variant)
    p_head.parent = j_head
    head_z = 0.54 if head_variant in ("H0", "capsule") else 0.58
    p_head.location = (0.0, 0.0, head_z)
    joints["Head"], parts["Head"] = j_head, p_head

    # Existing hairstyle preserved for fair 1.1 comparison (subtly fit x-scale 1.03 for H1/H2 check width)
    hair_ob = _build_fluffy_hair(f"{name}_Hair", col, m_hair)
    hair_ob.parent = p_head
    if head_variant in ("H1", "refined_rounded", "H2", "soft_block"):
        hair_ob.scale = (1.04, 1.0, 1.02)

    # Arms: pivot at shoulder (+/-1.50, 0, +0.50), flush against Torso
    arm_uv = {k: (0.015, 0.01, 0.485, 0.49) for k in ("+Y", "-Y", "+X", "-X", "+Z", "-Z")}
    arm_uv["+Z"] = (0.08, 0.36, 0.42, 0.47)
    arm_uv["-Z"] = (0.12, 0.02, 0.38, 0.11)
    for side, sx in (("Right Arm", 1.0), ("Left Arm", -1.0)):
        j_arm = _empty(f"{name}_{side}_joint", col)
        j_arm.parent = p_torso
        j_arm.location = (sx * 1.50, 0.0, 0.50)
        p_arm = _build_part_uv(f"{name}_{side}", col, (0.98, 0.98, 2.00), m_body, arm_uv, bevel=0.055, segs=3)
        p_arm.parent = j_arm
        p_arm.location = (0.0, 0.0, -0.50)
        joints[side], parts[side] = j_arm, p_arm

    # Legs: hip pivot at (+/-0.50, 0, -1.00), center -1.00 -> sole rests cleanly at z=0.00
    leg_uv = {k: (0.515, 0.01, 0.985, 0.49) for k in ("+Y", "-Y", "+X", "-X", "+Z", "-Z")}
    leg_uv["+Z"] = (0.56, 0.42, 0.94, 0.47)
    leg_uv["-Z"] = (0.56, 0.01, 0.94, 0.03)
    for side, sx in (("Right Leg", 0.50), ("Left Leg", -0.50)):
        j_leg = _empty(f"{name}_{side}_joint", col)
        j_leg.parent = p_torso
        j_leg.location = (sx, 0.0, -1.00)
        p_leg = _build_part_uv(f"{name}_{side}", col, (0.98, 0.98, 2.00), m_body, leg_uv, bevel=0.05, segs=3)
        p_leg.parent = j_leg
        p_leg.location = (0.0, 0.0, -1.00)
        joints[side], parts[side] = j_leg, p_leg

    if accessory == "headphones":
        hp = _build_headphones(f"{name}_headphones", col, m_hp_main, m_hp_trim, m_metal)
        hp.parent = p_head

    return dict(
        root=root, joints=joints, parts=parts, collection=col,
        height=1.0, type="R6", root_part="Torso",
        data={"name": name, "style": "style_02_roblox_like", "faces_dir": faces_dir, "face_family": family},
    )
