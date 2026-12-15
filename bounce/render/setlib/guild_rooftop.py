"""Original Style 02 Manhwa Guild Tower Rooftop set: dusk sky, reflective glass towers, textured stone plaza, and stairwell."""
import math
import bpy
import bmesh
from mathutils import Vector

import lighting_presets
import sets
from style02_materials import token_mat


def _mat(name, family, color, rough=None, emit=0.0, metallic=None, bump=0.0, bump_scale=12.0):
    full = f"GuildSet/{name}"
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
    elif bump > 0.0:
        # Procedural stone/metal micro-detail so rooftops, parapets, and towers look grounded rather than flat plastic
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 6.0
        noise.inputs["Roughness"].default_value = 0.65
        bump_n = nt.nodes.new("ShaderNodeBump")
        bump_n.inputs["Strength"].default_value = bump
        bump_n.inputs["Distance"].default_value = 0.08
        nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
        nt.links.new(noise.outputs["Fac"], bump_n.inputs["Height"])
        nt.links.new(bump_n.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def _setup_twilight_sky(scene):
    """Dusk/twilight city skybox with warm sunset horizon glow, twilight indigo zenith, and drifting cloud layers."""
    w = scene.world
    if w is None:
        w = bpy.data.worlds.new("GuildTwilight")
        scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 2.6

    tc = nt.nodes.new("ShaderNodeTexCoord")
    nrm = nt.nodes.new("ShaderNodeVectorMath")
    nrm.operation = "NORMALIZE"
    nt.links.new(tc.outputs["Generated"], nrm.inputs[0])
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nrm.outputs[0], sep.inputs[0])

    # Vertical twilight gradient (Z is 0 at horizon, +1 at zenith)
    sky_ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = sky_ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (0.36, 0.24, 0.34, 1.0)
    cr.elements[1].position = 0.65
    cr.elements[1].color = (0.04, 0.09, 0.22, 1.0)
    e1 = cr.elements.new(0.06)
    e1.color = (0.58, 0.34, 0.36, 1.0)
    e2 = cr.elements.new(0.18)
    e2.color = (0.16, 0.28, 0.56, 1.0)

    map_z = nt.nodes.new("ShaderNodeMapRange")
    map_z.inputs["From Min"].default_value = -0.02
    map_z.inputs["From Max"].default_value = 0.65
    nt.links.new(sep.outputs["Z"], map_z.inputs["Value"])
    nt.links.new(map_z.outputs["Result"], sky_ramp.inputs["Fac"])

    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.8, 1.8, 10.0)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.6
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.55
    cloud_ramp = nt.nodes.new("ShaderNodeValToRGB")
    cloud_ramp.color_ramp.elements[0].position = 0.48
    cloud_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    cloud_ramp.color_ramp.elements[1].position = 0.74
    cloud_ramp.color_ramp.elements[1].color = (0.58, 0.58, 0.58, 1.0)

    nt.links.new(nrm.outputs[0], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], cloud_ramp.inputs["Fac"])

    mix_clouds = nt.nodes.new("ShaderNodeMix")
    mix_clouds.data_type = "RGBA"
    mix_clouds.blend_type = "SCREEN"
    nt.links.new(cloud_ramp.outputs["Color"], mix_clouds.inputs[0])
    nt.links.new(sky_ramp.outputs["Color"], mix_clouds.inputs[6])
    mix_clouds.inputs[7].default_value = (0.55, 0.52, 0.72, 1.0)

    nt.links.new(mix_clouds.outputs[2], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def _plaza(m):
    """Weathered stone paver rooftop deck with perimeter coping, tubular steel safety rail, vents, and flush arcane array."""
    b = sets.Batch("GuildPlazaDeck")
    # Dark mortar sub-slab & massive lower skyscraper structure
    b.box((0, 0, -3.0), (46.0, 46.0, 6.0), m["mortar"])
    b.box((0, 0, -18.0), (44.0, 44.0, 26.0), m["tower_concrete"])
    # Architectural concrete facade pilasters along upper floor below plaza
    for p in range(-20, 24, 8):
        for sx in (-1, 1):
            b.box((sx * 22.2, p, -7.0), (0.8, 1.8, 12.0), m["coping"])
        for sy in (-1, 1):
            b.box((p, sy * 22.2, -7.0), (1.8, 0.8, 12.0), m["coping"])

    # Varied granite/basalt rooftop paver tiles with crisp expansion gaps
    tiles = (m["stone_a"], m["stone_b"], m["stone_c"])
    for ix in range(-5, 6):
        for iy in range(-5, 6):
            idx = abs(ix * 3 + iy * 5) % 3
            b.box((ix * 4.0, iy * 4.0, -0.02), (3.86, 3.86, 0.08), tiles[idx])

    # Flush glowing cyan arcane contract array inlaid cleanly between stones
    for i in range(8):
        ang = i * math.pi / 4.0
        ca, sa = math.cos(ang), math.sin(ang)
        b.box((7.5 * ca, 7.5 * sa, 0.015), (5.9, 0.14, 0.03), m["mana"], yaw=math.degrees(ang) + 90)
        b.box((11.2 * ca, 11.2 * sa, 0.015), (8.6, 0.09, 0.025), m["mana_dim"], yaw=math.degrees(ang) + 90)
        if i % 2 == 0:
            b.box((9.2 * ca, 9.2 * sa, 0.015), (0.28, 2.8, 0.03), m["mana_dim"], yaw=math.degrees(ang) + 90)

    # Low stone parapet with overhanging limestone coping + steel safety guardrail
    for sx in (-1, 1):
        b.box((sx * 22.4, 0.0, 0.65), (0.95, 45.6, 1.3), m["parapet"])
        b.box((sx * 22.4, 0.0, 1.38), (1.25, 46.0, 0.18), m["coping"])
        b.box((sx * 22.4, 0.0, 2.20), (0.10, 44.8, 0.10), m["steel_rail"])
        b.box((sx * 22.4, 0.0, 1.80), (0.07, 44.8, 0.07), m["steel_rail"])
        for py in range(-20, 24, 5):
            b.box((sx * 22.4, py, 1.82), (0.12, 0.12, 0.86), m["steel_rail"])
    for sy in (-1, 1):
        b.box((0.0, sy * 22.4, 0.65), (45.6, 0.95, 1.3), m["parapet"])
        b.box((0.0, sy * 22.4, 1.38), (46.0, 1.25, 0.18), m["coping"])
        b.box((0.0, sy * 22.4, 2.20), (44.8, 0.10, 0.10), m["steel_rail"])
        b.box((0.0, sy * 22.4, 1.80), (44.8, 0.07, 0.07), m["steel_rail"])
        for px in range(-20, 24, 5):
            b.box((px, sy * 22.4, 1.82), (0.12, 0.12, 0.86), m["steel_rail"])

    # Corner stone plinths with practical warm rooftop security floodlamps & conduit
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.box((sx * 22.0, sy * 22.0, 1.45), (1.9, 1.9, 2.9), m["parapet"])
            b.box((sx * 22.0, sy * 22.0, 2.98), (2.15, 2.15, 0.22), m["coping"])
            b.box((sx * 22.0, sy * 22.0, 3.65), (0.24, 0.24, 1.2), m["steel_rail"])
            b.box((sx * 22.0, sy * 22.0, 4.30), (0.75, 0.75, 0.22), m["warm_bulb"])

    # Realistic rooftop HVAC condenser housings + conduit pipes on out-of-way corners
    for hx, hy in ((-17.5, -14.0), (-17.5, 14.0), (17.5, 14.5)):
        b.box((hx, hy, 1.15), (3.4, 2.4, 2.3), m["hvac_metal"])
        b.box((hx, hy, 2.34), (3.6, 2.6, 0.12), m["steel_dark"])
        # Dual fan louver caps & intake slats
        for dy in (-0.55, 0.55):
            b.box((hx + 0.2, hy + dy, 2.42), (0.95, 0.95, 0.08), m["steel_rail"])
        for sz in (0.65, 1.15, 1.65):
            b.box((hx + 1.72, hy, sz), (0.08, 1.9, 0.14), m["steel_dark"])
    b.build()


def _stairwell(m):
    """Concrete rooftop stairwell bulkhead along south-east plaza edge (-Y/+X) leaving +X camera sightlines clear."""
    b = sets.Batch("GuildStairwell")
    bx0, by0 = 15.5, -13.5
    b.box((bx0, by0 - 3.6, 3.3), (7.6, 0.8, 6.6), m["tower_concrete"])
    b.box((bx0 + 3.5, by0, 3.3), (0.8, 7.6, 6.6), m["tower_concrete"])
    b.box((bx0 - 3.5, by0 - 1.2, 3.3), (0.8, 5.2, 6.6), m["tower_concrete"])
    b.box((bx0, by0, 6.8), (8.2, 8.2, 0.65), m["coping"])
    b.box((bx0, by0, 7.25), (8.4, 8.4, 0.25), m["steel_dark"])
    b.box((bx0 - 2.6, by0 + 3.6, 3.2), (1.0, 0.7, 6.4), m["steel_dark"])
    b.box((bx0 + 2.6, by0 + 3.6, 3.2), (1.0, 0.7, 6.4), m["steel_dark"])
    b.box((bx0, by0 + 3.6, 5.85), (6.2, 0.8, 1.45), m["steel_dark"])
    b.box((bx0, by0 + 4.05, 5.55), (2.4, 0.22, 0.68), m["exit_glow"])
    b.box((bx0, by0 - 1.5, 4.6), (2.4, 2.4, 0.25), m["warm_bulb"])
    b.box((bx0, by0 + 3.2, 0.14), (4.8, 1.5, 0.28), m["stone_c"])
    for sx in (bx0 - 2.0, bx0 + 2.0):
        rail = sets.box(f"StairRail_{sx:.1f}", (sx, by0 + 0.5, 0.35), (0.10, 5.8, 0.10), m["safety_yellow"], bevel=0.02)
        rail.rotation_euler = (math.radians(-26.0), 0.0, 0.0)
        for py in (by0 + 3.0, by0 + 0.6, by0 - 1.8):
            pz = 0.55 - (by0 + 3.0 - py) * 0.48
            b.box((sx, py, pz), (0.10, 0.10, 1.3), m["safety_yellow"])
    for step in range(7):
        sy = by0 + 2.2 - step * 0.72
        sz = -0.06 - step * 0.38
        b.box((bx0, sy, sz), (4.0, 0.78, 0.34), m["stone_b"])
        b.box((bx0, sy + 0.36, sz + 0.18), (3.9, 0.10, 0.06), m["safety_yellow"])
    b.build()


def _spires(m, rng):
    """Reflective Manhwa glass-and-steel Guild Skyscrapers framing a realistic city skyline."""
    b = sets.Batch("GuildGlassSpires")
    # Flanking & mid-distance guild association skyscrapers outside the rooftop (-23..23)
    hero_towers = [
        (-30.0, -36.0, 13.5, 13.5, 58.0, -28.0, True),
        (30.0, -36.0, 13.5, 13.5, 64.0, -28.0, True),
        (-16.0, -56.0, 13.0, 12.0, 54.0, -30.0, True),
        (17.5, -56.0, 13.0, 12.0, 50.0, -30.0, False),
        (-38.0, 12.0, 12.5, 12.5, 52.0, -24.0, False),
        (38.0, 14.0, 12.5, 12.5, 56.0, -24.0, False),
        (-28.0, 42.0, 13.0, 13.0, 56.0, -26.0, False),
        (28.0, 42.0, 13.0, 13.0, 58.0, -26.0, False),
    ]
    for tidx, (cx, cy, w, d, h, z0, crown) in enumerate(hero_towers):
        zc = z0 + h * 0.5
        # Reflective tinted glass curtain wall core
        b.box((cx, cy, zc), (w, d, h), m["glass"])
        # Corner concrete/steel structural piers + vertical glass curtain mullions
        for sx in (-1, 1):
            for sy in (-1, 1):
                b.box((cx + sx * w * 0.49, cy + sy * d * 0.49, zc), (1.35, 1.35, h + 1.5), m["steel_dark"])
        for off in (-w * 0.25, 0.0, w * 0.25):
            b.box((cx + off, cy + d * 0.505, zc), (0.28, 0.22, h), m["steel_rail"])
            b.box((cx + off, cy - d * 0.505, zc), (0.28, 0.22, h), m["steel_rail"])
            b.box((cx + w * 0.505, cy + off, zc), (0.22, 0.28, h), m["steel_rail"])
            b.box((cx - w * 0.505, cy + off, zc), (0.22, 0.28, h), m["steel_rail"])
        # Horizontal floor spandrel ledges + selective irregular lit office bays (realistic night skyline!)
        for fl in range(4, int(h), 4):
            z = z0 + fl
            b.box((cx, cy, z), (w + 0.45, d + 0.45, 0.42), m["steel_dark"])
            for bay in (-w * 0.32, -w * 0.10, w * 0.12, w * 0.32):
                if rng.random() < 0.34:
                    wm = m["win_warm"] if rng.random() < 0.6 else m["win_cool"]
                    b.box((cx + bay, cy + d * 0.502, z + 1.7), (w * 0.16, 0.12, 1.9), wm)
                    b.box((cx + bay, cy - d * 0.502, z + 1.7), (w * 0.16, 0.12, 1.9), wm)
                if rng.random() < 0.30:
                    wm = m["win_warm"] if rng.random() < 0.55 else m["win_cool"]
                    b.box((cx + w * 0.502, cy + bay, z + 1.7), (0.12, d * 0.16, 1.9), wm)
                    b.box((cx - w * 0.502, cy + bay, z + 1.7), (0.12, d * 0.16, 1.9), wm)
        # Architectural setback crown penthouse & spire with red aviation beacon
        top_z = z0 + h
        b.box((cx, cy, top_z + 0.5), (w + 0.8, d + 0.8, 0.9), m["coping"])
        if crown:
            b.box((cx, cy, top_z + 3.2), (w * 0.62, d * 0.62, 5.4), m["tower_concrete"])
            b.box((cx, cy, top_z + 6.1), (w * 0.66, d * 0.66, 0.4), m["mana_dim"])
            b.box((cx, cy, top_z + 10.5), (0.45, 0.45, 9.0), m["steel_rail"])
            b.box((cx, cy, top_z + 15.2), (0.45, 0.45, 0.45), m["beacon_red"])

    # Dense atmospheric outer city skyline silhouette ring (30 varied towers receding into twilight mist)
    for i in range(30):
        ang = i * (2 * math.pi / 30.0) + 0.08
        dist = rng.uniform(72.0, 128.0)
        tx, ty = dist * math.cos(ang), dist * math.sin(ang)
        tw, td, th = rng.uniform(10.0, 19.0), rng.uniform(10.0, 19.0), rng.uniform(50.0, 125.0)
        b.box((tx, ty, th * 0.5 - 38.0), (tw, td, th), m["far_tower"])
        # Crisp spire or antenna on half of distant skyscrapers + sparse window pockets
        if i % 3 == 0:
            b.box((tx, ty, th - 38.0 + 4.5), (tw * 0.4, td * 0.4, 9.0), m["far_tower"])
            b.box((tx, ty, th - 38.0 + 9.2), (0.35, 0.35, 0.35), m["beacon_red"])
        for fl in range(6):
            wz = -14.0 + fl * rng.uniform(9.0, 15.0)
            if rng.random() < 0.65:
                wm = m["win_warm"] if rng.random() < 0.55 else m["win_cool"]
                b.box((tx + rng.uniform(-0.2, 0.2) * tw, ty, wz), (tw + 0.18, td + 0.18, 1.1), wm)
    b.build()


def _lights(scene, preset_name):
    _, cfg = lighting_presets.resolve(preset_name or "supernatural_mystery")
    lighting_presets.apply_color_management(scene, preset_name or "supernatural_mystery")
    col = scene.collection
    # Motivated twilight warm sunset/horizon rim + crisp cool moon/sky fill so textures, armor, and scales shine
    sd = bpy.data.lights.new("GuildTwilightKey", type="SUN")
    sd.energy = max(2.6, cfg.get("sun_energy", 2.2))
    sd.angle = 0.10
    sd.color = (0.94, 0.94, 1.0)
    so = bpy.data.objects.new("GuildTwilightKey", sd)
    col.objects.link(so)
    so.location = (18.0, 24.0, 28.0)
    so.rotation_euler = Vector((-0.42, -0.58, -0.68)).to_track_quat("-Z", "Y").to_euler()

    rim_sun = bpy.data.lights.new("DuskHorizonRim", type="SUN")
    rim_sun.energy = 1.4
    rim_sun.angle = 0.16
    rim_sun.color = (1.0, 0.74, 0.54)
    ro = bpy.data.objects.new("DuskHorizonRim", rim_sun)
    col.objects.link(ro)
    ro.location = (-28.0, -30.0, 16.0)
    ro.rotation_euler = Vector((0.62, 0.58, -0.52)).to_track_quat("-Z", "Y").to_euler()

    lighting_presets.add_area_light(scene, col, "PlazaSkyFill", (0.0, 2.0, 22.0), (0.0, 0.0, 0.0),
                                    320.0, 24.0, 24.0, (0.76, 0.86, 1.0), cast_shadow=False)
    lighting_presets.add_area_light(scene, col, "HeroFrontFill", (0.0, 17.0, 9.0), (0.0, -2.0, 3.0),
                                    420.0, 18.0, 8.0, (0.98, 0.97, 1.0), cast_shadow=False)
    lighting_presets.add_area_light(scene, col, "HeroSideFill", (14.0, 6.0, 7.5), (0.0, -2.0, 2.8),
                                    220.0, 12.0, 6.0, (0.90, 0.95, 1.0), cast_shadow=False)
    lighting_presets.add_area_light(scene, col, "DragonRimGlow", (0.0, -14.0, 11.0), (0.0, 0.0, 3.5),
                                    220.0, 16.0, 5.0, (0.45, 0.86, 1.0), cast_shadow=False)
    lighting_presets.add_area_light(scene, col, "StairwellWarm", (15.5, -10.5, 4.2), (15.5, -13.5, 0.5),
                                    180.0, 3.5, 3.5, (1.0, 0.82, 0.52), cast_shadow=False)


def build(rng, lk):
    _setup_twilight_sky(bpy.context.scene)
    m = {
        "mortar": _mat("Mortar", "concrete", "#1B2230", rough=0.88, bump=0.20, bump_scale=28.0),
        "stone_a": _mat("StoneA", "concrete", "#334155", rough=0.72, bump=0.22, bump_scale=16.0),
        "stone_b": _mat("StoneB", "concrete", "#293548", rough=0.76, bump=0.22, bump_scale=18.0),
        "stone_c": _mat("StoneC", "concrete", "#3E4C63", rough=0.68, bump=0.18, bump_scale=14.0),
        "parapet": _mat("Parapet", "concrete", "#253042", rough=0.78, bump=0.24, bump_scale=12.0),
        "coping": _mat("Coping", "concrete", "#475569", rough=0.62, bump=0.18, bump_scale=14.0),
        "tower_concrete": _mat("TowerConc", "concrete", "#1D2638", rough=0.74, bump=0.22, bump_scale=10.0),
        "steel_dark": _mat("SteelDark", "brushed_metal", "#273244", rough=0.38, metallic=0.72, bump=0.10, bump_scale=20.0),
        "steel_rail": _mat("SteelRail", "brushed_metal", "#94A3B8", rough=0.28, metallic=0.82),
        "hvac_metal": _mat("HVACMetal", "painted_metal", "#475569", rough=0.45, bump=0.12, bump_scale=24.0),
        "glass": _mat("GuildGlass", "ceramic", "#1E4B7A", rough=0.07, metallic=0.32),
        "far_tower": _mat("FarTower", "concrete", "#141E33", rough=0.68),
        "safety_yellow": _mat("SafetyYellow", "painted_metal", "#EAB308", rough=0.38),
        "mana": _mat("ManaCyan", "plastic", "#38BDF8", emit=1.9),
        "mana_dim": _mat("ManaDim", "plastic", "#0EA5E9", emit=1.2),
        "exit_glow": _mat("ExitGlow", "plastic", "#4ADE80", emit=2.6),
        "beacon_red": _mat("BeaconRed", "plastic", "#EF4444", emit=4.0),
        "warm_bulb": _mat("WarmBulb", "plastic", "#FDE68A", emit=2.4),
        "win_cool": _mat("WinCool", "plastic", "#BAE6FD", emit=1.25),
        "win_warm": _mat("WinWarm", "plastic", "#FDE68A", emit=1.2),
    }
    _plaza(m)
    _stairwell(m)
    _spires(m, rng)
    _lights(bpy.context.scene, (lk or {}).get("lighting") or "supernatural_mystery")
    return bpy.context.scene.collection
