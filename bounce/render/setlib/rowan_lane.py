"""Rowan Lane (Phase 3B, environment 1, outside): the leads' quiet residential street. Iris's house with a porch and
a picket-fenced garden on picture right, neighbours down both sides, a lime tree and a bench by the gate, lamp
posts, planters and a cat on a wall. Day, sunset (look dusk_clear) and night (look moonlit) from the same pieces.
Original geometry from blender/town_kit.py; detail and lights are densest around the stage (camera-aware)."""
import set_kit
import town_kit as T


def build(rng, lk):
    mood = T.mood_of(lk)
    s = set_kit.Set("rowan", rng)
    s.paving(("#D9CCB6", "#CEC0A9", "#E3D7C2"), "#9B8E7A", size=1.6, x=(-13, 13), y=(-34, 14), rough=0.7, jitter=0.1)
    for sx in (-1, 1):                                               # pavements and curbs
        s.box((sx * 9.8, -10.0, 0.1), (4.4, 52.0, 0.3), "#DED7CA")
        s.box((sx * 7.5, -10.0, 0.14), (0.4, 52.0, 0.34), "#C3BBAF")
    s.box((0.0, -10.0, 0.01), (14.6, 52.0, 0.02), "#7D7A78", rough=0.9)   # the lane itself
    for k in range(7):
        s.box((0.0, 6.0 - k * 6.0, 0.03), (0.25, 2.6, 0.02), "#E9E2D2")
    # Iris's house (picture right = -x side faces the lane: houses face +x/-x, built rotated as fronts toward the lane)
    homes = [(-1, -3.0, True), (-1, -12.0, False), (-1, -21.0, False), (1, -2.0, False), (1, -11.0, True),
             (1, -20.0, False), (1, -29.0, False), (-1, -30.0, False)]
    for i, (side, y, porch) in enumerate(homes):
        _house_on_side(s, side, y, mood, porch, i)
    for k in range(9):                                               # garden fence along the lane, picture right
        s.box((-8.0, 1.2 - k * 0.55, 0.75), (0.1, 0.2, 1.5), "#F4F0E6")
    s.box((-8.0, -1.0, 1.1), (0.12, 4.6, 0.16), "#F4F0E6")
    s.box((-8.0, -1.0, 0.45), (0.12, 4.6, 0.16), "#F4F0E6")
    T.planter(s, -10.8, 3.0, 2.6, 1.0)
    T.planter(s, 10.6, 4.2, 2.2, 1.0, flowers=("#F29E6B", "#F4F1EA", "#E8C547"))
    T.tree(s, -10.2, -6.4, 8.5, blossom=("#F6D7E2", "#FBE9EE"))
    T.tree(s, 10.4, -15.0, 9.0)
    T.tree(s, -10.6, -25.0, 8.0)
    T.bench(s, 10.2, -5.2, yaw=-90)
    for x, y in ((8.4, 7.0), (-8.6, -9.5), (8.4, -18.0), (-8.6, -27.0)):
        T.lamp_post(s, x, y, mood=mood, light=y > -12.0)
    s.box((9.9, 1.0, 0.7), (1.0, 5.0, 1.4), "#9A948C")                  # low wall and the ginger cat
    s.box((9.9, 1.0, 1.45), (1.15, 5.1, 0.15), "#7C9A62")
    s.box((9.9, 1.6, 1.85), (0.6, 0.9, 0.55), "#D9822B")
    s.box((9.9, 2.2, 2.3), (0.5, 0.5, 0.5), "#D9822B")
    for e in (-1, 1):
        s.box((9.9 + e * 0.17, 2.2, 2.62), (0.14, 0.14, 0.2), "#D9822B", yaw=45)
    s.box((0.0, -40.0, 6.0), (40.0, 1.0, 12.0), "#C9D6DE" if mood == "day" else "#38405E")   # distant rooftops
    for k in range(9):
        h = 6 + (k * 37 % 5)
        s.box((-16 + k * 4.2, -39.0, h / 2), (3.6, 1.0, h), ("#B9A99A", "#A99686", "#C2B4A4")[k % 3])
        if mood != "day":
            s.lit((-16 + k * 4.2, -38.4, h * 0.6), (0.8, 0.1, 0.9), T.WARM, 0.8)
    if mood == "night":
        s.disc((-10.0, -60.0, 26.0), 6.0, s.glow("#FFF3D6", 1.0))
        s.point((0.0, 12.0, 7.0), "#FFE2C4", 380.0, 3.0)                 # soft fill so faces read at night
    elif mood == "sunset":
        s.point((0.0, 12.0, 7.0), "#FFD7B0", 260.0, 3.0)
    s.build()


def _house_on_side(s, side, y, mood, porch, i):
    """A town_kit house turned to face the lane: side -1 sits at x < 0 (picture right) facing +x."""
    import math
    import bpy
    before = set(bpy.data.objects)
    keep = s._batch
    import sets
    s._batch = sets.Batch("rowan_house_%d" % i)
    T.house(s, 0.0, 0.0, w=7.0, d=6.0, h=8.4 + (i % 3) * 1.2, mood=mood, porch=porch, i=i + (side > 0) * 2)
    s._batch.build(True)
    s._batch = keep
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new("rowan_house_root_%d" % i, None)
    s.col.objects.link(root)
    for o in new:
        if o.parent is None:
            o.parent = root
    root.rotation_euler = (0.0, 0.0, math.radians(-90.0 if side < 0 else 90.0))
    root.location = (side * 13.5, y, 0.0)
