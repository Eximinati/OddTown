"""The Lamp Keeper's room: plank floor, rag rug, a window with two shutters, a stool, a wick shelf, apples."""
import set_kit


def build(rng, lk):
    s = set_kit.Set("kroom", rng)
    for i in range(20):
        s.box((-9.5 + i, -1.0, -0.06), (0.94, 16.0, 0.1), rng.choice(("#A9744A", "#B78255", "#9C6A43")))
    s.box((0.0, -6.4, 5.5), (20.0, 0.6, 11.0), "#E8CFA6")
    for side in (-1, 1):
        s.box((side * 10.0, -1.0, 5.5), (0.6, 12.0, 11.0), "#DDBF95")
    s.box((0.0, -6.0, 0.4), (20.0, 0.3, 0.8), "#7A4F35")
    s.lit((0.0, -6.05, 5.4), (4.2, 0.1, 3.6), "#8E9BD0", 0.8)             # evening sky in the window
    s.disc((1.0, -5.96, 6.2), 0.6, s.glow("#FFF3D6", 0.95))
    for x, w, h in ((0.0, 4.8, 0.35), (0.0, 0.2, 3.6)):
        s.box((x, -5.9, 5.4), (w if h < 1 else w, 0.2, h), "#6E4A33")
    for z in (3.45, 7.35):
        s.box((0.0, -5.85, z), (4.8, 0.3, 0.3), "#6E4A33")
    for e in (-1, 1):
        s.box((e * 3.3, -5.9, 5.4), (1.9, 0.25, 3.9), "#A8452F")
    s.cyl((0.0, -3.6, 0.0), 0.7, 0.2, "#B5533C", sides=20)
    for lx, ly in ((-0.6, -3.6), (0.6, -3.6), (0.0, -2.9)):
        s.cyl((lx, -3.6 if ly < -3 else -3.1, 0.0), 0.12, 1.2, "#7A4F35")
    s.cyl((0.0, -3.4, 1.2), 0.85, 0.22, "#8A5A38", sides=18)
    s.box((6.6, -5.7, 6.0), (4.0, 0.9, 0.2), "#7A4F35")
    for i, x in enumerate((5.2, 6.1, 7.0, 7.9)):
        s.cyl((x, -5.7, 6.1), 0.3, 0.7 + 0.2 * (i % 2), ("#D9A441", "#8C9BA8")[i % 2])
    s.cyl((-6.2, -3.8, 0.0), 0.2, 2.0, "#7A4F35")
    s.cyl((-6.2, -3.8, 2.0), 1.4, 0.2, "#8A5A38", sides=18)
    s.cyl((-6.2, -3.8, 2.2), 0.6, 0.4, "#4F6FA8", r2=0.9)
    for dx in (-0.35, 0.1, 0.45):
        s.ball((-6.2 + dx, -3.8, 2.75), (0.3, 0.3, 0.3), "#C0392B")
    for r, c in ((3.4, "#A8452F"), (2.4, "#E8CFA6"), (1.4, "#A8452F")):
        s.cyl((0.0, 1.0, 0.0), r, 0.02 + (3.4 - r) * 0.008, c, sides=32)
    s.point((-5.0, 2.0, 7.0), "#FFC27A", 450.0, 1.5)
    s.point((5.0, 4.0, 6.0), "#FFDDB8", 300.0, 2.0)
    s.build()
