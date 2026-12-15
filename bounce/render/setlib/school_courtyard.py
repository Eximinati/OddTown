"""School Courtyard (Style 01): a sunny yard with a glass-fronted classroom, a bench, planters, stone steps up to a
brick arch, a clock tower, pennants, a block tree and cube clouds. Original procedural geometry; camera looks -Y.
"""
import math

import set_kit


def build(rng, lk):
    s = set_kit.Set("courtyard", rng)
    stone, pale = ["#CDBFB2", "#D8CBBE", "#C2B4A8"], ["#E3D8CA", "#D9CDBE", "#EBE1D4"]
    s.paving(stone, "#8E8077", size=2.6)

    # the school building on the picture's left, with the classroom seen through its windows
    s.dx = -2.3
    for z in (0.5,):
        s.bricks(4.2, 20.0, -9.0, 0.0, 1.9, pale, "#A99B8E", w=1.5, h=0.62)
    s.bricks(3.4, 4.6, -8.8, 0.0, 9.0, pale, "#A99B8E", w=1.2, h=0.8, depth=1.2)
    s.box((12.2, -13.4, 5.0), (15.8, 0.3, 7.0), "#D8C9AE")               # classroom back wall
    s.box((12.2, -11.2, 1.85), (15.8, 4.4, 0.2), "#A9744C")
    for x in (7.6, 12.6, 17.6):
        s.box((x, -9.0, 5.2), (0.28, 0.45, 6.8), "#39414F", rough=0.4)
    for z in (1.95, 6.3, 8.6):
        s.box((12.2, -9.0, z), (15.8, 0.45, 0.24), "#39414F", rough=0.4)
    s.box((9.8, -13.15, 5.2), (4.2, 0.12, 2.6), "#8A5A38")               # chalkboard
    s.box((9.8, -13.05, 5.2), (3.9, 0.08, 2.3), "#2F5A47")
    for i, h in enumerate((0.5, 0.9, 1.3, 1.0)):
        s.box((10.7 - i * 0.55, -12.98, 4.4 + h / 2), (0.40, 0.03, h), "#2F5A47")
        for dz in (0.0, h):
            s.box((10.7 - i * 0.55, -12.95, 4.4 + dz), (0.44, 0.03, 0.05), "#DDE6E0")
    for dx, dz in ((-1.4, 0.55), (-1.1, -0.35)):
        s.box((9.8 + dx, -12.98, 5.2 + dz), (0.5, 0.04, 0.55), "#F2E6C4")
    s.box((7.0, -12.2, 4.0), (3.4, 1.0, 0.16), "#9A643E")                # shelf, books and a globe
    for i in range(9):
        s.box((5.7 + i * 0.22, -12.2, 4.45 + (i % 3) * 0.04), (0.17, 0.7, 0.75 + (i % 3) * 0.08), rng.choice(("#B5473A", "#3F6E9C", "#D9A23F", "#4E8A5B")))
    s.ball((5.9, -11.6, 3.55), (0.55, 0.55, 0.55), "#3F93C8", rough=0.35)
    for a, b in ((0.3, 0.2), (-0.25, -0.1), (0.05, -0.32)):
        s.ball((5.9 + a, -11.12, 3.55 + b), (0.2, 0.1, 0.16), "#77B255")
    s.box((5.9, -11.6, 2.95), (0.5, 0.5, 0.12), "#6B4A2E")
    for x in (10.5, 14.5):
        s.box((x, -10.8, 3.3), (2.2, 1.3, 0.18), "#C08A5A")
        for dx in (-0.9, 0.9):
            s.box((x + dx, -10.8, 2.6), (0.16, 0.16, 1.4), "#39414F")
        s.box((x, -9.9, 3.4), (1.1, 0.16, 1.0), "#B57E4E")
    for x in (7.2, 12.2, 16.6):
        s.lit((x, -11.0, 8.2), (2.4, 0.5, 0.18), "#FFF3D6", 2.4)
    for i in range(7):                                                   # timber awning and upper wall
        s.box((11.8, -8.6, 9.0 + i * 0.001 + (i % 2) * 0.04), (17.2, 0.34, 0.45), "#A8704A" if i % 2 else "#B98157")
    s.box((11.8, -8.5, 9.0), (17.2, 1.5, 0.36), "#B98157")
    s.bricks(4.2, 20.0, -9.6, 9.3, 13.5, pale, "#A99B8E", w=1.8, h=1.0)

    s.dx = 0.0

    # bench with a stack of books, planters
    for z, y in ((1.55, -5.0), (2.55, -5.75), (3.15, -5.75)):
        s.soft((8.4, y, z), (5.2, 1.3 if z < 2 else 0.25, 0.28 if z < 2 else 0.45), "#B57A4C")
    for dx in (-2.2, 2.2):
        s.soft((8.4 + dx, -5.3, 0.75), (0.28, 1.4, 1.5), "#4C5260")
    for i, c in enumerate(("#3E7C8C", "#E9DFC6", "#9C4A3C")):
        s.soft((7.0 + 0.08 * i, -5.0, 1.82 + i * 0.26), (1.5, 1.0, 0.24), c)
    for px, py, pot, flower in ((11.0, -4.5, "#A8483A", None), (-7.6, -5.6, "#D6CCBE", "#FBF7EC"), (-5.4, -13.0, "#D6CCBE", None), (5.6, -15.0, "#D6CCBE", None)):
        s.soft((px, py, 0.8), (2.6, 2.0, 1.6), pot)
        s.cubes((px, py, 2.1), (1.2, 0.8, 0.6), 26, 0.55, ["#77B23F", "#8CC64A", "#649A36"])
        if flower:
            for i in range(5):
                x, z = px - 0.9 + i * 0.45, 3.1 + (i % 2) * 0.35
                s.box((x, py + 0.3, z - 0.4), (0.09, 0.09, 0.8), "#5C8F35")
                s.box((x, py + 0.3, z), (0.38, 0.38, 0.38), flower)
                s.box((x, py + 0.52, z), (0.13, 0.08, 0.13), "#F4C542")

    # steps, the arch wall and the clock tower (picture right)
    s.dx = -4.6
    for i in range(8):
        s.box((0.0, -17.0 - i * 1.0, 0.22 + i * 0.22), (10.0, 1.05, 0.44 + i * 0.44), "#CFC4B8" if i % 2 else "#DACFC2")
    brick, mortar = ["#B86A55", "#A95C49", "#C57862"], "#D9C9BC"
    s.bricks(-10.0, -3.2, -26.0, 3.4, 11.0, brick, mortar, w=1.7, h=0.75, depth=1.4)
    s.bricks(3.2, 8.0, -26.0, 3.4, 11.0, brick, mortar, w=1.7, h=0.75, depth=1.4)
    s.bricks(-3.2, 3.2, -26.0, 10.2, 11.0, brick, mortar, w=1.6, h=0.75, depth=1.4)
    s.arch(-4.6, -25.3, 6.6, 6.4, 0.9, 1.5, ["#E3D8CA", "#D5C9BA"], n=15)
    for x in (-3.3, 3.3):
        s.box((x, -25.3, 5.0), (0.95, 1.5, 3.2), "#DDD1C3")
    s.box((-1.0, -25.6, 11.4), (19.0, 1.8, 0.7), "#E3D8CA")
    s.dx = 0.0
    tx = -6.4
    s.bricks(tx - 2.3, tx + 2.3, -30.0, 11.6, 18.0, brick, mortar, w=1.3, h=0.7, depth=4.0)
    for z in (11.8, 14.0, 18.0):
        s.box((tx, -29.8, z), (5.3, 4.6, 0.5), "#E3D8CA")
    s.disc((tx, -27.9, 16.0), 1.75, s.mat("#A9503F"))
    s.disc((tx, -27.86, 16.0), 1.42, s.glow("#FFF8EA", 0.95))
    s.box((tx, -27.8, 16.5), (0.16, 0.05, 1.0), "#2B2B33")
    s.box((tx - 0.4, -27.8, 16.0), (0.85, 0.05, 0.16), "#2B2B33")
    for i in range(12):
        a = math.tau * i / 12
        s.box((tx + math.sin(a) * 1.18, -27.82, 16.0 + math.cos(a) * 1.18), (0.12, 0.04, 0.12), "#2B2B33")
    for i in range(6):
        s.box((tx, -30.0, 18.5 + i * 0.55), (5.0 - i * 0.85, 4.4 - i * 0.72, 0.57), "#B0523F" if i % 2 else "#C0604B")
    s.tube([(tx, -30.0, 21.2), (tx, -30.0, 23.8)], 0.1, "#55504A")
    s.box((tx - 0.9, -30.0, 23.3), (1.7, 0.1, 0.8), "#F2B736")

    # pennant poles, block tree, far houses, clouds
    for x in (-8.4, 2.6):
        s.cyl((x, -19.5, 0.0), 0.16, 9.0, "#33353F")
        s.tube([(x - 0.9, -19.5, 8.7), (x + 0.9, -19.5, 8.7)], 0.08, "#33353F")
        s.banner(x + 0.45, -19.4, 8.6, 0.95, 2.6, "#F2B736", "#FFE08A", emblem="none")
    s.box((3.6, -22.0, 4.2), (0.9, 0.9, 8.4), "#8A5B3A")
    for c, n in (((3.6, -22.0, 9.6), 90), ((5.4, -22.0, 8.4), 40), ((2.0, -22.4, 8.8), 40)):
        s.cubes(c, (2.2, 1.6, 1.7), n, 0.95, ["#86C040", "#9BD24E", "#6FA834"])
    for x, h, c in ((-17, 11, "#D7A08C"), (-12, 8, "#E8D6C2"), (8.5, 9, "#E3C0A8"), (14, 13, "#D99C86"), (21, 10, "#E8D6C2")):
        s.box((x, -40.0, h / 2), (5.0, 3.0, h), c)
        s.box((x, -40.0, h + 0.35), (5.6, 3.6, 0.7), "#B0523F")
        for wx in (-1.3, 1.3):
            for wz in range(int(h // 3)):
                s.box((x + wx, -38.4, 2.0 + wz * 3.0), (0.9, 0.1, 1.2), "#7BA6C9", rough=0.2)
    for x, z, sc in ((-13, 27, 1.5), (4, 31, 1.1), (15, 24, 1.3), (-2, 22, 0.7)):
        s.cloud(x, -58.0, z, sc)
    s.build()
