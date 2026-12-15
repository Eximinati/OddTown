"""Kite Loft: a small plank room under a roof (Voxel style). Two straw beds pushed close under patchwork quilts, a round
window, an amber oil lamp, kite frames on the beams, a red kite with a yellow tail, a chalk drawing of two children.
Original procedural geometry. The camera looks toward -Y; side walls cut away when the camera is behind them.
"""
import bpy

import sets


def _light(loc, energy, color, size=0.8):
    ld = bpy.data.lights.new("loft_light", "POINT")
    ld.energy, ld.color, ld.shadow_soft_size = energy, color, size
    ob = bpy.data.objects.new("loft_light", ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc


def _wall(name, rng, cells, axis, fixed, mats):
    batch = sets.Batch(name)
    for along, z in cells:
        m = rng.choice(mats)
        c = (along, fixed, z) if axis == "y" else (fixed, along, z)
        size = (0.98, 0.4, 0.98) if axis == "y" else (0.4, 0.98, 0.98)
        batch.box(c, size, m)
    return batch.build()


def build(rng, lk):
    planks = [sets.mat("vx_plank%d" % i, c, 0.75) for i, c in enumerate(("#8a5d3b", "#7a5134", "#95673f"))]
    walls = [sets.mat("vx_loftwall%d" % i, c, 0.85) for i, c in enumerate(("#6e5468", "#685066", "#745a6c"))]
    dark = sets.mat("vx_beam", "#4a3128", 0.8)
    batch = sets.Batch("loft_floor")
    batch.box((0, 2.0, -0.6), (60, 60, 1.0), sets.mat("vx_under", "#2a1d1c", 0.9))
    for ix in range(-9, 9):
        y = -8.0 - rng.uniform(0, 2)
        while y < 16.0:
            length = rng.uniform(3.0, 5.0)
            batch.box((ix + 0.5, y + length / 2, -0.06), (0.95, length - 0.06, 0.12), rng.choice(planks))
            y += length
    batch.build()
    _wall("loft_back", rng, [(x + 0.5, z + 0.5) for x in range(-12, 12) for z in range(0, 22)], "y", -7.2, walls)
    for name, x, nx in (("loft_left", 10.2, -1), ("loft_right", -10.2, 1)):
        obs = _wall(name, rng, [(y + 0.5, z + 0.5) for y in range(-7, 9) for z in range(0, 22)], "x", x, walls)
        sets.cutaway(obs, (x, 0, 0), (nx, 0, 0))
    batch = sets.Batch("loft_wood")
    for x in (-7.0, 7.0):
        batch.box((x, -6.75, 5.0), (0.5, 0.5, 10.0), dark)
    batch.box((0, -6.7, 10.2), (20.0, 0.6, 0.6), dark)
    batch.box((0, -3.0, 11.0), (20.0, 0.5, 0.5), dark)
    batch.build()

    # round window: a ring of cubes around a cold dawn sky
    sky = sets.emit_mat("vx_win_sky", "#8fb6f5", 1.5)
    frame = sets.mat("vx_win_frame", "#3c2a24", 0.7)
    batch = sets.Batch("loft_window")
    wx, wz = 4.6, 6.6
    for i in range(-5, 6):
        for k in range(-5, 6):
            d = (i * i + k * k) ** 0.5
            if d <= 4.2:
                batch.box((wx + i * 0.45, -6.95, wz + k * 0.45), (0.45, 0.1, 0.45), sky)
            elif d <= 5.3:
                batch.box((wx + i * 0.45, -6.85, wz + k * 0.45), (0.45, 0.3, 0.45), frame)
    batch.box((wx, -6.82, wz), (0.18, 0.2, 3.9), frame)
    batch.box((wx, -6.82, wz), (3.9, 0.2, 0.18), frame)
    batch.build(shadows=False)
    _light((4.4, -5.2, 6.4), 230.0, (0.55, 0.72, 1.0), 1.4)

    # chalk drawing: a tall boy holding the string, a small girl, their kite
    chalk = sets.emit_mat("vx_chalk", "#f4efe2", 0.75)
    batch = sets.Batch("loft_chalk")

    def px(cells):
        for cx, cz in cells:
            batch.box((-3.6 - cx * 0.22, -6.98, 4.6 + cz * 0.22), (0.2, 0.05, 0.2), chalk)

    px([(-6, 4), (-5, 4), (-6, 3), (-5, 3)] + [(-6, k) for k in range(-3, 3)] + [(-5, k) for k in range(0, 3)]
       + [(-7, -4), (-7, -5), (-5, -4), (-5, -5), (-4, 1), (-3, 1)])
    px([(-1, 0), (0, 0), (-1, -1), (0, -1), (-1, -2), (-1, -3), (0, -2), (-2, -4), (0, -4), (-2, -1), (-2, 1)])
    px([(5, 8), (4, 7), (6, 7), (3, 6), (7, 6), (4, 5), (6, 5), (5, 4), (5, 7), (5, 6), (5, 5)])
    px([(i, int(1 + i * 0.6)) for i in range(-2, 5)])
    batch.build(shadows=False)

    # two straw beds pushed close, patchwork quilts
    straw = sets.mat("vx_straw", "#d8b45a", 0.95)
    quilt = [sets.mat("vx_quilt%d" % i, c, 0.95) for i, c in enumerate(("#c65b4e", "#5f8a9c", "#e3b35b", "#7d9a5f", "#9a6f99"))]
    batch = sets.Batch("loft_beds")
    batch.box((0, -0.4, 0.18), (9.6, 5.4, 0.36), straw)
    for ix in range(8):
        for iy in range(5):
            batch.box((-3.85 + ix * 1.1, -2.6 + iy * 1.1, 0.44), (1.06, 1.06, 0.16), quilt[(ix * 2 + iy * 3) % 5])
    for x in (-3.0, 3.0):
        batch.box((x, -3.3, 0.85), (2.6, 1.0, 0.6), sets.mat("vx_pillow", "#f1e6cf", 0.95))
    batch.build()

    # crate and oil lamp
    batch = sets.Batch("loft_crate")
    batch.box((-6.6, -4.6, 0.8), (1.8, 1.8, 1.6), planks[1])
    batch.box((-6.6, -4.6, 1.75), (0.8, 0.8, 0.3), dark)
    batch.box((-6.6, -4.6, 2.2), (0.55, 0.55, 0.6), sets.emit_mat("vx_flame", "#ffb347", 4.0))
    batch.box((-6.6, -4.6, 2.65), (0.8, 0.8, 0.25), dark)
    batch.build()
    _light((-6.3, -3.6, 3.0), 420.0, (1.0, 0.62, 0.28), 0.6)
    _light((0.0, 6.0, 7.0), 260.0, (1.0, 0.86, 0.72), 3.0)            # soft fill from the camera side

    # kite frames and paper hanging from the beams
    paper = [sets.mat("vx_paper%d" % i, c, 0.9) for i, c in enumerate(("#e8776d", "#6fb3c2", "#e9c35a"))]
    batch = sets.Batch("loft_hanging")
    for n, (x, y, z) in enumerate(((-7.5, -4.0, 8.6), (-2.4, -5.0, 9.0), (1.2, -3.2, 9.6), (7.8, -3.6, 8.4))):
        batch.box((x, y, z + 1.2), (0.05, 0.05, 1.8), dark)
        batch.box((x, y, z), (0.12, 0.08, 1.6), dark)
        batch.box((x, y, z + 0.2), (1.2, 0.08, 0.12), dark)
        batch.box((x, y - 0.02, z - 1.2), (0.3, 0.05, 0.3), paper[n % 3])
        batch.box((x + 0.3, y - 0.02, z - 1.7), (0.3, 0.05, 0.3), paper[(n + 1) % 3])
    # the red kite with its yellow tail, leaning by the window
    red = sets.mat("vx_kite", "#e6443c", 0.7, emit=0.08)
    yellow = sets.mat("vx_tail", "#f2c230", 0.8, emit=0.08)
    for k in range(-4, 5):
        width = (5 - abs(k)) * 0.42
        batch.box((7.6, -6.4, 4.2 + k * 0.4), (width, 0.12, 0.4), red)
    for i in range(6):
        batch.box((7.6 + (0.35 if i % 2 else -0.35), -6.35, 2.0 - i * 0.3), (0.3, 0.1, 0.22), yellow)
    batch.build()
