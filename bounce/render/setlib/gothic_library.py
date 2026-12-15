"""Gothic Library (Style 06): a dusk-lit hall with tall pointed windows, an evidence board with red string, a lamp
desk with an armillary sphere, a stone staircase, a gold-leaf banner and red maple leaves. Original geometry.
"""
import math

import set_kit


def build(rng, lk):
    s = set_kit.Set("library", rng)
    sets_floor = ["#6A566C", "#7E6980"]
    for ix in range(-9, 10):
        for iy in range(-11, 8):
            s.box((ix * 2.2, iy * 2.2, -0.05), (2.17, 2.17, 0.08), sets_floor[(ix + iy) % 2], rough=0.14, spec=0.6)
    s.box((0, -6, -0.2), (90, 90, 0.2), "#2C2234")
    wall, stone = ["#4E4257", "#574A61", "#473B50"], ["#8A7B8E", "#7A6C80", "#94859A"]

    # back wall with three tall pointed windows
    s.box((0, -24.0, 13.0), (44.0, 0.8, 27.0), "#3A3044")
    for wx, w, h in ((8.2, 5.2, 14.0), (1.6, 4.4, 15.5), (-10.4, 4.6, 12.0)):
        base = 6.0
        for i, colour in enumerate(("#E8A7B4", "#D4A0C6", "#B99AD6", "#9C93D8", "#8B8AD0")):
            s.lit((wx, -23.5, base + h * (i + 0.5) / 6.4), (w, 0.1, h / 6.2), colour, 1.0)
        top = base + h * 5 / 6.4
        for side in (-1, 1):
            s.tube([(wx + side * (w / 2), -23.2, base), (wx + side * (w / 2), -23.2, top), (wx + side * w * 0.36, -23.2, top + w * 0.45),
                    (wx, -23.2, top + w * 0.78)], 0.26, "#8A7B8E")
            s.lit((wx + side * w * 0.2, -23.46, top + w * 0.14), (w * 0.4, 0.1, w * 0.34), "#8B8AD0", 1.0)
        s.lit((wx, -23.46, top + w * 0.42), (w * 0.3, 0.1, w * 0.3), "#8B8AD0", 1.0)
        for x in (-w / 6, w / 6):
            s.tube([(wx + x, -23.15, base), (wx + x, -23.15, top + w * 0.3)], 0.09, "#4A3E55")
        for z in (base + h * 0.28, base + h * 0.56, top):
            s.tube([(wx - w / 2, -23.15, z), (wx + w / 2, -23.15, z)], 0.09, "#4A3E55")
        s.box((wx, -23.1, base - 0.3), (w + 1.2, 1.0, 0.6), "#8A7B8E")
    for x in (-7.2, -2.2, 4.9, 11.6):
        s.cyl((x, -22.6, 0.0), 0.55, 20.0, "#5D5068", sides=12)
        s.cyl((x, -22.6, 0.0), 0.85, 0.8, "#776880", sides=12)

    # gallery, staircase and arch (picture right)
    s.box((-9.5, -19.0, 8.9), (11.0, 3.0, 0.6), "#6B5C72")
    for i in range(12):
        s.cyl((-14.4 + i * 0.9, -17.6, 9.2), 0.16, 1.5, "#83748A", sides=8)
    s.box((-9.5, -17.6, 10.9), (11.0, 0.5, 0.35), "#8A7B8E")
    for i in range(10):
        y, z = -12.0 - i * 0.75, 0.2 + i * 0.36
        s.box((-6.6, y, z / 2 + 0.1), (6.6, 0.8, z + 0.2), stone[i % 3], rough=0.35)
        if i % 2 == 0:
            s.cyl((-3.5, y, z + 0.2), 0.14, 1.7, "#8A7B8E", sides=8)
    s.tube([(-3.5, -12.0, 2.1), (-3.5, -18.8, 5.4)], 0.2, "#94859A")
    s.cyl((-3.4, -11.3, 0.0), 0.45, 2.6, "#7A6C80", sides=8)
    s.arch(-7.6, -18.0, 7.0, 6.4, 0.7, 1.4, stone, n=17, pointed=0.35)
    for x in (-10.8, -4.4):
        s.box((x, -18.0, 5.4), (0.8, 1.4, 3.6), "#7A6C80")

    # banner and wall lanterns
    s.banner(-5.4, -13.5, 13.6, 2.2, 6.2, "#7A2E46", "#D7B46A", emblem="leaf")
    for x, y, z in ((-3.0, -21.8, 7.6), (4.9, -21.8, 8.2), (-12.8, -12.0, 6.5)):
        s.box((x, y - 0.3, z), (0.3, 0.6, 0.2), "#2B2028")
        s.lit((x, y, z - 0.45), (0.45, 0.45, 0.65), "#FFC877", 3.2)
        s.box((x, y, z - 0.02), (0.65, 0.65, 0.14), "#2B2028")
        s.point((x, y + 0.8, z - 0.4), (1.0, 0.66, 0.36), 260.0)

    # evidence board, lamp desk, armillary sphere, books (picture left)
    s.dx = -3.6
    s.box((9.6, -9.6, 6.4), (8.6, 0.4, 6.6), "#4A2E2A")
    s.box((9.6, -9.34, 6.4), (8.0, 0.14, 6.0), "#8E6E54")
    pins = []
    for x, z, w, h, c, ang in ((6.9, 7.9, 1.7, 2.1, "#E9DCC2", -4), (9.2, 7.7, 2.3, 2.6, "#DCCDB0", 3), (12.0, 8.0, 1.6, 2.0, "#E9DCC2", -6),
                               (7.0, 5.1, 1.6, 2.2, "#D8C7A8", 5), (9.6, 4.6, 2.0, 1.6, "#E9DCC2", -3), (12.2, 5.2, 1.7, 2.1, "#DCCDB0", 4)):
        s.box((x, -9.18, z), (w, 0.05, h), c)
        if w < 1.8:
            s.box((x, -9.14, z + 0.2), (w * 0.72, 0.03, h * 0.55), "#6E5F66")
            for i in range(3):
                s.box((x - w * 0.2 + i * w * 0.2, -9.11, z + 0.1), (0.16, 0.02, h * 0.3 + (i % 2) * 0.25), "#4A3E46")
        else:
            for i in range(9):
                s.tube([(x - w * 0.42 + rng.uniform(0, 0.4), -9.12, z - h * 0.35 + i * h * 0.085), (x + w * 0.42 - rng.uniform(0, 0.4), -9.12, z - h * 0.35 + i * h * 0.085 + rng.uniform(-0.2, 0.2))], 0.02, "#9A8570", sides=5)
        pins.append((x, z + h / 2 - 0.15))
    for a, b in ((0, 1), (1, 2), (1, 3), (1, 4), (2, 5), (3, 4), (4, 5)):
        s.tube([(pins[a][0], -9.05, pins[a][1]), (pins[b][0], -9.05, pins[b][1])], 0.025, "#B22F3A", sides=5)
    for x, z in pins:
        s.ball((x, -9.02, z), (0.13, 0.11, 0.13), "#C43B45")
    s.soft((9.4, -7.2, 2.55), (7.0, 2.4, 0.3), "#6B3F30")
    for dx in (-3.0, 3.0):
        s.soft((9.4 + dx, -7.2, 1.2), (0.5, 1.9, 2.4), "#54301F")
    s.box((9.4, -5.98, 1.9), (2.2, 0.08, 1.5), "#7A2E46")
    s.cyl((9.6, -7.0, 2.7), 0.45, 0.18, "#B08A45", rough=0.3, spec=0.7)
    s.cyl((9.6, -7.0, 2.85), 0.10, 1.2, "#B08A45", rough=0.3, spec=0.7)
    s.cyl((9.6, -7.0, 4.0), 1.0, 0.55, "#C49B50", r2=0.35, rough=0.3, spec=0.7)
    s.lit((9.6, -7.0, 3.98), (1.2, 1.2, 0.08), "#FFE0A0", 3.4)
    s.point((9.6, -6.2, 3.7), (1.0, 0.72, 0.40), 420.0)
    for rot in ((0, 0), (60, 0), (-60, 0)):
        pts = [(6.9 + math.cos(a) * 0.95 * math.cos(math.radians(rot[0])), -7.0 + math.cos(a) * 0.95 * math.sin(math.radians(rot[0])), 4.1 + math.sin(a) * 0.95)
               for a in (math.tau * i / 24 for i in range(25))]
        s.tube(pts, 0.06, "#C49B50", rough=0.3, spec=0.7)
    s.tube([(6.9 + math.cos(a) * 0.95, -7.0 + math.sin(a) * 0.95, 4.1) for a in (math.tau * i / 24 for i in range(25))], 0.06, "#C49B50")
    s.ball((6.9, -7.0, 4.1), (0.24, 0.24, 0.24), "#C49B50", rough=0.3)
    s.cyl((6.9, -7.0, 2.7), 0.35, 0.45, "#B08A45")
    s.dx = 0.0
    for px, py, pz, n in ((8.0, -7.0, 2.7, 3), (4.6, 3.4, 0.0, 4), (7.6, -4.0, 0.0, 5)):
        for i in range(n):
            s.soft((px + rng.uniform(-0.15, 0.15), py, pz + 0.22 + i * 0.42), (2.0 - (i % 2) * 0.25, 1.3, 0.36), rng.choice(("#6B2F35", "#54382A", "#7A4A33", "#43334F")))
            s.box((px, py + 0.66, pz + 0.22 + i * 0.42), (1.7, 0.03, 0.22), "#E6D5B4")

    # red maple leaves: a bough by the window and a few on the floor
    reds = ["#8E2430", "#A8323A", "#74202E", "#BC4536"]
    s.dx = -4.0
    s.tube([(15.0, -12.0, 14.0), (11.0, -11.0, 12.6), (8.0, -10.5, 12.0), (6.4, -10.5, 11.2)], 0.22, "#3B241F")
    for _ in range(190):
        x, z = rng.uniform(6.0, 13.5), rng.uniform(9.8, 14.0)
        s.box((x, -10.5 + rng.uniform(-0.6, 0.6), z + (x - 6) * 0.1), (0.46, 0.08, 0.30), rng.choice(reds), yaw=rng.uniform(-60, 60))
    s.dx = 0.0
    for _ in range(46):
        s.box((rng.uniform(-9, 9), rng.uniform(-8, 9), 0.02), (0.42, 0.28, 0.03), rng.choice(reds), yaw=rng.uniform(0, 180))
    s.build()
