"""Original Style 02 dragon-world props (scale, restraint collar). Local +Y is front, Z=0 is bottom contact."""
import math
import bpy
from style02_materials import token_mat
import sets


def _mat(name, family, color, emit=0.0):
    full = f"Dragon/{family}/{color}/{emit}"
    m = bpy.data.materials.get(full)
    if m:
        return m
    m = token_mat(full, family, color)
    if emit > 0:
        bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        if "Emission" in bsdf.inputs:
            bsdf.inputs["Emission"].default_value = (*bsdf.inputs["Base Color"].default_value[:3], 1.0)
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*bsdf.inputs["Base Color"].default_value[:3], 1.0)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emit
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


def dragon_scale():
    """Sharp kite-shaped crimson dragon scale with obsidian core, slim gold spine, and subtle magma fissures."""
    crimson = _mat("ScaleCrimson", "ceramic", "#B91C1C")
    deep = _mat("ScaleDeep", "ceramic", "#7F1D1D")
    obsidian = _mat("ScaleObsidian", "brushed_metal", "#1E293B")
    gold = _mat("ScaleGold", "ceramic", "#F59E0B")
    ember = _mat("ScaleEmber", "plastic", "#F97316", emit=1.6)
    parts = [
        # Layered tapered kite/spearhead dragon scale silhouette (sharp top shoulder -> pointed apex)
        _box("ScaleUpper", (0, 0.0, 0.72), (0.46, 0.10, 0.46), obsidian, rot=(0, 45, 0), bevel=0.025),
        _box("ScaleMain", (0, 0.02, 0.54), (0.50, 0.11, 0.50), crimson, rot=(0, 45, 0), bevel=0.03),
        _box("ScaleMid", (0, 0.03, 0.40), (0.36, 0.11, 0.36), deep, rot=(0, 45, 0), bevel=0.025),
        _box("ScaleTip", (0, 0.02, 0.22), (0.20, 0.09, 0.24), obsidian, rot=(0, 45, 0), bevel=0.015),
        # Slim antique gold center keel + delicate glowing magma vein
        _box("ScaleKeel", (0, 0.06, 0.50), (0.06, 0.06, 0.76), gold, bevel=0.01),
        _box("ScaleEmberL", (-0.11, 0.065, 0.44), (0.02, 0.04, 0.30), ember, rot=(0, 32, 0), bevel=0.005),
        _box("ScaleEmberR", (0.11, 0.065, 0.44), (0.02, 0.04, 0.30), ember, rot=(0, -32, 0), bevel=0.005),
    ]
    return _group("DragonScale", parts)


def dragon_collar(broken=False):
    """Heavy segmented iron restraint collar with glowing red rune locks (Z=0 base)."""
    iron = _mat("CollarIron", "brushed_metal", "#28303D")
    steel = _mat("CollarSteel", "brushed_metal", "#64748B")
    rune = _mat("CollarRune", "plastic", "#EF4444", emit=4.0)
    parts = []
    segs = 8
    radius = 1.25
    split = 0.55 if broken else 0.0
    for i in range(segs):
        ang = 2 * math.pi * i / segs
        side = -1 if math.cos(ang) < 0 else 1
        cx = radius * math.cos(ang) + side * split
        cy = radius * math.sin(ang) + (0.25 if broken and i % 2 else 0.0)
        tilt = (12 * side, -10, math.degrees(ang)) if broken else (0, 0, math.degrees(ang))
        parts.append(_box(f"CollarSeg_{i}", (cx, cy, 0.48), (0.52, 0.96, 0.78), iron, rot=tilt, bevel=0.05))
        parts.append(_box(f"CollarStud_{i}", (cx * 1.12, cy * 1.12, 0.50), (0.16, 0.22, 0.36), steel, rot=tilt, bevel=0.02))
        if i % 2 == 0:
            parts.append(_box(f"CollarRune_{i}", (cx * 1.08, cy * 1.08, 0.48), (0.12, 0.42, 0.22), rune, rot=tilt, bevel=0.01))
    # Front lock clasp
    if not broken:
        parts.append(_box("CollarLock", (0, radius + 0.18, 0.50), (0.85, 0.36, 0.88), steel, bevel=0.04))
        parts.append(_box("CollarLockCore", (0, radius + 0.32, 0.50), (0.36, 0.16, 0.38), rune, bevel=0.02))
    return _group("DragonCollarBroken" if broken else "DragonCollar", parts)
