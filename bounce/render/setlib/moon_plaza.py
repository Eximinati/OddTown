"""Moon Plaza: a night city square for Style 06. Wet-dark paving, warm lamps, a very large moon, lit windows far away.
Original procedural geometry. The stage is open around the origin; the camera looks toward -Y, where the moon hangs.
"""
import math

import bpy

import sets


def _lamp(x, y, iron, glow, power):
    sets.box("lamp_base", (x, y, 0.2), (0.7, 0.7, 0.4), iron)
    sets.box("lamp_post", (x, y, 3.6), (0.22, 0.22, 6.8), iron, bevel=0.04)
    sets.box("lamp_cap", (x, y, 7.55), (1.0, 1.0, 0.18), iron)
    sets.box("lamp_glass", (x, y, 7.1), (0.62, 0.62, 0.72), glow, bevel=0.2)
    ld = bpy.data.lights.new("lamp_light", "POINT")
    ld.energy, ld.color, ld.shadow_soft_size = power, (1.0, 0.66, 0.34), 0.6
    ob = bpy.data.objects.new("lamp_light", ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = (x, y + 0.6, 6.8)


def build(rng, lk):
    stone = [sets.mat("plaza_%d" % i, c, 0.32, spec=0.5) for i, c in enumerate(("#2B3152", "#30375C", "#272D4A"))]
    batch = sets.Batch("plaza_tiles")
    sets.plane("plaza_base", -90, -90, 90, 90, -0.04, sets.mat("plaza_gap", "#141829", 0.6))
    for ix in range(-12, 12):
        for iy in range(-13, 10):
            batch.box((ix * 3.0 + 1.5, iy * 3.0 + 1.5 + (1.5 if ix % 2 else 0), -0.03), (2.9, 2.9, 0.06), rng.choice(stone))
    batch.build()

    iron = sets.mat("plaza_iron", "#11131F", 0.4, spec=0.5)
    glow = sets.emit_mat("plaza_lampglass", "#FFD58A", 3.2)
    for x, y, power in ((-9.5, -6.0, 900.0), (9.5, -6.0, 900.0), (-13.0, 7.0, 420.0), (13.0, 7.0, 420.0)):
        _lamp(x, y, iron, glow, power)

    wood = sets.mat("plaza_wood", "#4A3346", 0.5)
    for x, yaw in ((-13.5, 18), (13.5, -18)):
        sets.box("bench_seat", (x, -10.0, 1.35), (4.6, 1.3, 0.24), wood, yaw=yaw)
        sets.box("bench_back", (x, -10.7, 2.35), (4.6, 0.22, 1.2), wood, yaw=yaw)
        for dx in (-1.9, 1.9):
            sets.box("bench_leg", (x + dx, -10.0, 0.65), (0.25, 1.1, 1.3), iron, yaw=yaw)

    # the moon: a flat bright disc with a softer halo, far behind the stage
    moon = sets.emit_mat("plaza_moon", "#DCE4FF", 1.05)
    halo = sets.emit_mat("plaza_halo", "#8FA6E8", 0.55, alpha=0.22)
    for radius, y, m, name in ((6.5, -44.0, moon, "moon"), (9.0, -44.4, halo, "halo")):
        bpy.ops.mesh.primitive_circle_add(vertices=64, radius=radius, fill_type="NGON", location=(3.0, y, 12.5),
                                          rotation=(math.radians(-90), 0, 0))
        ob = bpy.context.active_object
        ob.name = name
        ob.data.materials.append(m)
        ob.visible_shadow = False

    far = sets.mat("plaza_far", "#151A33", 0.8)
    near = sets.mat("plaza_mid", "#1E2442", 0.8)
    lit = [sets.emit_mat("plaza_win_warm", "#FFC974", 1.6), sets.emit_mat("plaza_win_cool", "#9FD0FF", 1.1)]
    windows = sets.Batch("plaza_windows")
    for row, (y, m) in enumerate(((-46.0, far), (-30.0, near))):
        x = -52.0 + row * 3.0
        while x < 52.0:
            w, h = rng.uniform(5.0, 9.0), rng.uniform(6.0, 15.0) - row * 3.0
            if -6.0 < x < 12.0:                        # keep the skyline low under the moon
                h = min(h, 6.0 if row == 0 else 3.5)
            if abs(x) > 9.0 or row == 0:
                sets.box("block", (x, y, h / 2), (w, 4.0, h), m, bevel=0.1)
                for wx in range(int(w // 1.8)):
                    for wz in range(int(h // 2.2)):
                        if rng.random() < 0.28:
                            windows.box((x - w / 2 + 1.1 + wx * 1.8, y + 2.05, 1.5 + wz * 2.2), (0.7, 0.08, 1.0),
                                        rng.choice(lit))
            x += w + rng.uniform(0.4, 1.6)
    windows.build(shadows=False)
