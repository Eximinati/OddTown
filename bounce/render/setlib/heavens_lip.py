"""Heaven's Lip: a narrow spur of bare rock jutting east over the Cloud Sea, a broken stone gate arch with faded
prayer ribbons at its root, one crooked pine at the tip and a waterfall pouring off beside it. Original geometry.
"""
import math

import backdrop
import murim_kit as M
import set_kit


def build(rng, lk):
    s = set_kit.Set("hlip", rng)
    backdrop.add("storm", floor="#6b4784")
    top = ("#8B7F96", "#7C7088", "#988BA2")
    s.box((0.0, -1.0, -1.1), (15.0, 23.0, 2.1), "#5E5270", rough=0.95)
    y = -12.5
    while y < 10.5:                                                     # cracked rock slabs
        x = -7.2
        while x < 7.0:
            w, d = rng.uniform(1.6, 3.4), 2.4
            s.box((x + w / 2, y + d / 2, -0.03 + rng.uniform(0, 0.03)), (w - 0.14, d - 0.14, 0.1), rng.choice(top), rough=0.7, yaw=rng.uniform(-3, 3))
            x += w
        y += 2.4
    for _ in range(150):                                                # ragged edges and the rock below
        side = rng.choice((-1, 1, 0))
        px = side * rng.uniform(7.0, 8.6) if side else rng.uniform(-8, 8)
        py = rng.uniform(-13.0, 9.0) if side else rng.uniform(-14.4, -12.6)
        r = rng.uniform(0.4, 1.3)
        h = rng.uniform(1.0, 9.0)
        s.cyl((px, py, -h + rng.uniform(-0.6, 0.25)), r * 0.45, h, rng.choice(("#5E5270", "#514763", "#6C5F7C")), r2=r, sides=6, rough=0.95)
    # the broken gate at the root (picture left), with its faded ribbons
    for dx, h in ((0.0, 7.4), (4.2, 4.6)):
        M.pillar(s, 6.6 - dx * 0.25, -3.0 - dx, 0.0, h, r=0.5, color="#8D8494")
    s.tube([(6.6, -3.0, 7.4), (6.0, -5.0, 7.2), (5.7, -6.0, 6.1)], 0.4, "#8D8494", sides=8)
    for i in range(16):
        u = i / 16
        x, yy, z = 6.6 - u * 0.9, -3.0 - u * 3.2, 7.1 - u * 1.2
        ribbon = rng.choice(("#C8556A", "#D9B25A", "#5C8FB0", "#B9B0C8"))
        s.tube([(x, yy, z), (x - 0.5, yy + 0.2, z - 0.8), (x - 1.3, yy + 0.3, z - 0.9 - rng.random())], [0.09, 0.07, 0.02], ribbon, sides=5)
    # one crooked pine at the tip
    s.tube([(-5.6, -11.0, 0.0), (-6.3, -11.2, 2.0), (-5.4, -11.4, 3.6), (-6.6, -11.4, 5.2)], [0.55, 0.42, 0.3, 0.18], "#43302E", sides=8)
    for x, z, rx in ((-6.9, 5.3, 2.0), (-4.6, 4.3, 1.5), (-7.6, 3.6, 1.2)):
        for dz, f in ((0.0, 1.0), (0.42, 0.72), (0.76, 0.42)):
            s.ball((x, -11.3, z + dz), (rx * f, rx * f * 0.8, 0.32), "#35594F", rough=0.95, sides=10)
    # the waterfall pouring off beside it
    s.cyl((-9.6, -8.0, -1.0), 1.4, 1.4, "#514763", r2=1.6, sides=8, rough=0.95)
    for k in range(5):
        x = -10.2 + k * 0.32
        s.glowtube([(x, -7.4, 0.4), (x - 0.2, -6.9, -0.2), (x - 0.35, -6.7, -5.0), (x - 0.5, -6.6, -14.0)], 0.16, "#CBD8FF", 0.9)
    M.fallen_petals(s, 70, x=(-7, 7), y=(-10, 9), colors=("#D9749F", "#E98FB8"))
    for x in (-6.0, 6.0):
        s.point((x, 9.0, 4.5), "#FFC0A0", 200.0, 2.0)
    M.merge(s)
    s.build()
