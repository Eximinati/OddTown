"""Fantasy Market (Style 03): a cobbled market street with a stone arch hung with wisteria, gold-tree banners, awning
stalls and lamp posts, and a white castle on a cliff with waterfalls and aqueducts behind. Original geometry.
"""
import math

import set_kit


def build(rng, lk):
    s = set_kit.Set("fmarket", rng)
    s.paving(["#B9A9A8", "#A89795", "#C7B7B2", "#9C8C90"], "#5F5058", size=1.15, rough=0.55, jitter=0.35)
    stone, mortar = ["#CDBEB4", "#BFAFA8", "#D9CCC0"], "#8E8088"
    wood = "#6B4532"

    # stone arch with wisteria and a banner (picture left)
    s.dx = -3.2
    s.bricks(10.0, 20.0, -11.0, 0.0, 15.0, stone, mortar, w=1.7, h=0.8, depth=1.6)
    s.bricks(4.2, 5.8, -10.8, 0.0, 6.2, stone, mortar, w=0.8, h=0.7, depth=1.8)
    s.arch(7.9, -10.6, 6.0, 5.8, 1.2, 1.8, stone, n=15)
    s.bricks(4.0, 11.0, -11.4, 9.4, 12.0, stone, mortar, w=1.5, h=0.65, depth=1.2)
    s.box((7.9, -13.2, 4.0), (4.6, 0.3, 8.0), "#5A4858")
    s.banner(6.0, -9.3, 9.0, 1.9, 4.4, "#7E2438", "#E0BB66", emblem="tree")
    for _ in range(46):                                                  # hanging wisteria
        x = rng.uniform(3.4, 12.5)
        top = rng.uniform(10.6, 13.2)
        length = rng.uniform(1.0, 3.4)
        colour = rng.choice(("#9B77D6", "#B596E6", "#8462C4", "#CBB2F0"))
        for i in range(int(length / 0.34)):
            s.ball((x + rng.uniform(-0.12, 0.12), -9.6 + rng.uniform(-0.3, 0.3), top - i * 0.34), (0.26 - i * 0.015, 0.22, 0.24), colour, sides=8)
    for _ in range(120):
        s.box((rng.uniform(3.2, 13.0), -9.9 + rng.uniform(-0.5, 0.5), rng.uniform(12.2, 14.2)), (0.6, 0.2, 0.4), rng.choice(("#5E8A3C", "#77A44A")), yaw=rng.uniform(-50, 50))

    s.dx = 0.0

    def stall(x, y, cloth, goods):
        for dx in (-1.9, 1.9):
            s.box((x + dx, y + 0.9, 2.4), (0.24, 0.24, 4.8), wood)
        s.soft((x, y, 1.2), (4.2, 1.9, 2.4), "#7D5138")
        s.soft((x, y + 0.2, 2.5), (4.5, 2.2, 0.24), "#E5D3BD")
        for i in range(8):
            for j in range(4):
                s.box((x - 2.1 + i * 0.6, y - 0.6 + j * 0.55, 5.6 - j * 0.24), (0.6, 0.6, 0.18), cloth if i % 2 else "#D9BFD6")
            s.box((x - 2.1 + i * 0.6, y + 1.25, 4.6), (0.58, 0.1, 0.45), cloth if i % 2 else "#D9BFD6")
        for i in range(16):
            s.ball((x - 1.6 + (i % 8) * 0.46, y + 0.5 - (i // 8) * 0.5, 2.82 + (i // 8) * 0.12), (0.22, 0.22, 0.22), goods[i % len(goods)], sides=10, rough=0.4)
        s.cyl((x - 2.8, y + 0.8, 0.0), 0.75, 1.5, "#A9704C", r2=0.55)

    stall(7.0, -7.6, "#8A3F78", ("#E8873A", "#D14B3C", "#E8B23C"))
    stall(-9.6, -9.0, "#7C3B6E", ("#8FBF4A", "#E8B23C", "#D14B3C"))
    for x, y in ((-6.6, -6.2), (-4.6, -17.0)):                           # lamp posts
        s.cyl((x, y, 0.0), 0.18, 6.8, "#2E2A34", sides=10)
        s.tube([(x, y, 6.6), (x + 0.7, y, 7.0), (x + 1.2, y, 6.7)], 0.09, "#2E2A34")
        s.lit((x + 1.2, y, 6.1), (0.55, 0.55, 0.75), "#FFD07A", 3.0)
        s.box((x + 1.2, y, 6.55), (0.75, 0.75, 0.16), "#2E2A34")
    s.cyl((-6.2, -12.0, 0.0), 0.14, 8.4, wood, sides=8)
    s.banner(-6.2, -11.7, 8.2, 1.6, 3.6, "#7E2438", "#E0BB66", emblem="tree")
    for px, py in ((-7.6, -4.6), (8.0, -3.4), (-5.6, -13.0)):            # flower boxes
        s.soft((px, py, 0.6), (2.2, 1.2, 1.2), "#7D5138")
        for _ in range(60):
            s.ball((px + rng.uniform(-1.1, 1.1), py + rng.uniform(-0.5, 0.5), 1.35 + rng.uniform(0.0, 0.7)), (0.17, 0.17, 0.15),
                   rng.choice(("#A77BE0", "#C39CF0", "#8A60CC", "#6E9A45")), sides=8)
    for px, py in ((5.4, 4.4), (-5.6, 4.0)):                             # violet flowers near the camera
        for i in range(10):
            x, y, z = px + rng.uniform(-0.9, 0.9), py + rng.uniform(-0.6, 0.6), rng.uniform(0.4, 1.3)
            s.tube([(x, y, 0.0), (x + 0.05, y, z)], 0.035, "#4F7A34", sides=5)
            for k in range(5):
                a = math.tau * k / 5
                s.ball((x + math.cos(a) * 0.17, y + 0.05, z + math.sin(a) * 0.17), (0.14, 0.06, 0.14), "#9A6FE0", sides=8)
            s.ball((x, y + 0.1, z), (0.08, 0.06, 0.08), "#F4C542", sides=8)
    for x, y, coat in ((-2.6, -23.0, "#5C5670"), (3.4, -27.0, "#7A5A66"), (-6.4, -30.0, "#4F6070"), (6.8, -21.0, "#6A5146")):
        s.cyl((x, y, 0.0), 0.75, 3.2, coat, r2=0.4, sides=10)
        s.ball((x, y, 3.7), (0.45, 0.45, 0.5), "#C89A80")
        s.ball((x, y - 0.1, 3.95), (0.52, 0.52, 0.42), coat)

    # the cliff, the castle, aqueducts and falls
    rock, green = ["#8C87A8", "#9A94B4", "#7E7A9C"], ["#6F9A62", "#84AE6E", "#5D8857"]
    for i, (w, z) in enumerate(((44.0, 4.0), (36.0, 10.0), (27.0, 16.0), (19.0, 22.0))):
        for k in range(int(w // 4)):
            x = -6.0 - w / 2 + k * 4.0 + rng.uniform(-0.8, 0.8)
            s.cyl((x, -84.0 + i * 1.5, z - 5.0), rng.uniform(2.6, 3.6), rng.uniform(7.0, 9.5), rock[(k + i) % 3], r2=rng.uniform(1.6, 2.6), sides=7)
            s.cubes((x, -82.0 + i * 1.5, z + 3.4), (2.4, 1.5, 0.9), 10, 1.3, green)
    walls, roof = "#F1E8EC", "#8C9BC8"
    for x, z, h, r in ((-14.0, 24.0, 9.0, 1.7), (-9.0, 27.0, 13.0, 2.0), (-4.0, 27.0, 17.0, 2.3), (1.5, 26.0, 12.0, 1.9), (6.0, 23.0, 8.0, 1.5),
                       (-6.6, 26.0, 9.0, 1.2), (-1.2, 26.0, 8.0, 1.2), (-18.0, 17.0, 7.0, 1.4), (9.0, 17.0, 7.5, 1.4)):
        s.cyl((x, -76.0, z), r, h, walls, sides=12)
        s.cyl((x, -76.0, z + h), r * 1.3, r * 3.0, roof, r2=0.02, sides=12)
        for k in range(int(h // 3)):
            s.box((x, -76.0 + r, z + 2.0 + k * 3.0), (0.4, 0.2, 1.0), "#5B5478")
    s.box((-5.0, -76.5, 28.0), (20.0, 3.0, 7.0), walls)
    for k in range(9):
        s.box((-13.5 + k * 2.1, -74.9, 28.5), (0.6, 0.2, 1.7), "#5B5478")
    for z, x0, n in ((9.0, -2.0, 6), (20.0, 4.0, 4)):
        for k in range(n + 1):
            s.box((x0 + k * 4.4, -68.0, z / 2), (0.9, 1.4, z), walls)
        for k in range(n):
            s.arch(x0 + 2.2 + k * 4.4, -68.0, z - 2.4, 3.6, 0.7, 1.4, ["#F1E8EC", "#E2D6E0"], n=9)
        s.box((x0 + n * 2.2, -68.0, z + 0.5), (n * 4.4 + 1.6, 1.8, 0.8), walls)
    for x, z0, z1 in ((-3.0, 2.0, 16.0), (5.0, 8.0, 21.0), (-15.0, 3.0, 12.0)):
        for i in range(3):
            s.lit((x + i * 0.5, -73.0 + i * 0.1, (z0 + z1) / 2), (0.55, 0.2, z1 - z0), ("#D6EEFF", "#F2FAFF", "#BDDFFB")[i], 1.05)
        for _ in range(16):
            s.ball((x + 0.5 + rng.uniform(-1.6, 1.6), -71.0, z0 + rng.uniform(-0.6, 0.8)), (1.0, 0.7, 0.7), "#EEF4FF", sides=8, emit=0.6)
    for x, z, sc in ((-20, 46, 2.4), (14, 42, 2.0), (-2, 56, 1.4), (22, 26, 1.6)):
        for dx, dz, r in ((0, 0, 2.2), (-2.2, -0.5, 1.5), (2.3, -0.4, 1.7), (0.6, 0.9, 1.5)):
            s.ball((x + dx * sc, -96.0, z + dz * sc), (r * sc, sc, r * sc * 0.72), "#FFF2F4", sides=12, emit=0.75)
    s.build()
