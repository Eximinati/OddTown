"""Petal Square (Phase 3B, environment 2, outside): a small romantic town square. A stone fountain at the centre,
cafe and flower-shop fronts behind it, string lights criss-crossing overhead, blossom trees, benches and planters,
a clock post. Day, sunset (look dusk_clear) and night (look moonlit): the string lights and windows glow from dusk.
Original geometry from blender/town_kit.py; the stage is the open paving in front of the fountain."""
import set_kit
import town_kit as T


def build(rng, lk):
    mood = T.mood_of(lk)
    s = set_kit.Set("petal", rng)
    s.paving(("#D8C7B0", "#CDB89E", "#E2D3BE", "#C9B497"), "#9A8A74", size=1.2, x=(-22, 22), y=(-30, 14), rough=0.7,
             jitter=0.12)
    s.cyl((0.0, -3.0, 0.02), 5.2, 0.04, "#BFAE96", sides=40)                 # a ring of lighter stones round the fountain
    T.fountain(s, 0.0, -6.0, r=3.0)
    shops = [(-15.0, "#E9D5B8", ("#2F6B5A", "#F4EDE2"), "#2F4B5C"), (-7.5, "#F1DDD3", ("#C2577A", "#F8ECEF"), "#7A3550"),
             (0.0, "#E6E0CC", ("#4C6E9E", "#F2EFE6"), "#2E3F5C"), (7.5, "#EFD9B4", ("#C24B4B", "#F4EDE2"), "#5C2E2E"),
             (15.0, "#DCE3D2", ("#6E8F4E", "#F1F0E4"), "#33472A")]
    for x, wall, awning, sign in shops:
        T.shopfront(s, x, -18.0, w=7.2, h=7.6 + (abs(x) % 3) * 0.4, wall=wall, awning=awning, sign=sign, mood=mood)
    for a, b in (((-14, -14.5, 6.4), (14, -14.5, 6.4)), ((-12, -14.5, 6.6), (6, 4.0, 5.8)),
                 ((12, -14.5, 6.6), (-6, 4.0, 5.8))):
        T.string_lights(s, a, b, sag=1.0, n=16, mood=mood)
    for x, y, bl in ((-12.0, -4.0, ("#F6D7E2", "#FBE9EE")), (12.0, -4.0, ("#F6D7E2", "#F2C6D6")),
                     (-14.0, 6.0, None), (14.0, 6.0, None)):
        T.tree(s, x, y, 8.0, blossom=bl)
    T.bench(s, -8.5, -2.0, yaw=20)
    T.bench(s, 8.5, -2.0, yaw=-20)
    for x, y in ((-5.5, -10.5), (5.5, -10.5)):
        T.planter(s, x, y, 2.6, 1.0, flowers=("#E86C8C", "#F4F1EA", "#F2C94C", "#C994D8"))
    for x, y in ((-9.5, 3.0), (9.5, 3.0)):
        T.lamp_post(s, x, y, mood=mood, light=True)
    s.cyl((10.5, -9.0, 3.2), 0.16, 6.4, "#2D2C33")                           # the clock post
    s.cyl((10.5, -9.0, 6.9), 0.75, 0.3, "#2D2C33", sides=24)
    s.disc((10.5, -8.82, 6.9), 0.62, s.mat("#F4EFE2") if mood == "day" else s.glow("#FFF2D2", 0.9))
    s.box((0.0, -34.0, 7.0), (60.0, 1.0, 14.0), "#C9D6DE" if mood == "day" else "#38405E")
    if mood == "night":
        s.point((0.0, 10.0, 7.0), "#FFE2C4", 380.0, 3.0)
    elif mood == "sunset":
        s.point((0.0, 10.0, 7.0), "#FFD7B0", 240.0, 3.0)
    s.build()
