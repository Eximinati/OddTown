"""The Great Dustpan: a mountain basin shaped like a dustpan, three pale rock walls and one long lip, full of soft
gold-grey dust hills with old swept things poking out: a boat, a throne, one enormous sandal. Original geometry.
"""
import math

import backdrop
import murim_kit as M
import set_kit

DUST = ("#C9B98F", "#D8C9A0", "#BCAE8C")


def build(rng, lk):
    s = set_kit.Set("dpan", rng)
    backdrop.add("moonlit", floor="#8695c4")
    s.box((0.0, -3.0, -1.0), (46.0, 40.0, 1.9), "#B3A27C", rough=0.98)
    for _ in range(70):                                                 # dust hills, flat in the middle for the cast
        x, y = rng.uniform(-20, 20), rng.uniform(-20, 12)
        r = rng.uniform(1.6, 4.6)
        near = abs(x) < 9 and y > -7
        s.ball((x, y, -r * 0.30 if near else -r * 0.05), (r, r * 0.85, r * (0.22 if near else 0.55)), rng.choice(DUST), rough=1.0, sides=14)
    for side in (-1, 0, 1):                                             # three high pale walls
        for i in range(26):
            u = i / 25
            x, y = (side * (22 + rng.uniform(-1, 1)), -24 + 38 * u) if side else (-22 + 44 * u, -25 + rng.uniform(-1, 1))
            h = rng.uniform(5.0, 9.5) * (1.0 - 0.45 * max(0.0, u - 0.6) if side else 1.0)
            s.cyl((x, y, -1.0), rng.uniform(1.6, 2.6), h, rng.choice(("#D6CFC4", "#C5BDB2", "#E2DCD2")), r2=rng.uniform(0.6, 1.3), sides=7, rough=0.95)
    # the old swept things
    s.cyl((-9.0, -13.0, 0.4), 1.2, 1.6, "#8A5A3C", r2=2.6, sides=8, rough=0.8)               # a boat's hull
    s.box((-9.0, -13.0, 2.1), (6.4, 2.8, 0.35), "#A8744C", yaw=14)
    s.tube([(-9.0, -13.0, 2.0), (-8.6, -13.0, 6.6)], 0.2, "#6E4830")
    s.box((-7.8, -13.0, 5.2), (1.8, 0.12, 2.1), "#E6DFCF", yaw=8)
    for x, z, w, h in ((9.5, 1.2, 3.0, 0.6), (9.5, 3.6, 2.8, 4.2)):                        # a throne, sinking
        s.box((x, -12.0 if h < 1 else -13.2, z), (w, 2.4 if h < 1 else 0.5, h), "#B5862F", yaw=-12, rough=0.35, spec=0.7)
    for dx in (-1.5, 1.5):
        s.ball((9.5 + dx, -13.0, 5.9), (0.42, 0.42, 0.42), "#E7B04E", rough=0.25)
    s.box((9.5, -12.9, 3.6), (1.8, 0.2, 2.8), "#8C2F38", yaw=-12)
    s.ball((13.5, -4.0, 0.7), (1.7, 3.4, 0.55), "#8E6A45", rough=0.9)                        # one enormous sandal
    s.tube([(12.3, -3.0, 0.9), (13.5, -1.8, 2.3), (14.7, -3.0, 0.9)], 0.22, "#B23A34")
    motes = [(rng.uniform(-16, 16), rng.uniform(-18, 6), rng.uniform(1.0, 11.0)) for _ in range(260)]
    M.puffs(s, motes, 0.07, "#F3E6BE", emit=1.2)
    for x in (-6.0, 6.0):
        s.point((x, 9.0, 4.5), "#FFE0B0", 200.0, 2.0)
    M.merge(s)
    s.build()
