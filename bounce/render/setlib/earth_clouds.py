"""Earth Clouds (Moon Duty): a cloud deck far above a flat silver sea, with slender towers standing up through the
clouds and people on their walkways who never look up. Original geometry; sky is a plain pale wall.
"""
import set_kit


def build(rng, lk):
    s = set_kit.Set("eclouds", rng)
    s.box((0.0, -70.0, 40.0), (240.0, 2.0, 140.0), "#9fb8d6", emit=0.5)     # plain pale sky wall (no painted scenery)

    # the sea: a flat silver plane far below the towers, reflecting the pale sky
    s.box((0.0, -26.0, -9.0), (90.0, 60.0, 0.6), "#c0c8d2", rough=0.15)

    # cloud deck around the towers
    for _ in range(40):
        s.cloud(rng.uniform(-30, 30), rng.uniform(-40, -18), rng.uniform(-1.5, 1.0), rng.uniform(1.2, 2.2))

    # slender towers standing up through the clouds, with a lit row of windows
    towers = ((-7.0, -16.0, 22.0), (0.5, -20.0, 30.0), (7.5, -15.0, 18.0), (-13.0, -22.0, 16.0))
    for x, y, h in towers:
        s.box((x, y, h / 2), (2.4, 2.4, h), "#e2e8f0", rough=0.3)               # box is centred: base on the ground
        s.box((x, y - 0.1, h + 0.3), (3.4, 3.4, 0.6), "#94a3b8", rough=0.4)          # cap
        for z in range(3, int(h), 3):
            s.box((x, y - 1.25, z), (1.2, 0.15, 0.9), "#fde68a")                        # lit window band

    # people on the walkways, heads down
    for x, y, z in ((-3.5, -11.0, 0.0), (2.5, -12.0, 0.0), (5.0, -10.0, 0.0)):
        s.ball((x, y, z + 0.9), (0.45, 0.45, 0.5), "#f1d6b8", sides=10)
        s.box((x, y, z - 0.3), (0.7, 0.4, 1.4), rng.choice(("#334155", "#7c3aed", "#0f766e")), rough=0.6)
    s.build()
