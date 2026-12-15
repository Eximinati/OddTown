"""Style 02 Oakridge School Library: oak study table, brass desk lamps, island shelf, west arched windows, reserve counter."""
import math
import bpy
from mathutils import Vector

import lighting_presets
import school_props as p
import sets
from style02_materials import palette, shade

WINDOWS = (-6.0, 0.0, 6.0)


def _materials(dim):
    school = palette("school")
    f = p.surface
    upper = school["background"]
    lower = "#385B5E"
    return {
        "wall": p.grain(f("painted_wall", upper), upper, (1.8, 1.8, 1.8), .025, .003),
        "lower": p.grain(f("painted_wall", lower), lower, (2.4, 2.4, 2.4), .035, .003),
        "oak": p.grain(f("natural_wood", "#9B7149"), "#9B7149", (.6, 16, 16), .12, .012),
        "dark_oak": p.grain(f("natural_wood", "#6E4B2F"), "#6E4B2F", (.6, 16, 16), .12, .012),
        "laminate": p.grain(f("natural_wood", "#C69D6B"), "#C69D6B", (.45, 14, 16), .11, .010),
        "ivory": f("painted_wood", "#F1E7D5"),
        "trim": f("painted_wood", school["foreground"]),
        "steel": f("painted_metal", "#3D494E", roughness=.62),
        "brass": f("brushed_metal", "#C9A154"),
        "seat": p.grain(f("cotton", "#42686A", roughness=.76), "#42686A", (24, 24, 24), .06, .005),
        "lamp_shade": f("painted_wood", "#F6DFAA", emission_strength=1.5),
        "light": f("painted_wood", "#FFF0D4", emission_strength=0.9),
        "glass": f("painted_metal", "#6F8E92"),
        "turf": p.grain(f("vegetation", "#5E714B"), "#5E714B", (3, 3, 12), .15, .03),
        "sky": f("painted_wall", "#3D5574" if dim else "#B8D0D8", emission_strength=0.55),
    }


def _floor(m, rng):
    sub = p.surface("flooring", "#8E7559")
    sets.plane("Library subfloor", -12.2, -11.2, 12.2, 11.2, -0.02, sub)
    tiles = [p.grain(p.surface("flooring", c), c, (14, .5, 15), .08, .008)
             for c in ("#C4A986", "#BC9F7B", "#C9B08E", "#B69874")]
    # Exterior floor aprons so cutaway wide shots never expose empty void
    sets.plane("Lib apron +Y", -12.2, 11.2, 12.2, 42.0, -0.021, tiles[1])
    for name, x0, x1, wx, nx in (("Lib apron -X", -42.0, -12.2, -12.2, -1),
                                 ("Lib apron +X", 12.2, 42.0, 12.2, 1)):
        sets.cutaway([sets.plane(name, x0, -11.2, x1, 42.0, -0.021, tiles[1])], (wx, 0, 0), (nx, 0, 0))
    back = sets.plane("Lib apron -Y", -42.0, -42.0, 42.0, -11.2, -0.021, tiles[1])
    sets.cutaway([back], (0, -11.2, 0), (0, -1, 0))
    batch = sets.Batch("Oak parquet tiles")
    for ix in range(20):
        x = (ix - 9.5) * 1.2
        bounds = [-10.8] + [-10.8 + 1.5 * (ix % 2) + 3.0 * j for j in range(1 if ix % 2 == 0 else 0, 7)] + [10.8]
        for a, b in zip(bounds, bounds[1:]):
            batch.box((x, (a + b) / 2, -0.015), (1.185, b - a - 0.015, 0.03), rng.choice(tiles))
    batch.build()


def _wall_span(name, x0, y0, x1, y1, z0, z1, m, axis="y"):
    parts = []
    w = abs(x1 - x0) if axis == "y" else 0.42
    d = 0.42 if axis == "y" else abs(y1 - y0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    for za, zb, role in ((max(z0, 0.0), min(z1, 2.9), "lower"), (max(z0, 2.9), z1, "wall")):
        if zb > za:
            parts.append(p.box(name, (cx, cy, (za + zb) / 2), (w, d, zb - za), m[role], .01))
    return parts


def _north_wall(m, rng):
    """Hero -Y wall with built-in tall oak bookcases and RESERVE arch."""
    parts = _wall_span("North wall", -12.0, -11.0, 12.0, -11.0, 0.0, 11.2, m, "y")
    parts.append(p.box("North baseboard", (0, -10.76, 0.20), (23.6, 0.14, 0.40), m["dark_oak"], .012))
    parts.append(p.box("North chair rail", (0, -10.76, 2.90), (23.6, 0.14, 0.16), m["oak"], .012))
    parts.append(p.box("North crown", (0, -10.74, 10.95), (23.6, 0.22, 0.38), m["oak"], .014))
    # 3 built-in bookcases along -Y
    for bx in (-6.8, 0.0, 6.8):
        parts.append(p.box("Wall shelf back", (bx, -10.68, 4.1), (4.8, 0.12, 8.0), m["dark_oak"], .02))
        for sx in (-2.38, 2.38):
            parts.append(p.box("Wall shelf upright", (bx + sx, -10.12, 4.1), (0.22, 1.15, 8.0), m["oak"], .025))
        parts.append(p.box("Wall shelf crown", (bx, -10.05, 8.15), (5.1, 1.32, 0.34), m["dark_oak"], .03))
        for sz in (0.35, 1.7, 3.1, 4.5, 5.9, 7.3):
            parts.append(p.box("Wall shelf plank", (bx, -10.12, sz), (4.7, 1.12, 0.14), m["oak"], .02))
        for row_idx, sz in enumerate((0.42, 1.77, 3.17, 4.57, 5.97)):
            cur_x = bx - 2.05
            for i in range(11):
                bw = rng.uniform(0.18, 0.28)
                bh = rng.uniform(0.75, 1.12)
                tilt = 90 if i != 5 else 102
                if i == 5:
                    cur_x += 0.22
                if cur_x + bw > bx + 2.05:
                    break
                col = (p.RUST, p.TEAL, p.GOLD, p.BLUE, "#6A507E")[(i + row_idx) % 5]
                parts.append(p.textbook((cur_x + bw * 0.5, -10.05, sz + bh * 0.5 + (0.015 if tilt != 90 else 0)),
                                        col, yaw=90, size=(0.72, bh, bw), upright=tilt))
                cur_x += bw + rng.uniform(0.03, 0.08)
    parts.append(p.box("Reserve header plate", (0, -10.10, 9.25), (4.4, 0.18, 0.85), m["dark_oak"], .04))
    parts.append(p.label("RESERVE", (0, -9.98, 9.25), 0.42, m["ivory"], True))
    sets.cutaway(parts, (0, -10.75, 5.0), (0, 1, 0))


def _window_wall(m, rng):
    """West wall (-X) with 3 tall mullioned library windows and twilight/day courtyard backdrop."""
    parts = _wall_span("West apron", -12.0, -11.0, -12.0, 11.0, 0.0, 2.7, m, "x")
    parts += _wall_span("West lintel", -12.0, -11.0, -12.0, 11.0, 9.1, 11.2, m, "x")
    half = 2.1
    jambs = [-11.0] + [y + d for y in WINDOWS for d in (-half, half)] + [11.0]
    for y0, y1 in zip(jambs[::2], jambs[1::2]):
        parts += _wall_span("West pier", -12.0, y0, -12.0, y1, 2.7, 9.1, m, "x")
    for wy in WINDOWS:
        parts.append(p.box("Window sill", (-11.75, wy, 2.72), (0.85, 4.55, 0.16), m["oak"], .03))
        parts.append(p.box("Window header", (-11.82, wy, 9.05), (0.65, 4.55, 0.22), m["dark_oak"], .03))
        for sy in (-half, half):
            parts.append(p.box("Window jamb", (-11.82, wy + sy, 5.9), (0.55, 0.20, 6.4), m["oak"], .02))
        parts.append(p.box("Window muntin H", (-11.95, wy, 5.85), (0.16, 4.1, 0.14), m["ivory"], .015))
        parts.append(p.box("Window muntin V", (-11.95, wy, 5.9), (0.16, 0.14, 6.2), m["ivory"], .015))
    sets.cutaway(parts, (-11.7, 0, 5.0), (1, 0, 0))
    # Exterior garden band + sky visible through windows (cut away if camera moves outside -X)
    ext = [
        p.box("Library courtyard turf", (-24.0, 0.0, -0.05), (24.0, 48.0, 0.1), m["turf"], 0.0),
        p.box("Library exterior sky", (-36.0, 0.0, 12.0), (0.4, 70.0, 32.0), m["sky"], 0.0),
    ]
    for ty in (-11.0, -3.5, 4.0, 11.5):
        ext.append(p.box("Courtyard tree trunk", (-18.5, ty, 2.4), (0.7, 0.7, 4.8), m["dark_oak"], .05))
        ext.append(p.orb("Courtyard canopy", (-18.5, ty, 6.4), (2.4, 2.4, 2.1), m["turf"], 0.12, detail=14))
    sets.cutaway(ext, (-12.5, 0, 5.0), (1, 0, 0))


def _east_wall(m):
    """East wall (+X) with double library entrance doors at y=-6.0."""
    parts = _wall_span("East south", 12.0, -11.0, 12.0, -8.4, 0.0, 11.2, m, "x")
    parts += _wall_span("East north", 12.0, -3.6, 12.0, 11.0, 0.0, 11.2, m, "x")
    parts += _wall_span("East door lintel", 12.0, -8.4, 12.0, -3.6, 7.6, 11.2, m, "x")
    for dy in (-8.4, -3.6):
        parts.append(p.box("Entry jamb", (11.82, dy, 3.8), (0.55, 0.24, 7.6), m["dark_oak"], .02))
    parts.append(p.box("Entry header", (11.82, -6.0, 7.65), (0.55, 5.0, 0.28), m["dark_oak"], .02))
    # Open oak door leaf swung cleanly out past +X
    parts.append(p.box("Open library door", (14.1, -8.35, 3.7), (4.2, 0.22, 7.3), m["oak"], .03))
    parts.append(p.box("Door brass handle", (15.7, -8.18, 3.5), (0.35, 0.16, 0.12), m["brass"], .02))
    parts.append(p.box("Library sign plate", (11.72, -1.8, 5.6), (0.12, 2.2, 0.55), m["dark_oak"], .03))
    sign = p.label("LIBRARY", (11.64, -1.8, 5.6), 0.24, m["ivory"], True)
    sign.rotation_euler.z -= math.pi / 2
    parts.append(sign)
    sets.cutaway(parts, (11.7, 0, 5.0), (-1, 0, 0))


def _south_wall_and_ceiling(m):
    south = _wall_span("South wall", -12.0, 11.0, 12.0, 11.0, 0.0, 11.2, m, "y")
    south.append(p.box("South baseboard", (0, 10.76, 0.20), (23.6, 0.14, 0.40), m["dark_oak"], .012))
    south.append(p.box("South chair rail", (0, 10.76, 2.90), (23.6, 0.14, 0.16), m["oak"], .012))
    sets.cutaway(south, (0, 10.75, 5.0), (0, -1, 0))

    ceil = [p.box("Library ceiling", (0, 0, 11.3), (24.4, 22.4, 0.24), m["wall"], 0.0)]
    for bx in (-6.0, 0.0, 6.0):
        ceil.append(p.box("Oak ceiling beam", (bx, 0, 11.0), (0.48, 22.0, 0.44), m["dark_oak"], .02))
        ceil.append(p.box("Ceiling warm cove", (bx, 0, 10.75), (0.28, 16.0, 0.06), m["light"], .01))
    sets.cutaway(ceil, (0, 0, 10.8), (0, 0, -1))


def _desk_lamp(loc, m):
    parts = [
        p.box("Lamp base", (0, 0, 0.06), (0.58, 0.58, 0.12), m["brass"], .03),
        p.box("Lamp stem", (0, -0.06, 0.56), (0.12, 0.12, 0.96), m["brass"], .02),
        p.box("Lamp arm", (0, 0.08, 1.02), (0.12, 0.36, 0.10), m["brass"], .02),
        p.box("Lamp shade", (0, 0.18, 0.88), (0.68, 0.48, 0.28), m["lamp_shade"], .04),
    ]
    return p.group("Brass library lamp", parts, loc)


def _chair(loc, m):
    parts = [
        p.box("Chair seat", (0, 0, 1.50), (1.28, 1.24, 0.14), m["seat"], .04),
        p.box("Chair back", (0, -0.56, 2.16), (1.24, 0.16, 1.18), m["oak"], .04),
    ]
    for sx in (-0.54, 0.54):
        for sy in (-0.52, 0.52):
            parts.append(p.box("Chair leg", (sx, sy, 0.74), (0.12, 0.12, 1.48), m["steel"], .02))
    return p.group("Library reading chair", parts, loc)


def _furniture(m, rng):
    # 1. Hero Study Table at (-3.5, -1.3), top z=2.45
    tx, ty = -3.5, -1.3
    table = [
        p.round_top("Study tabletop", (0, 0, 2.38), (5.0, 2.5, 0.14), m["laminate"], .12),
        p.box("Study table apron", (0, 0, 2.14), (4.6, 2.1, 0.24), m["oak"], .02),
    ]
    for sx in (-2.22, 2.22):
        for sy in (-1.02, 1.02):
            table.append(p.box("Table leg", (sx, sy, 1.14), (0.20, 0.20, 2.28), m["dark_oak"], .02))
    t_grp = p.group("Hero study table", table, (tx, ty, 0.0))
    sets.occluder([t_grp])
    lamp1 = _desk_lamp((-5.3, -1.9, 2.45), m)
    lamp1.rotation_euler.z = math.radians(-25)
    book1 = p.textbook((-4.9, -0.75, 2.45), p.BLUE, yaw=12, title="HISTORY")
    book2 = p.textbook((-4.85, -0.78, 2.57), p.TEAL, yaw=-8, title="ARCHIVE")
    pen_cup = p.pen_holder((-1.4, -2.0, 2.45))
    for ch_x in (-5.0, -3.3, -1.6):
        ch = _chair((ch_x, -3.5, 0.0), m)
        sets.occluder([ch], body=True)

    # 2. Freestanding Island Bookcase at (2.7, -1.4), x=[2.0..3.4], y=[-3.4..0.6], h=6.5
    sx, sy = 2.7, -1.4
    shelf = [
        p.box("Island shelf core", (0, 0, 3.2), (0.16, 3.9, 6.2), m["dark_oak"], .02),
        p.box("Island shelf top", (0, 0, 6.42), (1.4, 4.0, 0.22), m["dark_oak"], .03),
    ]
    for end_y in (-1.92, 1.92):
        shelf.append(p.box("Island upright", (0, end_y, 3.2), (1.36, 0.18, 6.3), m["oak"], .02))
    for sz in (0.35, 1.8, 3.25, 4.7, 6.1):
        shelf.append(p.box("Island plank", (0, 0, sz), (1.32, 3.8, 0.14), m["oak"], .02))
    for r_i, sz in enumerate((0.42, 1.87, 3.32, 4.77)):
        for side_x in (-0.36, 0.36):
            yy = -1.55
            for k in range(9):
                bw = rng.uniform(0.18, 0.28)
                bh = rng.uniform(0.75, 1.05)
                if yy + bw > 1.55:
                    break
                col = (p.TEAL, p.RUST, p.GOLD, p.BLUE)[(k + r_i) % 4]
                shelf.append(p.textbook((side_x, yy + bw * 0.5, sz + bh * 0.5), col, yaw=0,
                                        size=(0.64, bh, bw), upright=90))
                yy += bw + rng.uniform(0.04, 0.10)
    sh_grp = p.group("Island bookcase", shelf, (sx, sy, 0.0))
    sets.occluder([sh_grp], body=True)

    # 3. Reserve Counter at (7.9, -5.5), x=[6.0..9.8], y=[-6.4..-4.6], h=2.65
    counter = [
        p.box("Reserve counter body", (0, 0, 1.25), (3.7, 1.7, 2.50), m["lower"], .04),
        p.round_top("Reserve counter top", (0, 0, 2.58), (3.8, 1.8, 0.15), m["oak"], .08),
        p.box("Return tray base", (-1.0, 0.1, 2.70), (1.1, 0.9, 0.10), m["dark_oak"], .02),
    ]
    cnt_grp = p.group("Reserve counter", counter, (7.9, -5.5, 0.0))
    sets.occluder([cnt_grp])
    lamp2 = _desk_lamp((9.1, -5.3, 2.65), m)
    lamp2.rotation_euler.z = math.radians(150)
    _ = (lamp1, book1, book2, pen_cup, lamp2)


def _add_library_lights(scene, col, variant):
    _, cfg = lighting_presets.resolve(variant)
    lighting_presets.apply_color_management(scene, variant)

    if cfg["sun_energy"] > 0:
        sd = bpy.data.lights.new("LibSun", type="SUN")
        sd.energy = cfg["sun_energy"]
        sd.angle = cfg["sun_angle"]
        sd.color = cfg["sun_color"]
        so = bpy.data.objects.new("LibSun", sd)
        col.objects.link(so)
        so.location = (-18.0, -2.0, 12.0)
        so.rotation_euler = Vector(cfg["sun_dir"]).to_track_quat("-Z", "Y").to_euler()

    for idx, wy in enumerate(WINDOWS):
        lighting_presets.add_area_light(
            scene, col, f"LibWindow_{idx}", (-11.3, wy, 5.8), (1.0, wy, 2.4),
            cfg["window_energy"], 3.4, 3.6, cfg["window_color"], cast_shadow=(idx == 1)
        )

    for idx, (cx, cy) in enumerate(((-4.5, -4.5), (4.5, -4.5), (-4.5, 4.0), (4.5, 4.0))):
        lighting_presets.add_area_light(
            scene, col, f"LibCeiling_{idx}", (cx, cy, 10.4), (cx, cy, 0.0),
            max(16.0, cfg["ceiling_energy"] * 0.7), 4.4, 2.6, cfg["ceiling_color"], cast_shadow=False
        )

    # Warm practical pool lights under the two brass desk lamps (study table + reserve counter)
    for name, loc in (("StudyLampPool", (-5.0, -1.5, 3.45)), ("CounterLampPool", (8.5, -5.2, 3.65))):
        pl = bpy.data.lights.new(name, type="POINT")
        pl.energy = 125.0
        pl.color = (1.0, 0.80, 0.50)
        pl.shadow_soft_size = 0.45
        pob = bpy.data.objects.new(name, pl)
        col.objects.link(pob)
        pob.location = loc

    # Readable soft fill + rim separation so faces & dark hair never go solid black in dim presets
    lighting_presets.add_area_light(
        scene, col, "LibActorFill", (0.0, 6.5, 6.2), (-1.0, -1.5, 3.5),
        max(52.0, cfg["ceiling_energy"] * 1.1), 8.0, 2.6, (0.96, 0.94, 0.92), cast_shadow=False
    )
    lighting_presets.add_area_light(
        scene, col, "LibActorRim", (-1.0, -9.2, 7.8), (-1.0, -1.5, 3.4),
        max(90.0, cfg["rim_energy"]), 8.0, 2.0, cfg["rim_color"], cast_shadow=False
    )


def build(rng, lk, variant="warm_afternoon"):
    variant = (lk or {}).get("lighting") or variant
    dim = variant in ("supernatural_mystery", "night_interior", "suspense", "dramatic_confrontation")
    m = _materials(dim)
    _floor(m, rng)
    _north_wall(m, rng)
    _window_wall(m, rng)
    _east_wall(m)
    _south_wall_and_ceiling(m)
    _furniture(m, rng)
    scene = bpy.context.scene
    _add_library_lights(scene, scene.collection, variant)
    return scene.collection
