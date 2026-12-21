"""Rowan Home (Phase 3B, environment 1, inside): the living room of Iris's house on Rowan Lane. A cutaway room
(any camera sees in) with a big window onto the lane, a sofa, a coffee table, a rug, a bookshelf, a floor lamp,
plants and framed pictures. Day (window light), sunset and night (lamp light)."""
import set_kit
import town_kit as T


def build(rng, lk):
    mood = T.mood_of(lk)
    s = set_kit.Set("rowan_home", rng)
    T.room(s, -11.0, 11.0, -9.0, 9.0, h=9.0, wall="#EAD9C3", window_at=(4.0, 4.6), mood=mood)
    T.rug(s, 0.0, -1.5, w=8.0, d=5.0)
    T.sofa(s, 0.0, -6.0, color="#7E9B86", w=6.0)
    T.table(s, 0.0, -1.5, w=3.0, d=1.6, h=1.3)
    T.shelf(s, -8.5, -8.2, w=3.4, h=6.0)
    T.floor_lamp(s, 5.2, -6.6, mood=mood)
    for x in (-3.0, 3.0):                           # framed pictures over the sofa
        s.box((x, -8.85, 5.6), (1.8, 0.08, 1.3), "#5A3D2C")
        s.box((x, -8.80, 5.6), (1.5, 0.06, 1.0), ("#9FBFD6", "#E8B4A0")[x > 0])
    for x, y in ((-9.6, 6.5), (9.4, -7.8)):         # potted plants
        s.cyl((x, y, 0.6), 0.6, 1.2, "#B8704A", sides=16)
        for k in range(5):
            s.box((x + (k - 2) * 0.22, y + (k % 2) * 0.2, 1.6 + k % 3 * 0.35), (0.35, 0.35, 1.3), "#5E8F4A",
                  yaw=k * 30)
    s.box((0.0, -1.5, 1.42), (0.5, 0.5, 0.25), "#F4EFE2")                     # a mug and a book on the table
    s.box((0.8, -1.2, 1.36), (0.9, 0.6, 0.12), "#7A3550")
    if mood == "day":
        s.point((6.0, 6.0, 7.0), "#FFF4E2", 300.0, 2.0)
    else:
        s.point((5.2, -6.2, 5.0), "#FFC98A", 320.0 if mood == "night" else 200.0, 1.0)
        s.point((0.0, 6.0, 7.0), "#FFE2C4", 160.0, 3.0)
    s.build()
