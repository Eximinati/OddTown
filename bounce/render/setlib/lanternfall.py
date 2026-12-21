"""Lanternfall (Phase 3B, environment 3, outside): a modular fantasy town lane. Storybook timber houses with
jettied upper floors and crooked roofs on both sides, hanging lanterns, glowing flower beds, a stone arch bridge
over a narrow canal at the back, a well, floating lantern lights at night. Day, sunset (dusk_clear) and night
(moonlit). Modular: the lane is built from repeated house slots, so longer lanes are more slots, not new art."""
import set_kit
import town_kit as T

PLASTER = ("#F1E6CF", "#EBD9C2", "#E3E8D6", "#F2DCD2", "#DCE2EA")
ROOFS = ("#5E6E8E", "#7A4E5E", "#4E7A6A", "#8A5A3E", "#5A5E7E")


def _dress_lane(s, mood):
    """Life on the side walls that face the lane (the backdrop of the catch): climbing ivy with flowers, window
    boxes, a hanging guild banner, barrels and crates, a flower cart, string lights across the lane. Cheap boxes."""
    ivy = ("#4F7D3F", "#5E8F4A", "#6FA356")
    for side in (-1, 1):
        wx = side * 7.95                                         # the house side walls face the lane at x = +-8
        for y, z, tall in ((-5.2, 2.6, 4.6), (-12.4, 3.2, 5.6), (-19.0, 2.4, 4.2)):
            s.cubes((wx, y, z), (0.25, 1.1, tall / 2), int(10 * tall), 0.42, ivy)
            s.cubes((wx - side * 0.1, y, z + 0.6), (0.2, 1.0, tall / 2.4), 10, 0.22, ("#F2B8E6", "#FFF0B8"))
        for y in (-8.6, -15.6):
            s.box((wx - side * 0.05, y, 6.4), (0.1, 1.6, 2.0), "#5A3D2C")              # a shuttered window
            s.box((wx - side * 0.08, y, 6.4), (0.08, 1.3, 1.7), "#FFD9A0" if mood != "day" else "#A8CBDA")
            s.box((wx - side * 0.45, y, 5.25), (0.7, 1.8, 0.35), "#7D5138")            # its flower box
            s.cubes((wx - side * 0.45, y, 5.6), (0.3, 0.85, 0.2), 14, 0.26, ("#E86C8C", "#F2C94C", "#B98AD8"))
    s.box((7.85, -9.8, 5.2), (0.08, 1.3, 3.4), "#2F5E3B")                              # guild banner, gold trim
    s.box((7.8, -9.8, 3.45), (0.06, 1.3, 0.14), "#C9A35B")
    s.cubes((7.78, -9.8, 5.6), (0.04, 0.4, 0.4), 6, 0.2, ("#C9A35B",))
    for x, y, h in ((6.9, -7.2, 1.6), (7.3, -8.2, 1.4), (6.6, -8.4, 1.5)):            # barrels
        s.cyl((x, y, 0.0), 0.55, h, "#7A5236", sides=12)
        for zz in (0.3, h - 0.3):
            s.cyl((x, y, zz), 0.58, 0.1, "#3A3530", sides=12)
    for x, y, z, sz in ((7.0, -11.4, 0.5, 1.0), (7.1, -11.4, 1.45, 0.8), (6.8, -12.5, 0.45, 0.9)):
        s.box((x, y, z), (sz, sz, sz), "#A57B52", yaw=12 * x)                       # crates
    s.box((-6.6, -9.5, 1.2), (2.6, 1.4, 0.2), "#8A5A3B")                               # flower cart
    s.cubes((-6.6, -9.5, 1.55), (1.1, 0.55, 0.3), 30, 0.3, ("#E86C8C", "#F2C94C", "#F4F1EA", "#9FE0F0"))
    for dx in (-1, 1):
        s.cyl((-6.6 + dx * 1.0, -8.75, 0.0), 0.5, 0.12, "#5A3D2C", sides=10)
    for y, z in ((-8.0, 7.2), (-15.0, 7.6)):                                           # lights across the lane
        T.string_lights(s, (-8.0, y, z), (8.0, y, z), sag=1.0, n=12, mood=mood)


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
    _dress_lane(s, mood)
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
