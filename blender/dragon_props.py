"""Original Style 02 dragon-world props (sculpted crimson dragon scale & jagged restraint collar). Local +Y is front, Z=0 is bottom contact."""
import math
import bpy
import bmesh
from style02_materials import token_mat
import sets


def _mat(name, family, color, emit=0.0, rough=None, metallic=None, scale_bump=0.0):
    full = f"Dragon/{name}/{color}/{emit}"
    m = bpy.data.materials.get(full)
    if m:
        return m
    m = token_mat(full, family, color)
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    if rough is not None:
        bsdf.inputs["Roughness"].default_value = rough
    if metallic is not None and "Metallic" in bsdf.inputs:
        bsdf.inputs["Metallic"].default_value = metallic
    if emit > 0:
        if "Emission" in bsdf.inputs:
            bsdf.inputs["Emission"].default_value = (*bsdf.inputs["Base Color"].default_value[:3], 1.0)
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*bsdf.inputs["Base Color"].default_value[:3], 1.0)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emit
    elif scale_bump > 0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.inputs["Scale"].default_value = 26.0
        bn = nt.nodes.new("ShaderNodeBump")
        bn.inputs["Strength"].default_value = scale_bump
        bn.inputs["Distance"].default_value = 0.04
        bn.invert = True
        nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
        nt.links.new(vor.outputs["Distance"], bn.inputs["Height"])
        nt.links.new(bn.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def _box(name, loc, size, mat, rot=(0, 0, 0), bevel=0.02):
    ob = sets.box(name, loc, size, mat, bevel=min(bevel, min(size) * 0.4))
    ob.rotation_euler = tuple(math.radians(a) for a in rot)
    return ob


def _group(name, parts):
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    for ob in parts:
        ob.parent = root
    return root


def _sculpted_scale_plate(name, width, height, depth, mat):
    """Curved pointed teardrop dragon scale blade via bmesh (rounded shoulder -> tapered spear point)."""
    bm = bmesh.new()
    # Cross-section profile from z=0 (pointed apex) -> z=height (rounded notched root)
    tiers = [
        (0.02 * height, 0.03 * width, 0.25 * depth),
        (0.24 * height, 0.28 * width, 0.55 * depth),
        (0.55 * height, 0.48 * width, 0.85 * depth),
        (0.82 * height, 0.45 * width, 0.72 * depth),
        (1.00 * height, 0.24 * width, 0.38 * depth),
    ]
    rings = []
    for z, w, d in tiers:
        curve_y = 0.05 * math.sin(math.pi * z / height)
        pts = [
            bm.verts.new((-w, curve_y, z)),
            bm.verts.new((0.0, curve_y + d * 0.75, z)),     # sharp front median ridge
            bm.verts.new((w, curve_y, z)),
            bm.verts.new((0.0, curve_y - d * 0.45, z)),     # curved back cradle
        ]
        rings.append(pts)
    for r0, r1 in zip(rings, rings[1:]):
        for j in range(4):
            jn = (j + 1) % 4
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_mesh")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob


def dragon_scale():
    """Sculpted curved crimson-and-obsidian dragon scale with bronze/gold median ridge and magma veins (Z=0 base)."""
    crimson = _mat("ScaleCrimson", "ceramic", "#DC2626", rough=0.28, metallic=0.22, scale_bump=0.20)
    deep_red = _mat("ScaleDeep", "ceramic", "#991B1B", rough=0.32, metallic=0.25, scale_bump=0.18)
    obsidian = _mat("ScaleObsidian", "painted_metal", "#334155", rough=0.38, metallic=0.35)
    gold = _mat("ScaleGold", "ceramic", "#FBBF24", rough=0.28, metallic=0.35)
    ember = _mat("ScaleEmber", "plastic", "#F97316", emit=2.0)
    rim = _sculpted_scale_plate("ScaleOuterRim", 0.68, 0.94, 0.14, obsidian)
    rim.location = (0, -0.055, 0)
    crest = _sculpted_scale_plate("ScaleCrestLayer", 0.42, 0.66, 0.16, deep_red)
    crest.location = (0, 0.035, 0.08)
    parts = [
        rim,
        _sculpted_scale_plate("ScaleCrimsonMain", 0.64, 0.90, 0.16, crimson),
        crest,
        _box("ScaleKeelRidge", (0, 0.145, 0.48), (0.048, 0.06, 0.66), gold, bevel=0.01),
        _box("ScaleRootClamp", (0, 0.01, 0.85), (0.28, 0.10, 0.09), obsidian, bevel=0.02),
        _box("ScaleEmberL", (-0.11, 0.09, 0.44), (0.02, 0.04, 0.34), ember, rot=(0, 24, 0), bevel=0.005),
        _box("ScaleEmberR", (0.11, 0.09, 0.44), (0.02, 0.04, 0.34), ember, rot=(0, -24, 0), bevel=0.005),
    ]
    return _group("DragonScale", parts)


def dragon_collar(broken=False):
    """Heavy riveted iron restraint collar with glowing red containment runes (Z=0 base)."""
    iron = _mat("CollarIron", "brushed_metal", "#252D3B", rough=0.34, metallic=0.75)
    steel = _mat("CollarSteel", "brushed_metal", "#94A3B8", rough=0.28, metallic=0.82)
    rune = _mat("CollarRune", "plastic", "#EF4444", emit=2.4 if broken else 4.2)
    parts = []
    segs = 8
    radius = 1.25
    split = 0.62 if broken else 0.0
    for i in range(segs):
        ang = 2 * math.pi * i / segs
        side = -1 if math.cos(ang) < 0 else 1
        cx = radius * math.cos(ang) + side * split
        cy = radius * math.sin(ang) + (0.28 if broken and i % 2 else 0.0)
        tilt = (16 * side, -14, math.degrees(ang)) if broken else (0, 0, math.degrees(ang))
        parts.append(_box(f"CollarSeg_{i}", (cx, cy, 0.48), (0.50, 0.92, 0.74), iron, rot=tilt, bevel=0.06))
        parts.append(_box(f"CollarFlange_{i}", (cx * 1.12, cy * 1.12, 0.50), (0.14, 0.24, 0.40), steel, rot=tilt, bevel=0.02))
        if i % 2 == 0:
            parts.append(_box(f"CollarRune_{i}", (cx * 1.09, cy * 1.09, 0.48), (0.10, 0.38, 0.20), rune, rot=tilt, bevel=0.01))
    if not broken:
        parts.append(_box("CollarLock", (0, radius + 0.18, 0.50), (0.85, 0.36, 0.88), steel, bevel=0.04))
        parts.append(_box("CollarLockCore", (0, radius + 0.32, 0.50), (0.36, 0.16, 0.38), rune, bevel=0.02))
    else:
        # Scattered broken shackle shards
        parts.append(_box("CollarShardL", (-1.1, 0.9, 0.35), (0.42, 0.24, 0.36), steel, rot=(25, -18, 35), bevel=0.02))
        parts.append(_box("CollarShardR", (1.2, -0.7, 0.42), (0.38, 0.28, 0.32), steel, rot=(-22, 16, -28), bevel=0.02))
    return _group("DragonCollarBroken" if broken else "DragonCollar", parts)
