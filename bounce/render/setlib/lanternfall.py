"""Lanternfall (Phase 3B, environment 3, outside): a modular fantasy town lane. Storybook timber houses with
jettied upper floors and crooked roofs on both sides, hanging lanterns, glowing flower beds, a stone arch bridge
over a narrow canal at the back, a well, floating lantern lights at night. Day, sunset (dusk_clear) and night
(moonlit). Modular: the lane is built from repeated house slots, so longer lanes are more slots, not new art."""
import set_kit
import town_kit as T

PLASTER = ("#F1E6CF", "#EBD9C2", "#E3E8D6", "#F2DCD2", "#DCE2EA")
ROOFS = ("#5E6E8E", "#7A4E5E", "#4E7A6A", "#8A5A3E", "#5A5E7E")


def build(rng, lk):
    mood = T.mood_of(lk)
    s = set_kit.Set("lanternfall", rng)
    s.paving(("#A8A096", "#9C948A", "#B3ABA0", "#8F877E"), "#6E675F", size=1.0, x=(-16, 16), y=(-30, 14),
             rough=0.85, jitter=0.15)
    slots = [(-1, -4.0), (-1, -11.0), (-1, -18.0), (1, -6.0), (1, -13.0), (1, -20.0)]
    for i, (side, y) in enumerate(slots):          # houses along both sides, fronts angled to the lane
        T.fantasy_house(s, side * 11.0, y, w=6.0, d=5.4, h=9.0 + (i % 3) * 1.4, plaster=PLASTER[i % 5],
                        roof=ROOFS[i % 5], mood=mood, lean=3.0 + i % 3 * 2, sign=("#C9A35B" if i == 1 else None))
    for k in range(4):                              # the canal and its arch bridge at the back
        s.box((0.0, -25.0, -0.4 + k * 0.01), (32.0, 3.2 - k * 0.4, 0.2), ("#5E8FA0", "#6E9FB0")[k % 2])
    s.box((0.0, -25.0, 1.4), (5.0, 4.0, 0.5), "#A39A8E")
    for sx in (-1, 1):
        s.box((sx * 2.4, -25.0, 0.6), (0.6, 4.0, 1.6), "#958C80")
        s.box((sx * 2.4, -25.0, 2.0), (0.5, 4.2, 0.6), "#B0A699")
    s.cyl((6.0, -1.0, 0.7), 1.1, 1.4, "#9C9488", sides=20)                       # the well
    s.cyl((6.0, -1.0, 1.45), 1.2, 0.15, "#7A7268", sides=20)
    for sx in (-1, 1):
        s.box((6.0 + sx * 1.0, -1.0, 2.4), (0.18, 0.18, 2.0), "#5A3D2C")
    s.box((6.0, -1.0, 3.55), (2.6, 1.6, 0.3), ROOFS[0])
    for x, y in ((-7.5, 2.0), (7.5, -8.0), (-7.5, -12.0), (7.5, 4.0)):
        s.cyl((x, y, 2.6), 0.12, 5.2, "#2D2C33")
        T.lantern(s, x, y, 5.4, mood=mood, hanging=True)
    for x, y in ((-8.5, 6.0), (8.5, 7.0), (-8.0, -7.5), (8.0, -15.0)):
        T.glow_flowers(s, x, y, n=16, spread=1.3, mood=mood)
    if mood != "day":                               # floating lanterns over the canal
        for k in range(9):
            T.lantern(s, -12 + k * 3.0, -26.0 - (k % 3), 7.0 + (k * 7 % 5), mood=mood, size=0.35, glow=0.9)  # no lamp each: cheap on old cards
    s.box((0.0, -40.0, 12.0), (70.0, 1.0, 24.0), "#B8CFE0" if mood == "day" else "#2E3354")
    for k in range(6):                              # distant towers
        h = 14 + (k * 5) % 9
        s.box((-20 + k * 8.0, -38.0, h / 2), (3.0, 3.0, h), ("#8A8FA8", "#7E8299", "#9599B0")[k % 3])
        s.box((-20 + k * 8.0, -38.0, h + 1.6), (3.6, 3.6, 3.2), ROOFS[k % 5])
    if mood == "night":
        s.point((0.0, 10.0, 7.0), "#FFE2C4", 380.0, 3.0)
    elif mood == "sunset":
        s.point((0.0, 10.0, 7.0), "#FFD7B0", 240.0, 3.0)
    s.build()
