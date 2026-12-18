"""Ilan Street (Moon Duty): a narrow street in a small seaside town. Houses painted in colours nobody chose, trees with
leaves of metal that chime, an empty playground, and Ilan's own grey-green door with a plaque and a calendar in the
window. Original geometry; sky is the painted 'noon' backdrop.
"""
import backdrop
import set_kit


def build(rng, lk):
    s = set_kit.Set("istreet", rng)
    backdrop.add("noon", floor="#8a9a8f")
    s.paving(["#b8b2a6", "#a9a296", "#c4bdb0"], "#7d776d", size=1.5, rough=0.6, jitter=0.2)

    # houses with odd, badly chosen colours
    walls = ("#7dd3c0", "#f0a6ca", "#a3c4f3", "#f9d56e", "#b9e9a2")
    roofs = ("#7c3f2f", "#4b5563", "#7c3f2f", "#6b7280", "#7c3f2f")
    for i, x in enumerate((-9.0, -4.5, 0.0, 4.5, 9.0)):
        s.box((x, -13.0, 3.5), (4.2, 4.0, 7.0), walls[i], rough=0.7)
        s.box((x, -13.0, 8.2), (4.6, 4.4, 1.2), roofs[i], rough=0.8)

    # Ilan's house (middle): a grey-green door, a window with a calendar, and a plaque by the handle
    s.box((0.0, -10.9, 2.0), (1.6, 0.3, 3.2), "#5f7a6a", rough=0.5)               # door
    s.ball((0.6, -10.7, 2.0), (0.14, 0.14, 0.14), "#e5e7eb", sides=8)           # handle
    s.box((0.6, -10.8, 1.2), (0.7, 0.12, 0.25), "#9ca3af", rough=0.3)            # plaque (a name he does not know)
    s.box((-1.5, -10.9, 4.8), (1.4, 0.2, 1.4), "#dbeafe", emit=0.4)              # window
    s.box((-1.5, -10.7, 4.8), (1.0, 0.1, 1.0), "#f8fafc", rough=0.9)            # calendar behind the glass

    # trees with leaves of metal, chiming in the wind
    for x in (-7.0, 2.5, 7.0):
        s.cyl((x, -6.0, 0.0), 0.35, 3.2, "#6b4b3a", r2=0.25)
        for _ in range(9):
            s.ball((x + rng.uniform(-1.4, 1.4), -6.0 + rng.uniform(-1.0, 1.0), 4.4 + rng.uniform(-0.6, 1.4)),
                   (0.45, 0.45, 0.45), rng.choice(("#9aa3ad", "#b8c0ca", "#7f8894")), sides=8, rough=0.2)

    # an empty playground: swings with no children on them
    s.cyl((-2.5, -4.0, 0.0), 0.12, 2.6, "#7c8591")
    s.cyl((-1.0, -4.0, 0.0), 0.12, 2.6, "#7c8591")
    s.box((-1.75, -4.0, 2.4), (2.4, 0.12, 0.12), "#7c8591")
    s.box((-1.75, -4.0, 1.2), (0.9, 0.1, 0.1), "#c97b4a", rough=0.5)
    s.build()
