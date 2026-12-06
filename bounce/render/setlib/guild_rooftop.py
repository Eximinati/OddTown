"""Original Style 02 Manhwa Guild Tower Rooftop set (batched for fast Intel HD 4600 rendering)."""
import math
import bpy
from mathutils import Vector

import lighting_presets
import sets
from style02_materials import token_mat


def _mat(name, family, color, rough=None, emit=0.0):
    full = f"GuildSet/{name}"
    m = bpy.data.materials.get(full)
    if m:
        return m
    m = token_mat(full, family, color)
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    if rough is not None:
        bsdf.inputs["Roughness"].default_value = rough
    if emit > 0:
        if "Emission" in bsdf.inputs:
            bsdf.inputs["Emission"].default_value = (*bsdf.inputs["Base Color"].default_value[:3], 1.0)
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*bsdf.inputs["Base Color"].default_value[:3], 1.0)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emit
    return m


def _plaza(m):
    """Stone plaza deck with glowing cyan mana-circuit inlays and low perimeter parapet."""
    # Main tower upper slab (-23..23) + lower tower shaft extending down so low-angle shots never see under-slab void
    b = sets.Batch("GuildPlazaDeck")
    b.box((0, 0, -2.0), (46.0, 46.0, 4.0), m["obsidian"])
    for ix in range(-5, 6):
        for iy in range(-5, 6):
            tile = m["slate_a"] if (ix + iy) % 2 == 0 else m["slate_b"]
            b.box((ix * 4.0, iy * 4.0, -0.02), (3.92, 3.92, 0.06), tile)
    # Glowing octagon rune ring in the plaza center
    for i in range(8):
        ang = i * math.pi / 4.0
        r = 7.6
        b.box((r * math.cos(ang), r * math.sin(ang), 0.02), (5.8, 0.28, 0.05), m["mana"], yaw=math.degrees(ang) + 90)
        b.box((r * 1.45 * math.cos(ang), r * 1.45 * math.sin(ang), 0.02), (8.2, 0.16, 0.04), m["mana_dim"], yaw=math.degrees(ang) + 90)
    # Perimeter stone parapet + corner rune pylons (low 1.35 studs so cameras remain unobstructed)
    for sx in (-1, 1):
        b.box((sx * 22.4, 0.0, 0.68), (0.9, 44.8, 1.36), m["trim"])
        b.box((sx * 22.4, 0.0, 1.40), (1.05, 45.0, 0.14), m["steel"])
    for sy in (-1, 1):
        b.box((0.0, sy * 22.4, 0.68), (44.8, 0.9, 1.36), m["trim"])
        b.box((0.0, sy * 22.4, 1.40), (45.0, 1.05, 0.14), m["steel"])
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.box((sx * 22.0, sy * 22.0, 1.6), (1.8, 1.8, 3.2), m["obsidian"])
            b.box((sx * 22.0, sy * 22.0, 3.35), (1.1, 1.1, 0.45), m["mana"])
    b.build()


def _stairwell(m):
    """Visible tower stairwell portal on +X and -Y entrance ramp so stairs read clearly."""
    b = sets.Batch("GuildStairwell")
    # Portal hood & stone columns at x=16.5..22, y=-4..4
    for sy in (-1, 1):
        b.box((19.0, sy * 3.8, 3.6), (4.8, 0.95, 7.2), m["obsidian"])
        b.box((16.5, sy * 3.8, 3.6), (0.34, 0.34, 7.0), m["mana"])
    b.box((19.0, 0.0, 7.4), (5.2, 8.6, 0.95), m["steel"])
    b.box((16.3, 0.0, 7.1), (0.35, 7.6, 0.32), m["gold_glow"])
    b.box((21.6, 0.0, 3.6), (0.6, 8.0, 7.2), m["obsidian"])
    # Raised outer stair landing + bold descending steps with cyan treads
    b.box((15.8, 0.0, 0.25), (1.4, 6.2, 0.5), m["slate_b"])
    for step in range(7):
        sx = 16.7 + step * 0.72
        sz = 0.08 - step * 0.42
        b.box((sx, 0.0, sz), (0.8, 5.8, 0.38), m["slate_b"])
        b.box((sx - 0.36, 0.0, sz + 0.20), (0.12, 5.7, 0.08), m["mana"])
    b.build()


def _spires(m, rng):
    """Manhwa-style glass & obsidian guild towers framing the skyline."""
    b = sets.Batch("GuildGlassSpires")
    # Foreground/midground flanking guild towers (outside the 24x24 rooftop)
    hero_towers = [
        (-30.0, -34.0, 13.0, 13.0, 56.0, -24.0, True),
        (30.0, -34.0, 13.0, 13.0, 62.0, -24.0, True),
        (0.0, -48.0, 16.0, 12.0, 74.0, -28.0, True),
        (-36.0, 10.0, 12.0, 12.0, 48.0, -22.0, False),
        (36.0, 14.0, 12.0, 12.0, 50.0, -22.0, False),
        (-28.0, 38.0, 13.0, 13.0, 52.0, -24.0, False),
        (28.0, 38.0, 13.0, 13.0, 54.0, -24.0, False),
    ]
    for cx, cy, w, d, h, z0, crown in hero_towers:
        zc = z0 + h * 0.5
        # Glass core + obsidian corner mullions
        b.box((cx, cy, zc), (w, d, h), m["glass"])
        for sx in (-1, 1):
            for sy in (-1, 1):
                b.box((cx + sx * w * 0.48, cy + sy * d * 0.48, zc), (1.3, 1.3, h + 2.0), m["obsidian"])
                b.box((cx + sx * w * 0.50, cy + sy * d * 0.50, zc), (0.35, 0.35, h), m["mana_dim"])
        # Horizontal floor bands & glowing windows
        for fl in range(5, int(h), 6):
            z = z0 + fl
            b.box((cx, cy, z), (w + 0.5, d + 0.5, 0.55), m["steel"])
            if fl % 12 == 5:
                b.box((cx, cy, z + 1.8), (w + 0.15, d + 0.15, 1.6), m["win_warm"] if crown else m["win_cool"])
        # Crown spire fin
        if crown:
            b.box((cx, cy, z0 + h + 4.5), (w * 0.45, d * 0.45, 9.0), m["obsidian"])
            b.box((cx, cy, z0 + h + 9.5), (0.5, 0.5, 8.0), m["mana"])
    # Distant city skyline silhouette ring
    for i in range(22):
        ang = i * (2 * math.pi / 22.0) + 0.14
        dist = rng.uniform(70.0, 108.0)
        tx, ty = dist * math.cos(ang), dist * math.sin(ang)
        tw, td, th = rng.uniform(11.0, 18.0), rng.uniform(11.0, 18.0), rng.uniform(55.0, 110.0)
        b.box((tx, ty, th * 0.5 - 35.0), (tw, td, th), m["far_tower"])
        for fl in range(2, 6):
            wz = -18.0 + fl * rng.uniform(9.0, 14.0)
            b.box((tx, ty, wz), (tw + 0.2, td + 0.2, 1.4), m["win_cool"] if i % 2 else m["win_warm"])
    b.build()


def _lights(scene, preset_name):
    _, cfg = lighting_presets.resolve(preset_name or "supernatural_mystery")
    lighting_presets.apply_color_management(scene, preset_name or "supernatural_mystery")
    col = scene.collection
    # Cool moonlight key across the rooftop + warm/cyan hero fill so characters & dark iron dragon stay crisp
    sd = bpy.data.lights.new("GuildMoonSun", type="SUN")
    sd.energy = max(2.8, cfg.get("sun_energy", 2.0))
    sd.angle = 0.08
    sd.color = (0.72, 0.84, 1.0)
    so = bpy.data.objects.new("GuildMoonSun", sd)
    col.objects.link(so)
    so.location = (-25.0, 18.0, 32.0)
    so.rotation_euler = Vector((0.55, -0.35, -0.75)).to_track_quat("-Z", "Y").to_euler()
    lighting_presets.add_area_light(scene, col, "PlazaSkyFill", (0.0, 2.0, 20.0), (0.0, 0.0, 0.0),
                                    260.0, 20.0, 20.0, (0.78, 0.86, 1.0), cast_shadow=False)
    lighting_presets.add_area_light(scene, col, "HeroFrontFill", (0.0, 16.0, 9.5), (0.0, -2.0, 3.0),
                                    260.0, 14.0, 6.0, (0.95, 0.96, 1.0), cast_shadow=False)
    lighting_presets.add_area_light(scene, col, "DragonRimGlow", (0.0, -14.0, 11.0), (0.0, 0.0, 3.5),
                                    280.0, 16.0, 5.0, (0.45, 0.88, 1.0), cast_shadow=False)


def build(rng, lk):
    m = {
        "obsidian": _mat("Obsidian", "painted_metal", "#131924", rough=0.45),
        "slate_a": _mat("SlateA", "concrete", "#222B3B", rough=0.72),
        "slate_b": _mat("SlateB", "concrete", "#2A3548", rough=0.72),
        "trim": _mat("Parapet", "concrete", "#1B2332", rough=0.65),
        "steel": _mat("Steel", "brushed_metal", "#475569", rough=0.35),
        "glass": _mat("GuildGlass", "ceramic", "#173454", rough=0.14),
        "far_tower": _mat("FarTower", "concrete", "#101726", rough=0.6),
        "mana": _mat("ManaCyan", "plastic", "#38BDF8", emit=2.6),
        "mana_dim": _mat("ManaDim", "plastic", "#0EA5E9", emit=1.5),
        "gold_glow": _mat("GoldGlow", "plastic", "#FACC15", emit=2.2),
        "win_cool": _mat("WinCool", "plastic", "#7DD3FC", emit=1.6),
        "win_warm": _mat("WinWarm", "plastic", "#FDE68A", emit=1.4),
    }
    _plaza(m)
    _stairwell(m)
    _spires(m, rng)
    _lights(bpy.context.scene, (lk or {}).get("lighting") or "supernatural_mystery")
    return bpy.context.scene.collection
