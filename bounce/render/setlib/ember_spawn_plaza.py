"""Ember Spawn Plaza: stone courtyard beside a stylized molten amber-orange lava trench."""
import set_kit


def build(rng, lk):
    s = set_kit.Set("ember_plaza", rng)

    # Main stone courtyard floor (safe platform)
    s.box((1.5, 0.0, -0.35), (16.5, 24.0, 0.7), "#8C939E")
    # Flagstone paving tiles for texture and scale
    for ix in range(-5, 9, 2):
        for iy in range(-10, 11, 2):
            tone = rng.choice(("#949BA6", "#858C97", "#9CA3AE"))
            s.box((ix, iy, 0.01), (1.88, 1.88, 0.03), tone)

    # Pale stone curb along the lava edge (x = -6.75)
    s.box((-6.5, -2.0, 0.14), (0.6, 20.0, 0.28), "#C8CCD4")

    # Sunken lava trench on the front-left (stylized warm amber-orange, never neon)
    s.box((-11.5, -2.0, -0.9), (9.4, 24.0, 0.4), "#C2410C")
    s.lit((-11.5, -2.0, -0.68), (9.2, 23.8, 0.08), "#F97316", 1.35)
    # Warm amber lava rocks / crust islands for visual breakup
    for lx, ly, lw in ((-9.2, -5.0, 1.4), (-10.8, 1.0, 1.8), (-8.5, 4.5, 1.2)):
        s.box((lx, ly, -0.55), (lw, lw * 0.9, 0.25), "#574942")

    # Respawn pad (centre back: raised circular stone dais with warm brass rim)
    s.cyl((0.0, 6.5, 0.0), 2.4, 0.22, "#737A84", sides=28)
    s.cyl((0.0, 6.5, 0.22), 2.1, 0.06, "#C99A3B", sides=28)
    s.cyl((0.0, 6.5, 0.25), 1.65, 0.05, "#A3AAB4", sides=28)

    # Tall carved stone pillar (left middle) with brass bands
    s.box((-4.2, 2.2, 0.15), (1.8, 1.8, 0.3), "#757C87")
    s.box((-4.2, 2.2, 3.0), (1.45, 1.45, 5.4), "#8E95A0")
    s.box((-4.2, 2.2, 1.5), (1.55, 1.55, 0.22), "#B88B32")
    s.box((-4.2, 2.2, 4.6), (1.55, 1.55, 0.22), "#B88B32")
    s.box((-4.2, 2.2, 5.85), (1.8, 1.8, 0.3), "#757C87")

    # Wooden & dark-iron lobby bench (right middle)
    for bx in (4.8, 6.2):
        s.box((bx, 1.5, 0.35), (0.16, 1.0, 0.7), "#334155")
    s.box((5.5, 1.5, 0.74), (2.2, 1.05, 0.14), "#9A6842")
    s.box((5.5, 1.95, 1.25), (2.2, 0.14, 0.75), "#9A6842")

    # Grand stone archway gate (right back)
    s.box((4.4, 8.2, 2.6), (1.1, 1.2, 5.2), "#858C97")
    s.box((7.6, 8.2, 2.6), (1.1, 1.2, 5.2), "#858C97")
    s.box((6.0, 8.2, 5.5), (4.6, 1.35, 1.0), "#767D88")
    s.box((6.0, 8.2, 6.2), (3.4, 1.1, 0.5), "#B88B32")

    # Wooden lobby signpost (right back near path)
    s.cyl((3.2, 7.6, 0.0), 0.12, 2.6, "#7A4F35", sides=10)
    s.box((3.2, 7.55, 2.15), (1.6, 0.12, 0.9), "#B5835A")

    # Warm amber bounce light from the lava trench
    s.point((-7.5, -3.0, 1.6), "#FB923C", 320.0, 2.5)
    s.point((0.0, 6.5, 3.2), "#FDE68A", 180.0, 2.0)

    s.build()
