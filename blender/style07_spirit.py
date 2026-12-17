"""Style 07 Spirit-kin: original anime-style people who are not quite human (fox ears and tail, oni horns, cat ears),
with flat cel shading, ink outlines and big glassy eyes. Original procedural geometry; no existing character is copied.

Rig: the shared R6 six-part rig (see CHARACTERS.md): limb boxes 1 x 2 x 1 studs, no bending elbows or knees; the
elbow (sleeve band), hand, knee band and boot are part of the shape, and all movement comes from the shared engine.

Record (assets/style07/cast/<id>.json): kin fox|oni|cat, skin.color, hair {color, tip}, outfit {jacket, trim, sash,
pants, boots}, signature (the glow of the markings), face.traits {"anime": {"iris": "#..."}}.
"""
import json
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import styles
from cast_rig import assemble, new_collection
from style02_materials import lin, shade

INK = "#1a1018"


def _record(cast_id):
    path = styles.find_record(cast_id)
    if path is None:
        raise ValueError("no identity record for %r" % cast_id)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _toon(name, color, image=None, glow=0.0, soft=False):
    """Cel shading: the light is read, snapped to three flat steps, and multiplies one flat colour."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m["no_haze"] = True
    m.diffuse_color = (*lin(color), 1.0)
    nt = m.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new
    out = N("ShaderNodeOutputMaterial")
    base = N("ShaderNodeRGB")
    base.outputs[0].default_value = (*lin(color), 1.0)
    colour = base.outputs[0]
    if image:
        tex = N("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(image, check_existing=True)
        tex.extension = "CLIP"
        over = N("ShaderNodeMix")
        over.data_type = "RGBA"
        L(tex.outputs["Alpha"], over.inputs[0])
        L(colour, over.inputs[6])
        L(tex.outputs["Color"], over.inputs[7])
        colour = over.outputs[2]
    diffuse = N("ShaderNodeBsdfDiffuse")
    diffuse.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    to_rgb = N("ShaderNodeShaderToRGB")
    L(diffuse.outputs[0], to_rgb.inputs[0])
    bw = N("ShaderNodeRGBToBW")
    L(to_rgb.outputs[0], bw.inputs[0])
    ramp = N("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.0, (0.34, 0.30, 0.52, 1.0)          # shadow leans violet, anime style
    els[1].position, els[1].color = 0.22, (0.66, 0.62, 0.78, 1.0)
    top = els.new(0.55)
    top.color = (1.0, 0.98, 0.96, 1.0)
    if soft:                                                             # faces: anime keeps them almost flat
        els[0].color, els[1].color = (0.80, 0.74, 0.86, 1.0), (0.93, 0.89, 0.93, 1.0)
        els[1].position, top.position = 0.12, 0.34
    L(bw.outputs[0], ramp.inputs[0])
    mul = N("ShaderNodeMix")
    mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
    mul.inputs[0].default_value = 0.0 if glow else 1.0
    L(colour, mul.inputs[6])
    L(ramp.outputs[0], mul.inputs[7])
    emit = N("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = glow or 1.0
    L(mul.outputs[2], emit.inputs["Color"])
    L(emit.outputs[0], out.inputs["Surface"])
    return m


def _ink(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m["no_haze"] = True
    nt = m.node_tree
    nt.nodes.clear()
    out, emit = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (*lin(INK), 1.0)
    nt.links.new(emit.outputs[0], out.inputs["Surface"])
    m.use_backface_culling = True
    if hasattr(m, "shadow_method"):
        m.shadow_method = "NONE"
    return m


class _Kit:
    """Mesh pieces that all get the same ink outline."""

    def __init__(self, col, ink):
        self.col, self.ink = col, ink

    def obj(self, name, bm, mat, parent=None, outline=0.032):
        for f in bm.faces:
            f.smooth = True
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mat)
        ob = bpy.data.objects.new(name, me)
        self.col.objects.link(ob)
        if parent:
            ob.parent = parent
        if outline:                                   # inverted hull: a slightly bigger black shell, seen from inside
            me.materials.append(self.ink)
            mod = ob.modifiers.new("ink", "SOLIDIFY")
            mod.thickness, mod.offset, mod.use_flip_normals, mod.use_rim = outline, 1.0, True, False
            mod.material_offset = 1
        return ob

    def pill(self, name, size, mat, round_, at=(0, 0, 0), taper=1.0, parent=None, outline=0.032):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=size, verts=bm.verts)
        if taper != 1.0:
            for v in bm.verts:
                if v.co.z < 0:
                    v.co.x *= taper
                    v.co.y *= taper
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=round_, segments=6, profile=0.5, affect="EDGES", clamp_overlap=True)
        bmesh.ops.transform(bm, matrix=Matrix.Translation(at), verts=bm.verts)
        return self.obj(name, bm, mat, parent, outline)

    def ball(self, name, radii, mat, at=(0, 0, 0), parent=None, outline=0.032):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=18, radius=1.0)
        bmesh.ops.scale(bm, vec=radii, verts=bm.verts)
        bmesh.ops.transform(bm, matrix=Matrix.Translation(at), verts=bm.verts)
        return self.obj(name, bm, mat, parent, outline)

    def spike(self, name, base, tip, radius, mat, parent=None, flat=1.0, end=0.0, outline=0.03):
        """A cone from `base` to `tip` (locks of hair, ears, horns, sleeve flares)."""
        base, tip = Vector(base), Vector(tip)
        axis = tip - base
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=14, radius1=radius, radius2=end, depth=axis.length)
        bmesh.ops.scale(bm, vec=(1.0, flat, 1.0), verts=bm.verts)
        turn = Vector((0, 0, 1)).rotation_difference(axis.normalized()).to_matrix().to_4x4()
        bmesh.ops.transform(bm, matrix=Matrix.Translation(base + axis / 2) @ turn, verts=bm.verts)
        return self.obj(name, bm, mat, parent, outline)


def _head(kit, name, rec, face_path):
    skin = rec["skin"]["color"]
    face = _toon(name + "_face", skin, image=face_path, soft=True)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=28, radius=1.0)
    for v in bm.verts:                                                   # round skull, soft cheeks, small chin
        x, y, z = v.co
        narrow = 1.0 - 0.34 * max(0.0, -z - 0.15) ** 1.3 * 2.0
        v.co = Vector((x * 0.76 * narrow, y * 0.68 * (narrow ** 0.5), z * 0.70 + (0.04 if z < -0.6 else 0.0)))
    bm.normal_update()
    for f in bm.faces:
        for loop in f.loops:
            p = loop.vert.co
            loop[uv].uv = (0.5 + p.x / 2.35, 0.50 + (p.z + 0.05) / 2.20) if p.y > 0.15 else (-1.0, -1.0)
    head = kit.obj(name + "_Head", bm, face, outline=0.036)

    hair = _toon(name + "_hair", rec["hair"]["color"])
    tip = _toon(name + "_hairtip", rec["hair"]["tip"])
    kit.ball(name + "_crown", (0.82, 0.74, 0.56), hair, at=(0.0, -0.08, 0.30), parent=head)
    kit.ball(name + "_back", (0.78, 0.46, 0.70), hair, at=(0.0, -0.36, -0.02), parent=head)
    locks = (((-0.36, 0.22, 0.56), (-0.42, 0.80, 0.14), 0.20), ((-0.14, 0.26, 0.62), (-0.24, 0.82, 0.22), 0.22),
             ((0.10, 0.26, 0.62), (0.03, 0.83, 0.26), 0.21), ((0.32, 0.22, 0.56), (0.46, 0.79, 0.12), 0.20),
             ((-0.68, 0.20, 0.34), (-0.80, 0.34, -0.55), 0.20), ((0.68, 0.20, 0.34), (0.80, 0.34, -0.55), 0.20),
             ((-0.62, -0.34, 0.14), (-0.86, -0.48, -0.55), 0.24), ((0.62, -0.34, 0.14), (0.86, -0.48, -0.55), 0.24),
             ((0.02, -0.02, 0.78), (0.20, -0.10, 1.12), 0.12))
    for i, (a, b, r) in enumerate(locks):
        kit.spike("%s_lock%d" % (name, i), a, b, r, tip if i in (4, 5) else hair, parent=head, flat=0.55)

    kin = rec["kin"]
    if kin in ("fox", "cat"):                                            # big animal ears on top of the hair
        h, spread, r = (0.74, 0.52, 0.34) if kin == "fox" else (0.50, 0.50, 0.30)
        inner = _toon(name + "_earpink", "#FFB7A8")
        for s in (-1, 1):
            base = (s * spread * 0.95, -0.06, 0.62)
            point = (s * (spread + 0.26), -0.10, 0.66 + h)
            kit.spike(name + "_ear%d" % s, base, point, r, hair, parent=head, flat=0.5)
            kit.spike(name + "_earin%d" % s, (base[0] + s * 0.03, 0.07, base[2] + 0.06), (point[0] - s * 0.06, 0.02, point[2] - 0.16),
                      r * 0.55, inner, parent=head, flat=0.3, outline=0)
    if kin == "oni":                                                     # two curved horns and pointed ears
        horn = _toon(name + "_horn", rec["signature"])
        for s in (-1, 1):
            a, b, c = Vector((s * 0.34, 0.30, 0.66)), Vector((s * 0.46, 0.36, 1.02)), Vector((s * 0.40, 0.40, 1.34))
            kit.spike(name + "_horn%da" % s, a, b, 0.15, horn, parent=head, end=0.09)
            kit.spike(name + "_horn%db" % s, b, c, 0.09, horn, parent=head)
            skinm = _toon(name + "_ear%d" % s, skin)
            kit.spike(name + "_point%d" % s, (s * 0.70, 0.02, -0.06), (s * 1.10, -0.10, 0.16), 0.15, skinm, parent=head, flat=0.5)
    return head


def import_cast(cast_id, name=None, face_path=None):
    rec = _record(cast_id)
    name = name or cast_id
    if face_path is None:
        raise ValueError("import_cast needs a composed face PNG (bounce/core/face_state.py)")
    col = new_collection(name)
    kit = _Kit(col, _ink(name + "_ink"))
    o, sig, skin_hex = rec["outfit"], rec["signature"], rec["skin"]["color"]
    skin = _toon(name + "_skin", skin_hex)
    jacket = _toon(name + "_jacket", o["jacket"])
    trim = _toon(name + "_trim", o["trim"])
    sash = _toon(name + "_sash", o["sash"])
    pants = _toon(name + "_pants", o["pants"])
    boots = _toon(name + "_boots", o["boots"])
    mark = _toon(name + "_mark", sig, glow=1.6)

    torso = kit.pill(name + "_Torso", (1.96, 0.94, 2.02), jacket, 0.30, taper=0.74)
    kit.pill(name + "_hips", (1.62, 0.90, 0.46), pants, 0.17, at=(0.0, 0.0, -0.86), parent=torso)
    kit.pill(name + "_sash", (1.62, 1.02, 0.30), sash, 0.10, at=(0.0, 0.0, -0.56), parent=torso)
    kit.pill(name + "_knot", (0.34, 0.20, 0.62), sash, 0.08, at=(0.42, 0.50, -0.78), parent=torso)
    for s in (-1, 1):                                                    # crossed collar
        kit.spike(name + "_collar%d" % s, (s * 0.62, 0.45, 0.98), (-s * 0.16, 0.50, 0.02), 0.16, trim, parent=torso, flat=0.35)
    kit.pill(name + "_mark", (0.10, 0.06, 0.34), mark, 0.02, at=(-0.45, 0.49, 0.24), parent=torso, outline=0)
    if rec["kin"] in ("fox", "cat"):                                     # tail, rooted at the back of the sash
        fur = _toon(name + "_fur", rec["hair"]["color"])
        end = _toon(name + "_furtip", rec["hair"]["tip"])
        fluffy = rec["kin"] == "fox"
        path = [(0.0, -0.55, -0.70), (0.30, -0.95, -0.78), (0.72, -1.18, -0.56), (1.10, -1.22, -0.14), (1.36, -1.14, 0.34),
                (1.46, -1.04, 0.80)]
        for i, p in enumerate(path):
            r = ((0.22, 0.32, 0.42, 0.46, 0.40, 0.26) if fluffy else (0.16, 0.17, 0.17, 0.17, 0.17, 0.18))[i]
            kit.ball("%s_tail%d" % (name, i), (r, r, r), end if i >= len(path) - 2 else fur, at=p, parent=torso, outline=0.026)

    meshes = {"Torso": torso}
    for part in ("Left Arm", "Right Arm"):
        n = "%s_%s" % (name, part)
        inner = -1.0 if part.startswith("Right") else 1.0
        arm = kit.pill(n, (0.90, 0.72, 0.98), jacket, 0.30, at=(0.08 * inner, 0.0, 0.50), taper=0.76)
        kit.ball(n + "_shoulder", (0.30, 0.34, 0.30), jacket, at=(0.46 * inner, 0.0, 0.50), parent=arm)   # on the pivot
        kit.pill(n + "_elbow", (0.72, 0.70, 0.16), trim, 0.06, at=(0.0, 0.0, 0.02), parent=arm)
        kit.spike(n + "_sleeve", (0.0, 0.0, -0.66), (0.0, 0.0, 0.02), 0.50, jacket, parent=arm, end=0.28)   # wide cuff
        kit.pill(n + "_cuff", (0.90, 0.90, 0.10), trim, 0.04, at=(0.0, 0.0, -0.66), parent=arm)
        kit.ball(n + "_hand", (0.24, 0.21, 0.28), skin, at=(0.0, 0.0, -0.84), parent=arm)
        kit.ball(n + "_thumb", (0.09, 0.09, 0.15), skin, at=(0.20 * inner, 0.14, -0.79), parent=arm, outline=0.02)
        meshes[part] = arm
    for part in ("Left Leg", "Right Leg"):
        n = "%s_%s" % (name, part)
        leg = kit.pill(n, (0.82, 0.80, 0.98), pants, 0.28, at=(0.0, 0.0, 0.50), taper=0.84)
        kit.pill(n + "_knee", (0.74, 0.74, 0.20), trim, 0.08, at=(0.0, 0.0, 0.02), parent=leg)
        kit.pill(n + "_shin", (0.66, 0.66, 0.50), skin, 0.24, at=(0.0, 0.0, -0.24), taper=0.92, parent=leg)
        kit.spike(n + "_boot", (0.0, 0.0, -0.78), (0.0, 0.0, -0.36), 0.40, boots, parent=leg, end=0.47)
        kit.pill(n + "_foot", (0.80, 1.14, 0.30), boots, 0.14, at=(0.0, 0.14, -0.84), parent=leg)
        kit.pill(n + "_sole", (0.84, 1.18, 0.09), trim, 0.04, at=(0.0, 0.14, -0.955), parent=leg, outline=0.02)
        meshes[part] = leg
    head = _head(kit, name, rec, face_path)
    return assemble(rec, name, col, meshes, head)
