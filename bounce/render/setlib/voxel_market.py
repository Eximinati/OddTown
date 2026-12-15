"""Voxel Market (Style 05): a golden-hour cube village with a timber house, a striped fruit stall, lanterns, red
banners, an arched stone bridge, a clock tower and a floating blossom island with a waterfall. Original geometry.
"""
import math

import set_kit


def build(rng, lk):
    s = set_kit.Set("voxmarket", rng)
    s.paving(["#9C8A98", "#AE9BA2", "#8B7A8E", "#B8A6A8"], "#57495F", size=1.7, rough=0.22, jitter=0.25)
    wood, beam = ["#6E4430", "#7C4E36", "#613B2A"], "#4A2D22"
    stonec = ["#A79AA6", "#968A99", "#B7AAB0"]

    # timber house, stall, lantern and vines (picture left)
    s.dx = -3.0
    s.bricks(7.8, 20.0, -11.0, 0.0, 17.0, wood, "#3E261E", w=1.5, h=0.75, depth=1.2)
    for x in (7.8, 11.8, 16.0):
        s.box((x, -10.3, 8.5), (0.7, 0.7, 17.0), beam)
    for z in (6.4, 11.6, 16.4):
        s.box((13.8, -10.2, z), (12.4, 1.0, 0.7), beam)
    for x, z in ((9.8, 8.6), (13.9, 8.6), (13.9, 13.6)):
        s.lit((x, -10.35, z), (1.7, 0.2, 2.0), "#FFC766", 1.7)
        s.box((x, -10.2, z), (0.16, 0.2, 2.1), beam)
        s.box((x, -10.2, z), (1.8, 0.2, 0.16), beam)
    for i in range(12):                                                  # striped awning
        for j in range(5):
            s.box((3.9 + i * 0.62, -10.0 + j * 0.62, 5.9 - j * 0.24), (0.62, 0.66, 0.34), "#C93A3A" if i % 2 else "#F7EAD8")
        s.box((3.9 + i * 0.62, -6.9, 4.4), (0.62, 0.3, 0.45), "#C93A3A" if i % 2 else "#F7EAD8")
    for x in (3.7, 11.0):
        s.box((x, -7.0, 2.4), (0.35, 0.35, 4.8), beam)
    s.bricks(4.0, 10.6, -7.4, 0.0, 1.9, wood, "#3E261E", w=1.1, h=0.48, depth=1.1)
    s.box((7.3, -7.4, 2.0), (6.9, 1.5, 0.24), "#8A5A3C")
    for k, colour in ((0, "#D23B3B"), (1, "#D23B3B"), (2, "#E9B23C")):
        for i in range(7):
            s.box((4.5 + k * 2.1 + (i % 4) * 0.42, -7.2 - (i % 2) * 0.3, 2.35 + (i // 4) * 0.36), (0.38, 0.38, 0.38), colour, rough=0.4)
    for x, z in ((6.2, 8.4), (10.6, 7.4)):
        s.tube([(x, -8.6, z + 1.9), (x, -8.6, z + 0.6)], 0.06, beam)
        s.lit((x, -8.6, z), (0.9, 0.9, 1.1), "#FFD27A", 3.0)
        for dz in (-0.65, 0.65):
            s.box((x, -8.6, z + dz), (1.15, 1.15, 0.22), beam)
    for i in range(70):
        x = rng.uniform(3.5, 13.0)
        drop = rng.uniform(0.0, 3.0) if rng.random() < 0.3 else rng.uniform(0.0, 0.9)
        s.box((x, -8.9 + rng.uniform(-0.5, 0.5), 17.4 - drop * 1.6), (0.55, 0.55, 0.55), rng.choice(("#6FA83C", "#88C24A", "#57903A")))
    for px in (6.0, 9.6):                                                # flower crates
        s.soft((px, -5.6, 0.55), (1.8, 1.3, 1.1), "#8A5A3C")
        for i in range(9):
            x, y, z = px - 0.7 + (i % 3) * 0.7, -5.6 - 0.35 + (i // 3) * 0.35, 1.45 + rng.uniform(0.0, 0.5)
            s.box((x, y, z - 0.2), (0.1, 0.1, 0.4), "#5C8F35")
            s.box((x, y, z + 0.1), (0.34, 0.34, 0.34), rng.choice(("#FFF3E0", "#FFC94F", "#FFF3E0")))

    s.dx = 0.0

    # red-roofed houses and a banner (picture right)
    for x, y, w, h in ((-12.0, -13.0, 7.0, 7.0), (-17.0, -20.0, 6.0, 10.0)):
        s.box((x, y, h / 2), (w, 4.0, h), "#E9D3B8")
        s.box((x, y + 2.05, h / 2), (0.5, 0.2, h), beam)
        s.lit((x + 1.6, y + 2.06, 2.9), (1.4, 0.15, 1.6), "#FFC766", 1.6)
        for i in range(5):
            s.box((x, y, h + 0.35 + i * 0.6), (w + 1.4 - i * 1.4, 5.4 - i * 0.9, 0.62), "#B8433C" if i % 2 else "#C9524A")
    s.cyl((-5.8, -10.5, 0.0), 0.22, 7.6, beam)
    s.banner(-5.8, -10.2, 7.4, 1.9, 4.0, "#B73A40", "#F6DFA8", emblem="plus")
    s.bricks(-9.0, -6.6, -8.4, 0.0, 1.7, stonec, "#6C6070", w=1.0, h=0.55, depth=1.6)

    # bridge, clock tower, floating island
    for x in (-9.6, -3.2, 3.2, 9.6):
        s.bricks(x - 0.9, x + 0.9, -27.0, 0.0, 6.0, stonec, "#6C6070", w=0.9, h=0.6, depth=2.0)
    for x in (-6.4, 0.0, 6.4):
        s.arch(x, -26.6, 4.2, 4.6, 0.9, 2.0, stonec, n=13)
    s.bricks(-16.0, 16.0, -27.2, 7.2, 8.2, stonec, "#6C6070", w=1.4, h=0.5, depth=2.2)
    for i in range(27):
        s.box((-15.6 + i * 1.2, -26.4, 8.6), (0.6, 0.5, 0.8), stonec[i % 3])
    s.cubes((-11.0, -29.0, 9.0), (4.0, 2.0, 1.2), 50, 1.1, ["#6FA83C", "#88C24A", "#57903A"])
    s.cubes((11.0, -29.0, 9.0), (4.0, 2.0, 1.2), 50, 1.1, ["#6FA83C", "#88C24A", "#57903A"])
    tx = -7.4
    s.bricks(tx - 2.4, tx + 2.4, -32.0, 0.0, 19.0, stonec, "#6C6070", w=1.2, h=0.75, depth=4.0)
    s.disc((tx, -29.9, 16.0), 1.75, s.mat("#7C5236"))
    s.disc((tx, -29.85, 16.0), 1.4, s.glow("#FFE3A8", 1.1))
    s.box((tx, -29.8, 16.5), (0.22, 0.05, 1.0), beam)
    s.box((tx + 0.4, -29.8, 16.0), (0.85, 0.05, 0.22), beam)
    for i in range(7):
        s.box((tx, -32.0, 19.4 + i * 0.75), (6.0 - i * 0.9, 5.0 - i * 0.72, 0.78), "#B8433C" if i % 2 else "#C9524A")
    s.tube([(tx, -32.0, 24.4), (tx, -32.0, 27.6)], 0.11, beam)
    s.box((tx - 1.0, -32.0, 27.0), (1.9, 0.12, 0.9), "#D2453F")
    ix, iy, iz = 2.6, -52.0, 22.0
    for i, (w, z) in enumerate(((13.0, 0.0), (10.5, -1.6), (8.0, -3.2), (5.5, -4.8), (3.0, -6.4))):
        s.box((ix, iy, iz + z), (w, 6.0 - i * 0.8, 1.7), stonec[i % 3])
        s.cubes((ix, iy + 1.5, iz + z), (w / 2, 2.0, 0.9), 26, 1.0, stonec)
    s.cubes((ix, iy, iz + 1.3), (6.6, 2.6, 0.6), 70, 1.0, ["#6FA83C", "#88C24A"])
    s.box((ix, iy, iz + 3.8), (1.6, 1.4, 5.0), "#7C5236")
    for c, spread, n in (((ix, iy, iz + 7.8), (4.6, 2.6, 2.2), 170), ((ix - 3.4, iy, iz + 6.0), (2.2, 1.6, 1.4), 45), ((ix + 3.4, iy, iz + 6.2), (2.2, 1.6, 1.4), 45)):
        s.cubes(c, spread, n, 1.05, ["#F6A8C8", "#FBC2DA", "#EC8FB7"])
    for i in range(3):
        s.lit((ix + 1.2 + i * 0.55, iy + 3.3, iz - 7.0), (0.5, 0.2, 14.0), ("#BEEBFF", "#E4F7FF", "#9ADCFF")[i], 1.15)
    s.cubes((ix + 1.8, iy + 3.5, iz - 14.4), (1.8, 0.6, 0.8), 24, 0.7, ["#EAF9FF", "#CDEEFF"])
    for x, z, sc in ((-12, 30, 1.4), (13, 28, 1.6), (-6, 17, 0.8), (11, 14, 0.9)):
        s.cloud(x, -60.0, z, sc, "#FFEFF2")

    # pink flowers near the camera
    for px, py in ((5.6, 4.6), (-5.8, 4.2), (6.8, 1.8)):
        for i in range(6):
            x, y, z = px + rng.uniform(-0.8, 0.8), py + rng.uniform(-0.6, 0.6), rng.uniform(0.5, 1.2)
            s.box((x, y, z / 2), (0.14, 0.14, z), "#5C8F35")
            for dx, dz in ((0.2, 0), (-0.2, 0), (0, 0.2), (0, -0.2)):
                s.box((x + dx, y, z + dz), (0.22, 0.22, 0.22), "#F79BC0")
            s.box((x, y + 0.06, z), (0.2, 0.2, 0.2), "#F6C445")
    for _ in range(40):
        s.box((rng.uniform(-8, 8), rng.uniform(-6, 9), 0.03), (0.22, 0.22, 0.04), "#F5A3C4")
    s.build()
