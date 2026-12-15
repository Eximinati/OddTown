"""Calling Street: a frosty cube village at dawn (Voxel style). Terraced houses climb away behind the street, a bell
post, a bread stall, lamps, a washing line with a square-tailed cat, chimney smoke and frost in the air.
Original procedural geometry. The stage is open around the origin; the camera looks toward -Y.
"""
import sets


def _mats(colors, **kw):
    return [sets.mat("vx_%s" % c[1:], c, **kw) for c in colors]


def _house(batch, rng, x, y, base, w, h, wall, roof, lit, dark):
    """Body, stepped pyramid roof, windows and a chimney with smoke, all on a cube grid."""
    batch.box((x, y, base + h / 2), (w, 4.0, h), wall)
    step, width, z = 0.8, w + 0.8, base + h
    while width > 0.5:
        batch.box((x, y, z + step / 2), (width, 4.6, step), roof)
        width -= 1.6
        z += step
    cols = max(1, int((w - 1.0) // 2.0))
    for c in range(cols):
        for row in range(int((h - 1.0) // 2.6)):
            wx = x + (c - (cols - 1) / 2) * 2.0
            wz = base + 1.6 + row * 2.6
            batch.box((wx, y + 2.02, wz), (1.2, 0.08, 1.4), dark)
            batch.box((wx, y + 2.07, wz), (0.9, 0.08, 1.1), lit if rng.random() < 0.4 else dark)
    return z


def build(rng, lk):
    cobbles = _mats(("#8e95a8", "#7f879c", "#9aa1b3", "#868ea2"), rough=0.75)
    snow = sets.mat("vx_snow", "#eef4ff", 0.6, emit=0.12)
    batch = sets.Batch("street")
    batch.box((0, 0, -0.55), (120, 100, 1.0), sets.mat("vx_gap", "#565d72", 0.8))
    for ix in range(-20, 20):
        for iy in range(-9, 14):
            m = snow if rng.random() < 0.07 else rng.choice(cobbles)
            batch.box((ix * 1.2 + 0.6, iy * 1.2 + 0.6, -0.06 + rng.uniform(-0.02, 0.02)), (1.14, 1.14, 0.12), m)
    walls = _mats(("#d9a066", "#c4705c", "#b9c0c9", "#7f9aa8", "#d8c39a", "#a8849c"), rough=0.8)
    roofs = _mats(("#a8463f", "#565a78", "#8f3d55", "#46607a"), rough=0.7)
    lit = sets.emit_mat("vx_winlit", "#ffd27a", 2.0)
    dark = sets.mat("vx_windark", "#3c3a52", 0.4)
    stone = sets.mat("vx_terrace", "#6c6f86", 0.85)
    smoke = sets.mat("vx_smoke", "#c9ccda", 0.9, emit=0.1)
    # three terraces climbing away, each row higher and further
    for row, (y, base) in enumerate(((-13.0, 0.0), (-20.0, 3.2), (-28.0, 7.0))):
        if base:
            batch.box((0, y - 1.0, base / 2), (100, 8.0, base), stone)
        x = -30.0 + row * 2.2
        while x < 30.0:
            w = rng.choice((4.0, 4.8, 5.6))
            top = _house(batch, rng, x + w / 2, y, base, w, rng.choice((3.6, 4.4, 5.2)) - row * 0.3,
                         rng.choice(walls), rng.choice(roofs), lit, dark)
            if rng.random() < 0.55:
                cx, z = x + w / 2 + 1.2, top - 0.6
                batch.box((cx, y, z), (0.8, 0.8, 1.6), stone)
                for i, size in enumerate((0.75, 0.6, 0.45, 0.3)):
                    batch.box((cx + 0.25 * i, y, z + 1.4 + i * 0.95), (size, size, size), smoke)
            x += w + rng.choice((0.6, 1.0))
    wood = sets.mat("vx_wood", "#7a5238", 0.75)
    brass = sets.mat("vx_brass", "#d8a93c", 0.3, spec=0.6)
    # bell post
    batch.box((-8.0, -8.0, 2.6), (0.45, 0.45, 5.2), wood)
    batch.box((-7.2, -8.0, 5.0), (2.0, 0.4, 0.4), wood)
    for i, (w, z) in enumerate(((0.5, 4.55), (0.8, 4.15), (1.1, 3.75))):
        batch.box((-6.5, -8.0, z), (w, w, 0.4), brass)
    # bread stall
    cloth = _mats(("#d9534f", "#f3ead7"), rough=0.85)
    loaf = sets.mat("vx_loaf", "#c98a45", 0.8)
    for dx in (-1.7, 1.7):
        batch.box((8.2 + dx, -8.0, 1.6), (0.3, 0.3, 3.2), wood)
    batch.box((8.2, -7.8, 1.5), (3.9, 1.5, 0.3), wood)
    for i in range(8):
        batch.box((6.45 + i * 0.5, -7.8, 3.35), (0.5, 2.0, 0.3), cloth[i % 2])
    for i in range(5):
        batch.box((6.9 + i * 0.65, -7.6, 1.85), (0.55, 0.8, 0.4), loaf)
    iron = sets.mat("vx_iron", "#3a3d55", 0.5)
    glass = sets.emit_mat("vx_lamp", "#ffcf80", 3.0)
    for x in (-12.0, 12.0):
        batch.box((x, -6.0, 2.4), (0.35, 0.35, 4.8), iron)
        batch.box((x, -6.0, 5.1), (0.9, 0.9, 0.8), glass)
        batch.box((x, -6.0, 5.65), (1.2, 1.2, 0.3), iron)
    # iced trough
    batch.box((-11.0, -3.0, 0.55), (2.8, 1.4, 1.1), stone)
    batch.box((-11.0, -3.0, 1.13), (2.4, 1.0, 0.1), sets.mat("vx_ice", "#bfe4f5", 0.15, spec=0.7))
    # washing line, clothes, and a cat with a square tail
    batch.box((0, -11.4, 8.0), (26.0, 0.06, 0.06), iron)
    for i, c in enumerate(("#e8776d", "#f3ead7", "#6fa3c7", "#d9b44a", "#9a7bb0")):
        x = -10.0 + i * 4.6
        batch.box((x, -11.4, 7.3), (1.1, 0.12, 1.3), sets.mat("vx_cloth%d" % i, c, 0.9))
    fur = sets.mat("vx_cat", "#3b3340", 0.9)
    eye = sets.emit_mat("vx_cateye", "#ffe27a", 2.5)
    batch.box((-2.6, -11.4, 8.45), (1.1, 0.5, 0.6), fur)
    batch.box((-1.9, -11.4, 8.9), (0.6, 0.55, 0.55), fur)
    for dx in (-0.2, 0.2):
        batch.box((-1.9 + dx, -11.4, 9.27), (0.18, 0.2, 0.2), fur)
        batch.box((-1.9 + dx * 0.7, -11.11, 8.95), (0.11, 0.04, 0.11), eye)
    batch.box((-3.35, -11.4, 9.0), (0.3, 0.3, 1.0), fur)
    batch.box((-3.35, -11.4, 9.65), (0.5, 0.5, 0.4), fur)
    # frost in the air
    for _ in range(90):
        batch.box((rng.uniform(-14, 14), rng.uniform(-10, 3), rng.uniform(0.6, 11.0)), (0.07, 0.07, 0.07), snow)
    batch.build()
