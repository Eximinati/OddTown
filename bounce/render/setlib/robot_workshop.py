"""Robot Workshop (Style 04): an open workshop at dusk with a tool wall, a hologram blueprint, a ceiling arm and
crates, looking out on a city of lit towers, a ring track, flying cars and orange banners. Original geometry.
"""
import math

import set_kit


def build(rng, lk):
    s = set_kit.Set("workshop", rng)
    s.paving(["#3A3A46", "#41404C", "#35353F"], "#1C1B22", size=3.4, rough=0.16)
    for x, y, w, h, yaw in ((-6.0, 1.0, 0.3, 14.0, 8), (6.6, -3.0, 0.3, 16.0, -6), (0.0, -10.5, 18.0, 0.3, 0), (8.0, 7.0, 6.0, 0.3, 0)):
        s.box((x, y, 0.012), (w, h, 0.02), "#D9A23A", yaw=yaw, rough=0.4)
    metal, dark = "#4A4750", "#25232B"
    s.dx = -4.4

    # workshop (picture left): back panel, pegboard of tools, bench, hologram, crates, ceiling arm
    s.box((13.0, -10.6, 8.0), (15.0, 0.8, 16.0), "#3B3740")
    for x in (5.8, 20.0):
        s.box((x, -10.0, 8.0), (0.7, 1.4, 16.0), dark)
    s.box((10.0, -10.1, 6.6), (6.4, 0.2, 3.6), "#8A7458")
    for i in range(8):
        x = 7.3 + i * 0.75
        length = 1.3 + (i % 3) * 0.35
        s.tube([(x, -9.9, 7.9), (x, -9.9, 7.9 - length)], 0.09, "#C7CBD4" if i % 2 else "#B35B35", rough=0.3, spec=0.7)
        s.tube([(x + math.cos(a) * 0.2, -9.9, 8.0 + math.sin(a) * 0.2) for a in (math.radians(40 + k * 28) for k in range(10))], 0.07, "#C7CBD4", rough=0.3)
    s.lit((10.0, -9.8, 8.9), (6.2, 0.3, 0.22), "#FFD9A0", 3.2)
    s.point((10.0, -8.4, 8.4), (1.0, 0.76, 0.48), 380.0)
    s.soft((9.6, -8.4, 2.7), (7.4, 2.2, 0.34), "#77604C")
    s.soft((9.6, -8.5, 1.25), (7.0, 1.9, 2.5), metal)
    for i in range(3):
        s.box((7.4 + i * 2.2, -7.5, 1.3), (1.9, 0.06, 1.7), "#5A5661")
        s.box((7.4 + i * 2.2, -7.45, 1.8), (0.9, 0.06, 0.14), "#C7CBD4")
    for i in range(12):
        s.soft((6.8 + i * 0.5 + rng.uniform(-0.1, 0.1), -8.3, 3.15), (0.34, 0.6, 0.55 + rng.uniform(0, 0.5)), rng.choice(("#7C6E62", "#B35B35", "#57616E")))
    hx, hz = 9.8, 4.6
    s._batch.box((hx, -7.9, hz), (4.6, 0.04, 2.7), s.glow("#2FB8E0", 0.8, 0.30))
    for dx, dz, w, h in ((0, 1.36, 4.7, 0.07), (0, -1.36, 4.7, 0.07), (-2.32, 0, 0.07, 2.75), (2.32, 0, 0.07, 2.75)):
        s.lit((hx + dx, -7.85, hz + dz), (w, 0.04, h), "#7FEBFF", 2.0)
    for cx, cz, r in ((hx + 1.0, hz + 0.35, 0.55), (hx - 1.0, hz + 0.55, 0.24)):
        s.glowtube([(cx + math.cos(a) * r, -7.8, cz + math.sin(a) * r) for a in (math.tau * i / 20 for i in range(21))], 0.035, "#B5F4FF")
    for pts in ([(hx + 0.6, -0.2), (hx + 0.4, -1.1), (hx + 1.6, -1.1), (hx + 1.4, -0.2)], [(hx - 1.0, 0.3), (hx - 1.0, -0.9)], [(hx - 1.5, 0.0), (hx - 0.5, 0.0)]):
        s.glowtube([(x, -7.8, hz + z) for x, z in pts], 0.035, "#B5F4FF")
    for i in range(4):
        s.lit((hx - 1.6, -7.8, hz - 0.45 - i * 0.2), (0.7 - (i % 2) * 0.25, 0.03, 0.06), "#B5F4FF", 1.6)
    for x, y, z, w in ((11.6, -5.0, 0.75, 2.6), (11.6, -5.0, 2.0, 2.0), (8.6, -6.0, 0.6, 1.8)):
        s.soft((x, y, z), (w, 1.7, 1.5 if z < 1 else 1.0), "#C46A2C")
        for dx in (-w / 3, w / 3):
            s.box((x + dx, y + 0.88, z), (0.22, 0.06, 1.3 if z < 1 else 0.9), dark)
    s.tube([(11.0, -9.0, 16.0), (10.4, -8.0, 13.2), (8.2, -8.0, 12.2), (7.2, -7.8, 10.8)], 0.42, "#C2702F", sides=10)
    for at, r in (((10.4, -8.0, 13.2), 0.75), ((8.2, -8.0, 12.2), 0.65), ((7.2, -7.8, 10.8), 0.5)):
        s.ball(at, (r, r, r), "#4A4750", rough=0.3)
    for side in (-1, 1):
        s.tube([(7.2, -7.8, 10.6), (7.2 + side * 0.75, -7.8, 9.8), (7.2 + side * 0.35, -7.8, 9.0)], 0.16, "#3A3840")
    s.box((8.0, -7.0, 16.6), (26.0, 3.0, 1.2), dark)                      # overhead beam and hanging cables
    for x0, x1, z in ((-9.0, -1.0, 15.0), (-3.0, 7.0, 14.2), (4.0, 13.0, 15.2)):
        s.tube([(x0, -8.0, 16.2), ((x0 + x1) / 2, -8.0, z), (x1, -8.0, 16.2)], 0.14, "#17161C")

    s.dx = 0.0

    # railing, street furniture and the city
    for x in range(-18, 6, 2):
        s.cyl((float(x), -16.0, 0.0), 0.14, 2.2, metal, sides=8)
    for z in (1.4, 2.2):
        s.tube([(-19.0, -16.0, z), (4.0, -16.0, z)], 0.11, "#5A5661")
    for x, y in ((-6.4, -7.5), (-9.0, -15.0)):
        s.cyl((x, y, 0.0), 0.17, 8.0, dark, sides=10)
        s.box((x + 0.7, y, 8.0), (1.8, 0.5, 0.22), dark)
        s.lit((x + 1.2, y, 7.82), (0.8, 0.4, 0.12), "#FFCE8A", 4.0)
    for x, y, z in ((-7.2, -9.0, 8.4), (-9.8, -14.0, 7.0)):
        s.cyl((x - 0.7, y, 0.0), 0.12, z + 0.4, dark, sides=8)
        s.banner(x, y, z, 1.2, 3.8, "#D8702C", "#F2A65A", emblem="none")
    for x, y in ((-6.6, -3.0), (-8.6, -6.0)):
        s.soft((x, y, 0.9), (1.6, 1.6, 1.8), metal)
        s.lit((x + 0.4, y + 0.82, 1.1), (0.4, 0.05, 0.9), "#FFC36B", 3.0)
    towers = ((-20, -62, 7, 34), (-11, -72, 6, 46), (-3, -84, 8, 56), (6, -68, 6, 30), (-28, -76, 8, 40), (16, -80, 9, 38), (-15, -50, 5, 18), (2, -52, 4, 16))
    for x, y, w, h in towers:
        s.box((x, y, h / 2), (w, w * 0.6, h), rng.choice(("#2F2B47", "#383355", "#2A2740")))
        s.box((x, y, h + 1.5), (w * 0.55, w * 0.4, 3.0), "#2F2B47")
        s.box((x, y, h + 6.0), (0.3, 0.3, 6.0), "#4A4466")
        for dx in (-w * 0.32, w * 0.18):
            s.lit((x + dx, y + w * 0.31, h * 0.55), (0.28, 0.1, h * 0.72), rng.choice(("#5FD9FF", "#7FB8FF", "#FF9F5A")), 1.8)
        for _ in range(int(h * 0.8)):
            s.lit((x + rng.uniform(-w * 0.45, w * 0.45), y + w * 0.31, rng.uniform(1.0, h - 1.0)), (0.5, 0.06, 0.3), rng.choice(("#FFD08A", "#8FE0FF")), 1.2)
    cx, cy, cz, r = -8.0, -56.0, 29.0, 9.0
    ring = [(cx + math.cos(a) * r, cy + math.sin(a) * r * 0.55, cz + math.sin(a) * r * 0.20) for a in (math.tau * i / 40 for i in range(41))]
    s.tube(ring, 0.85, "#4A4466")
    s.glowtube([(x, y + 0.5, z - 0.75) for x, y, z in ring], 0.20, "#FFAE5C")
    for i, z in enumerate((9.0, 17.0)):
        deck = [(x, -40.0 - i * 6, z + math.sin((x + i * 9) / 11.0) * 2.2) for x in range(-30, 9, 4)]
        s.tube(deck, 0.75, "#35314C")
        s.glowtube([(x, y + 0.8, zz - 0.3) for x, y, zz in deck], 0.16, "#FFB566" if i == 0 else "#68DCFF")
        for x, y, zz in deck[1::3]:
            s.box((x, y - 0.6, zz / 2), (1.0, 1.0, zz), "#2B2840")
    for x, y, z in ((-12.0, -34.0, 24.0), (-2.0, -44.0, 14.0), (8.0, -60.0, 36.0)):
        s.ball((x, y, z), (2.2, 1.1, 0.6), "#55516E", rough=0.25)
        s.ball((x, y, z + 0.45), (1.0, 0.7, 0.45), "#8FD8F0", rough=0.1, emit=0.5)
        for dx in (-1.6, 1.6):
            s.lit((x + dx, y + 0.6, z - 0.35), (0.8, 0.2, 0.2), "#6FE6FF", 3.0)
    s.build()
    haze = set_kit.Set("steam", rng)
    for x, y in ((-6.0, -11.0), (-2.0, -14.0), (5.0, -12.0), (-9.0, -4.0), (7.6, -3.0)):
        for _ in range(7):
            haze._batch.box((x + rng.uniform(-2, 2), y + rng.uniform(-1, 1), rng.uniform(0.1, 0.9)), (rng.uniform(1.0, 2.6), 0.02, rng.uniform(0.3, 0.8)), haze.glow("#B7A9C8", 0.6, 0.07))
    haze.build(shadows=False)
