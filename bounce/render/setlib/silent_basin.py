"""Silent Basin (Moon Duty): a grey lunar crater floor with rounded rims, craters, boulders and a blue Earth hanging
over the far rim. Original geometry; the sky is a plain night wall.
"""
import math

import set_kit


def build(rng, lk):
    s = set_kit.Set("sbasin", rng)
    s.box((0.0, -70.0, 40.0), (240.0, 2.0, 140.0), "#0b1026", emit=0.55)     # plain night sky (no painted scenery)
    regolith = ["#9ea3aa", "#8c9198", "#adb2b8", "#7f858c"]
    s.paving(regolith, "#6b7079", size=1.6, rough=0.9, jitter=0.25)

    # crater rims: low rings of rounded dust, with a dark bowl in the middle of each
    for cx, cy, r in ((-6.0, -4.0, 3.2), (5.5, -9.0, 2.6), (-1.0, -15.0, 4.0), (9.5, -2.0, 1.8)):
        s.disc((cx, cy, 0.02), r, s.mat("#4b5058", rough=0.95))
        for i in range(26):
            a = math.tau * i / 26
            s.ball((cx + math.cos(a) * r * 1.02, cy + math.sin(a) * r * 1.02, 0.35),
                   (0.6, 0.6, 0.35), rng.choice(regolith), sides=8, rough=0.9)

    # boulders and small rocks
    for _ in range(60):
        x, y = rng.uniform(-18, 18), rng.uniform(-22, 10)
        r = rng.uniform(0.3, 1.4)
        s.ball((x, y, r * 0.5), (r, r * rng.uniform(0.7, 1.0), r * 0.6), rng.choice(regolith), sides=8, rough=0.9)

    # Earth, blue and white, hanging over the far rim
    s.ball((10.0, -38.0, 26.0), (7.5, 7.5, 7.5), "#2f6fd1", sides=24, rough=0.5)
    for dx, dz, sc in ((2.2, 1.0, 2.5), (-3.0, -1.2, 3.0), (0.4, 3.4, 2.0)):
        s.ball((10.0 + dx, -37.1, 26.0 + dz), (sc, 0.3, sc * 0.6), "#f8fafc", sides=10, rough=0.7)

    # a far ridge of rounded rocks along the horizon, so the basin has an edge
    for i in range(70):
        x = -34 + i * 1.0 + rng.uniform(-0.4, 0.4)
        r = rng.uniform(2.2, 4.4)
        s.ball((x, -33.0 + rng.uniform(-1.5, 1.5), r * 0.55), (r, r * 0.8, r * 0.6), rng.choice(regolith), sides=10, rough=0.9)

    # more craters with bright rims, spread across the floor
    for _ in range(9):
        cx, cy, r = rng.uniform(-14, 14), rng.uniform(-20, 6), rng.uniform(1.2, 2.6)
        s.disc((cx, cy, 0.03), r, s.mat("#4b5058", rough=0.95))
        for i in range(18):
            a = math.tau * i / 18
            s.ball((cx + math.cos(a) * r, cy + math.sin(a) * r, 0.3), (0.4, 0.4, 0.3), rng.choice(regolith), sides=8, rough=0.9)

    # a faint dust haze over the far floor
    s.soft((0.0, -28.0, 1.2), (48.0, 2.0, 2.4), "#c9ced6")
    s.build()
