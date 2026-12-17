"""Wrap a painted panorama (tools/paint_backdrops.py) round a set, as pure light: no shading, no haze, no shadow."""
import math
import os

import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ELEV_LO, ELEV_HI = -16.0, 44.0          # must match tools/paint_backdrops.py


def add(name, radius=150.0, eye=4.0, turn=180.0, strength=0.97, floor=None):
    """name: a picture in assets/textures/backdrops. turn: degrees of the picture that sit straight behind the stage
    (the camera looks toward -y). floor: colour of a cloud deck far below, for shots that look down past the edge."""
    img = bpy.data.images.load(os.path.join(ROOT, "assets", "textures", "backdrops", name + ".png"), check_existing=True)
    m = bpy.data.materials.new("backdrop_" + name)
    m.use_nodes = True
    m["no_haze"] = True
    nt = m.node_tree
    nt.nodes.clear()
    out, em, tex = (nt.nodes.new(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeEmission", "ShaderNodeTexImage"))
    tex.image = img
    tex.extension = "REPEAT"
    em.inputs["Strength"].default_value = strength
    nt.links.new(tex.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    around, up = 96, 24
    verts, faces, uvs = [], [], []
    for j in range(up + 1):
        elev = ELEV_LO + (ELEV_HI - ELEV_LO) * j / up
        z = eye + radius * math.tan(math.radians(elev))
        for i in range(around + 1):
            a = math.tau * i / around                    # 0 = straight behind the stage, growing to picture right
            verts.append((-radius * math.sin(a), -radius * math.cos(a), z))
    for j in range(up):
        for i in range(around):
            a, b = j * (around + 1) + i, (j + 1) * (around + 1) + i
            faces.append((a, a + 1, b + 1, b))
            lo, hi = 0.003 + 0.994 * j / up, 0.003 + 0.994 * (j + 1) / up    # off the edges: no wrap-round line
            uvs += [(turn / 360 + i / around, lo), (turn / 360 + (i + 1) / around, lo),
                    (turn / 360 + (i + 1) / around, hi), (turn / 360 + i / around, hi)]
    me = bpy.data.meshes.new("backdrop")
    me.from_pydata(verts, [], faces)
    layer = me.uv_layers.new(name="UVMap")
    for loop, uv in zip(layer.data, uvs):
        loop.uv = uv
    me.materials.append(m)
    ob = bpy.data.objects.new("backdrop", me)
    bpy.context.scene.collection.objects.link(ob)
    if hasattr(m, "shadow_method"):                  # the screen must not shade the stage
        m.shadow_method = "NONE"
    top = eye + radius * math.tan(math.radians(ELEV_HI))     # close the sky above, for shots that look straight up
    w, h = img.size
    row = img.pixels[(h - 2) * w * 4:(h - 1) * w * 4]        # Blender stores pictures bottom row first
    colour = [sum(row[c::4]) / w for c in range(3)]
    cm = bpy.data.materials.new("backdrop_cap_" + name)
    cm.use_nodes = True
    cm["no_haze"] = True
    if hasattr(cm, "shadow_method"):
        cm.shadow_method = "NONE"
    ct = cm.node_tree
    ct.nodes.clear()
    co, ce = ct.nodes.new("ShaderNodeOutputMaterial"), ct.nodes.new("ShaderNodeEmission")
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in colour]
    ce.inputs["Color"].default_value = (lin[0], lin[1], lin[2], 1.0)
    ce.inputs["Strength"].default_value = strength
    ct.links.new(ce.outputs[0], co.inputs["Surface"])
    cv = [(-radius * math.sin(math.tau * i / around), -radius * math.cos(math.tau * i / around), top) for i in range(around)]
    cv.append((0.0, 0.0, top + radius * 0.35))
    cme = bpy.data.meshes.new("backdrop_cap")
    cme.from_pydata(cv, [], [(i, (i + 1) % around, around) for i in range(around)])
    cme.materials.append(cm)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("backdrop_cap", cme))
    if floor:
        import sets
        fm = sets.emit_mat("backdrop_floor_" + name, floor, 1.0)
        if hasattr(fm, "shadow_method"):
            fm.shadow_method = "NONE"
        z = eye + radius * math.tan(math.radians(ELEV_LO)) + 0.5
        ring = [(radius * math.cos(math.tau * i / 64), radius * math.sin(math.tau * i / 64), z) for i in range(64)]
        fme = bpy.data.meshes.new("backdrop_floor")
        fme.from_pydata(ring, [], [list(range(64))])
        fme.materials.append(fm)
        bpy.context.scene.collection.objects.link(bpy.data.objects.new("backdrop_floor", fme))
    return ob
