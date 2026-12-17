"""Shape toolkit for the detailed "hero" designs and their sets: lofted limbs and clothes, swept tubes (hair, staffs,
straps, arches), cloth sheets (capes, scarves, banners), rings and bevelled boxes. Original procedural geometry.

Coordinates are Blender's: z up, +y is the front of a character.
"""
import math

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

from style02_materials import lin


def mat(name, color, rough=0.55, metal=0.0, emit=0.0, spec=0.35, haze=False):
    """A plain smooth-shaded material. Character materials skip the set haze; set materials pass haze=True."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    if not haze:
        m["no_haze"] = True
    rgba = (*lin(color), 1.0)
    m.diffuse_color = rgba
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = rgba
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs[BC_IN("Specular IOR Level")].default_value = spec
    if emit:
        b.inputs[BC_IN("Emission Color")].default_value = rgba
        b.inputs["Emission Strength"].default_value = emit
    return m


def obj(col, name, bm, material, parent=None, smooth=True):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = smooth
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if material:
        me.materials.append(material)
    if smooth and hasattr(me, "use_auto_smooth"):
        me.use_auto_smooth = True
        me.auto_smooth_angle = math.radians(50)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    if parent:
        ob.parent = parent
    return ob


def box(col, name, at, size, material, parent=None, rot=(0, 0, 0), bevel=0.04, taper=1.0, segments=2):
    """Bevelled box; taper narrows the bottom."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if taper != 1.0:
        for v in bm.verts:
            if v.co.z < 0:
                v.co.x *= taper
                v.co.y *= taper
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=segments, profile=0.5, affect="EDGES", clamp_overlap=True)
    m = Matrix.Translation(at) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return obj(col, name, bm, material, parent, smooth=bevel > 0.02)


def ball(col, name, at, radii, material, parent=None, rot=(0, 0, 0), sides=24):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=sides, v_segments=max(8, sides * 2 // 3), radius=1.0)
    bmesh.ops.scale(bm, vec=radii, verts=bm.verts)
    m = Matrix.Translation(at) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return obj(col, name, bm, material, parent)


def loft(col, name, rings, material, parent=None, sides=20, power=2.0, smooth=True):
    """rings: (x, y, z, rx, ry), bottom to top (any order along z). power > 2 squares the cross-section."""
    bm = bmesh.new()
    loops = []
    for (x, y, z, rx, ry) in rings:
        loop = []
        for k in range(sides):
            a = math.tau * (k + 0.5) / sides
            c, s = math.cos(a), math.sin(a)
            e = 2.0 / power
            loop.append(bm.verts.new((x + rx * math.copysign(abs(c) ** e, c), y + ry * math.copysign(abs(s) ** e, s), z)))
        loops.append(loop)
    for a, b in zip(loops, loops[1:]):
        for k in range(sides):
            bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
    bm.faces.new(list(reversed(loops[0])))
    bm.faces.new(loops[-1])
    return obj(col, name, bm, material, parent, smooth)


def tube(col, name, points, radii, material, parent=None, sides=10, flat=1.0):
    """Sweep a circle along `points` (radius per point, or one number). flat squeezes the section (ribbons, locks)."""
    pts = [Vector(p) for p in points]
    if not isinstance(radii, (list, tuple)):
        radii = [radii] * len(pts)
    bm = bmesh.new()
    loops = []
    up = Vector((0.0, 1.0, 0.0))
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        side = t.cross(up)
        if side.length < 1e-4:
            side = t.cross(Vector((1.0, 0.0, 0.0)))
        side.normalize()
        other = side.cross(t).normalized()
        r = max(radii[i], 1e-3)
        loops.append([bm.verts.new(p + side * math.cos(math.tau * k / sides) * r +
                                   other * math.sin(math.tau * k / sides) * r * flat) for k in range(sides)])
    for a, b in zip(loops, loops[1:]):
        for k in range(sides):
            bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
    bm.faces.new(list(reversed(loops[0])))
    bm.faces.new(loops[-1])
    return obj(col, name, bm, material, parent)


def loft_x(col, name, discs, material, parent=None, sides=18):
    """Round cross-sections along x: (x, y, z, radius). For joint discs and ear pods."""
    bm = bmesh.new()
    loops = [[bm.verts.new((x, y + r * math.cos(math.tau * k / sides), z + r * math.sin(math.tau * k / sides))) for k in range(sides)]
             for (x, y, z, r) in discs]
    for a, b in zip(loops, loops[1:]):
        for k in range(sides):
            bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
    bm.faces.new(list(reversed(loops[0])))
    bm.faces.new(loops[-1])
    return obj(col, name, bm, material, parent)


def curve(a, b, c, n=8):
    """Points on a quadratic curve from a to c, pulled toward b."""
    a, b, c = Vector(a), Vector(b), Vector(c)
    return [a * (1 - t) ** 2 + b * 2 * (1 - t) * t + c * t * t for t in (i / n for i in range(n + 1))]


def cubic(a, b, c, d, n=12):
    a, b, c, d = Vector(a), Vector(b), Vector(c), Vector(d)
    return [a * (1 - t) ** 3 + b * 3 * (1 - t) ** 2 * t + c * 3 * (1 - t) * t * t + d * t ** 3 for t in (i / n for i in range(n + 1))]


def sheet(col, name, rows, material, parent=None, thickness=0.03, trim=None, trim_radius=0.028, smooth=True):
    """A cloth surface through a grid of points (rows of equal length). trim: material for a cord along the sides
    and the hem."""
    bm = bmesh.new()
    grid = [[bm.verts.new(p) for p in row] for row in rows]
    for a, b in zip(grid, grid[1:]):
        for k in range(len(a) - 1):
            bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
    ob = obj(col, name, bm, material, parent, smooth)
    if thickness:
        mod = ob.modifiers.new("cloth", "SOLIDIFY")
        mod.thickness, mod.offset = thickness, 0.0
    if trim:
        edge = [r[0] for r in rows] + list(rows[-1][1:-1]) + [r[-1] for r in reversed(rows)]
        tube(col, name + "_trim", edge, trim_radius, trim, parent, sides=6)
    return ob


def ring(col, name, at, radius, thick, material, parent=None, rot=(90, 0, 0), n=20):
    m = Euler([math.radians(a) for a in rot]).to_matrix()
    pts = [Vector(at) + m @ Vector((math.cos(math.tau * i / n) * radius, math.sin(math.tau * i / n) * radius, 0.0)) for i in range(n + 1)]
    return tube(col, name, pts, thick, material, parent, sides=8)


def head_mesh(col, name, material, radii=(0.5, 0.48, 0.56), at=(0, 0, 0), parent=None, chin=0.3, box_power=2.0,
              uv_w=2.0, uv_h=2.0, uv_z=0.0):
    """A head with a face picture projected on its front (for faces drawn by bounce/core/face_state.py)."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=30, radius=1.0)
    rx, ry, rz = radii
    e = 2.0 / box_power
    for v in bm.verts:
        x, y, z = v.co
        x, y, z = (math.copysign(abs(c) ** e, c) for c in (x, y, z))
        narrow = 1.0 - chin * max(0.0, -z - 0.1) ** 1.4 * 1.6
        v.co = Vector((x * rx * narrow, y * ry * narrow ** 0.5, z * rz))
    for f in bm.faces:
        for loop in f.loops:
            p = loop.vert.co
            loop[uv].uv = (0.5 + p.x / uv_w, 0.5 + (p.z - uv_z) / uv_h) if p.y > ry * 0.2 else (-1.0, -1.0)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(at), verts=bm.verts)
    return obj(col, name, bm, material, parent)


def face_mat(name, skin, face_path, rough=0.6, emit=0.0, base_emit=0.08):
    """Skin with the face picture laid over it (and optionally glowing, for robot eyes)."""
    m = mat(name, skin, rough=rough, emit=0.0)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(face_path, check_existing=True)
    tex.extension = "CLIP"
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = (*lin(skin), 1.0)
    nt.links.new(tex.outputs["Alpha"], mix.inputs[0])
    nt.links.new(tex.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    nt.links.new(mix.outputs[2], b.inputs[BC_IN("Emission Color")])
    if emit:                                                             # only the drawn marks glow
        times = nt.nodes.new("ShaderNodeMath")
        times.operation = "MULTIPLY"
        times.inputs[1].default_value = emit
        nt.links.new(tex.outputs["Alpha"], times.inputs[0])
        nt.links.new(times.outputs[0], b.inputs["Emission Strength"])
    else:
        b.inputs["Emission Strength"].default_value = base_emit
    return m


def figure(record, name, col, torso, arms, legs, head):
    """Hand the six parts to the shared rig. arms / legs: (left, right) objects with their origin at the part centre."""
    from cast_rig import assemble
    meshes = {"Torso": torso, "Left Arm": arms[0], "Right Arm": arms[1], "Left Leg": legs[0], "Right Leg": legs[1]}
    return assemble(record, name, col, meshes, head)


def anchor(col, name):
    """An invisible carrier for a part made of many pieces."""
    bm = bmesh.new()
    return obj(col, name, bm, None, smooth=False)


def load(cast_id):
    import json
    import styles
    path = styles.find_record(cast_id)
    if path is None:
        raise ValueError("no identity record for %r" % cast_id)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def begin(cast_id, name, face_path):
    """(record, name, new collection) for a builder's import_cast."""
    from cast_rig import new_collection
    if face_path is None:
        raise ValueError("import_cast needs a composed face PNG (bounce/core/face_state.py)")
    name = name or cast_id
    return load(cast_id), name, new_collection(name)


def inward(side):
    """For an arm: +1 or -1, the x direction toward the torso."""
    return -1.0 if side == "Right" else 1.0


# ------------------------------------------------------------------ wardrobe shared by the storybook designs

def cape(col, name, parent, outer, trim, top_z=0.95, bottom_z=-2.6, top_w=0.95, bottom_w=1.95, back=-0.66, rows=11, cols=25):
    """A cloak hanging behind the shoulders, side edges curling forward, with folds and a corded edge."""
    grid = []
    for r in range(rows):
        v = r / (rows - 1)
        width = top_w + (bottom_w - top_w) * v ** 0.9
        y0 = back - 0.55 * v
        line = []
        for k in range(cols):
            u = k / (cols - 1) * 2 - 1
            y = y0 + abs(u) ** 2.2 * (0.56 - 0.12 * v) + 0.15 * math.sin(u * 10.0 + 1.0) * v
            hem = 0.0 if r < rows - 1 else 0.22 * math.sin(u * 7.0) + 0.30 * (1.0 - abs(u))
            line.append((u * width, y, top_z + (bottom_z - top_z) * v - hem))
        grid.append(line)
    return sheet(col, name, grid, outer, parent, thickness=0.045, trim=trim, trim_radius=0.032)


def panel(col, name, parent, at_top, width_top, width_bottom, length, material, trim, lean=(0.0, 0.0), point=0.3, rows=7):
    """One pointed skirt or tabard panel hanging from at_top; lean = (x, y) drift at the bottom."""
    x0, y0, z0 = at_top
    grid = []
    for r in range(rows):
        v = r / (rows - 1)
        w = (width_top + (width_bottom - width_top) * v) / 2
        line = []
        for k in range(5):
            u = k / 2 - 1
            drop = point * (1 - abs(u)) if r == rows - 1 else 0.0
            line.append((x0 + lean[0] * v + u * w, y0 + lean[1] * v + 0.035 * math.sin(k * 2.6) * v, z0 - length * v - drop))
        grid.append(line)
    return sheet(col, name, grid, material, parent, thickness=0.03, trim=trim, trim_radius=0.022)


def hand(col, name, limb, inner, material, z, fingers=None):
    """A palm with four fingers and a thumb; fingers: another material for bare finger tips."""
    ball(col, name + "_palm", (0, 0.0, z), (0.14, 0.115, 0.17), material, limb)
    for i in range(4):
        x = -0.09 + i * 0.06
        tube(col, name + "_finger", [(x, 0.05, z - 0.10), (x, 0.075, z - 0.22), (x, 0.045, z - 0.29)], [0.034, 0.030, 0.024], fingers or material, limb, sides=7)
    tube(col, name + "_thumb", [(0.09 * inner, 0.03, z + 0.04), (0.17 * inner, 0.09, z - 0.05), (0.14 * inner, 0.12, z - 0.15)], [0.048, 0.038, 0.027], material, limb, sides=7)


def puffed_upper(col, name, side, sleeve, fold):
    """Shoulder to elbow: a soft sleeve with a small puff at the shoulder. Origin at the shoulder joint."""
    arm = loft(col, "%s_%s Upper" % (name, side), [(0, 0, -0.98, 0.17, 0.175), (0, 0, -0.60, 0.19, 0.20), (0, 0, -0.26, 0.235, 0.245),
                                                    (0, 0, 0.02, 0.19, 0.21), (0, 0, 0.12, 0.10, 0.13)], sleeve, sides=22)
    ball(col, name + "_shoulder", (0, 0, -0.02), (0.20, 0.22, 0.19), sleeve, arm)
    for i in range(5):                                                   # gathers
        a = math.tau * i / 5 + 0.4
        tube(col, name + "_fold", [(math.cos(a) * 0.17, math.sin(a) * 0.18, -0.05), (math.cos(a) * 0.235, math.sin(a) * 0.245, -0.30),
                                   (math.cos(a) * 0.175, math.sin(a) * 0.185, -0.70)], 0.013, fold, arm, sides=6)
    return arm


def puffed_fore(col, name, side, sleeve, cuff, lower, trim, button, length=1.08):
    """Elbow to cuff: the sleeve balloons, gathers into a buttoned cuff; the bare or gloved wrist follows."""
    arm = loft(col, "%s_%s Fore" % (name, side), [(0, 0, -0.60, 0.13, 0.135), (0, 0, -0.44, 0.205, 0.215), (0, 0, -0.18, 0.21, 0.22),
                                                   (0, 0, 0.02, 0.165, 0.17)], sleeve, sides=22)
    ball(col, name + "_elbow", (0, 0, 0), (0.18, 0.19, 0.18), sleeve, arm)
    loft(col, name + "_cuff", [(0, 0, -0.76, 0.125, 0.135), (0, 0, -0.57, 0.145, 0.155)], cuff, arm, sides=18)
    ring(col, name + "_cufftrim", (0, 0, -0.75), 0.13, 0.016, trim, arm, rot=(0, 0, 0))
    for z in (-0.71, -0.63):
        ball(col, name + "_button", (0, 0.155, z), (0.024, 0.02, 0.024), button, arm, sides=10)
    loft(col, name + "_wrist", [(0, 0.0, -(length - 0.16), 0.085, 0.09), (0, 0.0, -0.73, 0.11, 0.115)], lower, arm, sides=14)
    return arm


def boot_shin(col, name, side, sx, trouser, leather, dark, metal, length, heel=True, lace=True):
    """Knee to sole: a short trouser cuff, then a tall boot with fold-over top, straps, buckles and a pointed foot."""
    z0 = -length                                                         # the sole
    leg = loft(col, "%s_%s Shin" % (name, side), [(0, 0, -0.52, 0.17, 0.18), (0, 0, -0.30, 0.22, 0.23), (0, 0, 0.02, 0.19, 0.20)], trouser, sides=22)
    ball(col, name + "_knee", (0, 0, 0), (0.205, 0.215, 0.20), trouser, leg)
    loft(col, name + "_shaft", [(0, 0.0, z0 + 0.16, 0.115, 0.13), (0, -0.02, z0 + 0.46, 0.15, 0.175), (0, 0, z0 + 1.00, 0.19, 0.20)], leather, leg, sides=20)
    loft(col, name + "_fold", [(0, 0, z0 + 0.78, 0.235, 0.245), (0, 0, z0 + 0.93, 0.22, 0.23), (0, 0, z0 + 1.06, 0.20, 0.21)], leather, leg, sides=20)
    ring(col, name + "_foldedge", (0, 0, z0 + 0.79), 0.235, 0.018, dark, leg, rot=(0, 0, 0))
    for h, r in ((0.56, 0.17), (0.26, 0.135)):
        ring(col, name + "_strap", (0, -0.01, z0 + h), r, 0.024, dark, leg, rot=(0, 0, 0))
        box(col, name + "_buckle", (sx * r, 0.05, z0 + h), (0.05, 0.09, 0.08), metal, leg, bevel=0.012)
    if lace:
        zs = [z0 + 0.72 - i * 0.075 for i in range(6)]
        for a, b in zip(zs, zs[1:]):
            for s in (-1, 1):
                tube(col, name + "_lace", [(s * 0.055, 0.182, a), (-s * 0.055, 0.182, b)], 0.009, dark, leg, sides=6)
    ball(col, name + "_ankle", (0, 0.01, z0 + 0.19), (0.13, 0.17, 0.12), leather, leg)
    loft(col, name + "_toe", [(0, 0.20, z0 + 0.035, 0.12, 0.27), (0, 0.20, z0 + 0.09, 0.13, 0.28), (0, 0.09, z0 + 0.18, 0.10, 0.16)], leather, leg, sides=20)
    box(col, name + "_sole", (0, 0.20, z0 + 0.022), (0.25, 0.54, 0.044), dark, leg, bevel=0.015)
    if heel:
        box(col, name + "_heel", (0, -0.12, z0 + 0.09), (0.11, 0.11, 0.18), dark, leg, bevel=0.02, taper=0.65)
    else:
        box(col, name + "_heel", (0, -0.07, z0 + 0.06), (0.24, 0.22, 0.12), dark, leg, bevel=0.02)
    return leg


def braid(col, name, parent, path, radius_top, radius_bottom, material, ribbon):
    """A plait: overlapping knots alternating side to side along `path`, tied with ribbons."""
    pts = [Vector(p) for p in path]
    steps = 15
    for i in range(steps):
        t = i / (steps - 1) * (len(pts) - 1)
        k = min(int(t), len(pts) - 2)
        p = pts[k].lerp(pts[k + 1], t - k)
        r = radius_top + (radius_bottom - radius_top) * i / (steps - 1)
        side = 1 if i % 2 else -1
        ball(col, name + "_knot", (p.x + side * r * 0.38, p.y, p.z), (r, r * 0.85, r * 0.8), material, parent, rot=(0, side * 34, 0), sides=14)
    end = pts[-1]
    tube(col, name + "_tassel", [end, end + Vector((0.05, 0, -0.30)), end + Vector((0.14, 0.02, -0.52))], [radius_bottom, radius_bottom * 0.9, 0.02], material, parent)
    for at, r in ((pts[len(pts) // 2], (radius_top + radius_bottom) * 0.55), (end, radius_bottom * 1.15)):
        ring(col, name + "_tie", at, r, 0.045, ribbon, parent, rot=(0, 0, 0))
        for s in (-1, 1):
            tube(col, name + "_ribbon", [at, at + Vector((s * 0.25, 0.10, -0.08)), at + Vector((s * 0.34, 0.08, -0.42))], [0.07, 0.06, 0.015], ribbon, parent, flat=0.25)
