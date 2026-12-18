"""Props for The Ninth Streetlight: the Tall Guest, its shadow hand, lamp eight, and the small things. Original geometry."""

import math

IRON, RUST, CARD = "#2B2B30", "#6E4232", "#E9E2D0"


def _post(k, awake):
    for sx in (-1.0, 1.0):
        k.box((0.45, 2.2, 0.4), (sx * 1.0, 0.3, 0.2), RUST, rot=(0, 0, sx * -28))       # root feet
    k.box((0.45, 2.0, 0.4), (0, -0.9, 0.2), RUST)
    k.cyl(0.34, 4.6, (0.45, 0, 2.3), RUST, rot=(0, 11, 0), sides=10)                     # two knee-like bends
    k.sphere(0.5, (0.9, 0, 4.6), RUST)
    k.cyl(0.3, 4.8, (0.35, 0, 7.0), RUST, rot=(0, -13, 0), sides=10)
    k.sphere(0.45, (-0.2, 0, 9.4), RUST)
    k.cyl(0.27, 3.0, (-0.1, 0.4, 10.8), RUST, rot=(-16, 4, 0), sides=10)                  # hooked neck
    k.box((3.4, 2.4, 3.6), (0, 1.0, 13.6), CARD, bevel=0.12)                              # card head
    k.box((3.9, 2.9, 0.4), (0, 1.0, 15.6), IRON)
    k.box((3.9, 2.9, 0.35), (0, 1.0, 11.65), IRON)
    y = 2.25
    if awake:
        for sx, sz, r in ((-0.8, 14.35, 0.66), (0.78, 14.05, 0.5)):          # hollow, uneven eyes
            k.sphere(r, (sx, y - 0.12, sz), "#140A0E", scale=(1.0, 0.3, 1.15))
            k.sphere(0.11, (sx * 0.82, y + 0.12, sz - 0.08), "#F2E9D8", scale=(1.0, 0.5, 1.0))
        k.box((3.0, 0.1, 0.75), (0, y - 0.02, 12.75), "#1A0508", rot=(0, -7, 0))          # a grin far too wide
        for i in range(9):
            x = (i - 4) * 0.33
            for up in (1, -1):
                k.box((0.2, 0.1, 0.2), (x + (0.16 if up < 0 else 0), y + 0.08, 12.75 + up * (0.3 - (i % 3) * 0.04) + x * 0.12), "#EFE6D0", rot=(0, 45, 0))
        for px, pz, ang, ln in ((-0.3, 15.1, 35, 0.9), (-0.05, 14.6, -30, 0.7), (-0.25, 14.1, 20, 0.5), (1.45, 13.3, 70, 0.8)):
            k.box((0.07, 0.08, ln), (px, y, pz), "#2A1710", rot=(0, ang, 0))      # cracks
    else:
        for sx in (-0.78, 0.78):
            k.box((0.9, 0.12, 0.14), (sx, y, 14.1), "#3A2E28")
        k.box((1.5, 0.12, 0.14), (0, y, 12.75), "#3A2E28")


def tall_post(k):
    _post(k, False)


def tall_post_awake(k):
    _post(k, True)


def _blob(k, pos, rx, ry, rz=0.12, ang=0.0, color="#120A1E"):
    k.sphere(1.0, pos, color, scale=(rx, ry, rz))


def _hand(k, curl):
    """Lies flat: the wrist at the origin, the fingers toward +x. curl > 0: the finger tips rise and close (gripping)."""
    _blob(k, (0.9, 0, 0.14), 2.4, 0.95)                                   # forearm
    _blob(k, (3.6, 0, 0.16), 2.0, 2.0)                                    # palm
    for y, ang, ln in ((-1.5, -17, 0.85), (-0.5, -5, 1.0), (0.5, 5, 1.05), (1.5, 17, 0.9)):
        for j in range(7):                                                # seven overlapping pieces = one long finger
            d = 4.8 + j * 0.62 * ln
            a = math.radians(ang)
            r = 0.58 - j * 0.045
            _blob(k, (d * math.cos(a), y + (d - 4.8) * math.sin(a), 0.16 + curl * j * j * 0.1), 0.62, r, 0.15 + curl * 0.25)
    for j in range(5):                                                    # thumb
        _blob(k, (3.0 + j * 0.55, 2.0 + j * 0.62, 0.16 + curl * j * j * 0.06), 0.62, 0.56 - j * 0.05, 0.15 + curl * 0.2)


def shadow_hand(k):
    _hand(k, 0.0)


def shadow_hand_grip(k):
    _hand(k, 0.9)


def _digit(k, n, color, emit):
    """A bold number on a dark plate, facing +y; the origin is its middle."""
    k.box((2.6, 0.24, 3.5), (0, -0.12, 0), "#F7EBD2", bevel=0.3)
    k.box((2.75, 0.2, 3.65), (0, -0.2, 0), "#6A3B2A", bevel=0.3)
    seg = {"a": ((1.5, 0.3, 0.36), (0, 0.1, 1.2)), "g": ((1.5, 0.3, 0.36), (0, 0.1, 0.0)), "d": ((1.5, 0.3, 0.36), (0, 0.1, -1.2)),
           "f": ((0.36, 0.3, 1.2), (0.62, 0.1, 0.6)), "b": ((0.36, 0.3, 1.2), (-0.62, 0.1, 0.6)),
           "e": ((0.36, 0.3, 1.2), (0.62, 0.1, -0.6)), "c": ((0.36, 0.3, 1.2), (-0.62, 0.1, -0.6))}     # +x is picture left
    on = {1: "bc", 2: "abged", 3: "abgcd", 4: "fgbc", 5: "afgcd", 6: "afgecd", 7: "abc", 8: "abcdefg", 9: "abcdfg"}[n]
    for s in on:
        k.box(seg[s][0], seg[s][1], color, emit=emit)


for _n in range(1, 10):
    globals()["num%d" % _n] = (lambda n: lambda k: _digit(k, n, "#C0322A" if n == 9 else "#3B2A52", 0.0))(_n)


def shadow_wall(k):
    k.box((7.0, 0.3, 7.6), (0, -0.2, 3.8), "#E4C9A6", bevel=0.15)
    k.box((7.6, 0.5, 0.4), (0, -0.2, 7.8), "#8A5A38")


def _shadow_kid(k, larm, rarm, lleg, rleg, lean):
    ink = "#241634"
    k.box((1.7, 0.08, 2.0), (0, 0.02, 3.0), ink, rot=(0, lean, 0))
    k.box((1.25, 0.08, 1.25), (-lean * 0.03, 0.02, 4.75), ink, rot=(0, lean, 0), bevel=0.3)
    for side, up in ((1, larm), (-1, rarm)):
        a = math.radians(up)                                              # 0 = hanging, 180 = straight up
        k.box((0.7, 0.08, 2.0), (side * (1.05 + 0.95 * math.sin(a)), 0.02, 3.8 - 0.95 * math.cos(a)), ink, rot=(0, -side * up, 0))
    for side, out in ((1, lleg), (-1, rleg)):
        a = math.radians(out)
        k.box((0.8, 0.08, 2.0), (side * (0.45 + 0.9 * math.sin(a)), 0.02, 2.0 - 0.95 * math.cos(a)), ink, rot=(0, -side * out, 0))


def shadow_kid_a(k):
    _shadow_kid(k, 150, 40, 30, 0, -10)


def shadow_kid_b(k):
    _shadow_kid(k, 40, 150, 0, 30, 10)


def shadow_kid_c(k):
    _shadow_kid(k, 160, 160, 25, 25, 0)


def _trim_lamp(k, lit):
    k.cyl(0.4, 0.4, (0, 0, 0.2), IRON, sides=12)
    k.cyl(0.18, 5.4, (0, 0, 2.7), IRON, sides=10)
    k.box((1.3, 1.3, 0.2), (0, 0, 5.45), IRON)
    k.box((0.95, 0.95, 1.2), (0, 0, 6.15), "#F2B45C" if lit else "#4A4652", emit=0.35 if lit else 0.0)
    for sx in (-0.52, 0.52):
        for sy in (-0.52, 0.52):
            k.box((0.13, 0.13, 1.3), (sx, sy, 6.15), IRON)
    k.box((1.4, 1.4, 0.25), (0, 0, 6.9), IRON)


def trim_lamp_off(k):
    _trim_lamp(k, False)


def trim_lamp_on(k):
    _trim_lamp(k, True)


def lamp_eight(k):
    """The origin is where it hangs: the lantern is 3.4 below, so a pitch on the path swings it like a pendulum."""
    for i in range(6):
        k.torus(0.17, 0.05, (0, 0, -0.3 - i * 0.42), IRON, rot=(90, 0, 90 * (i % 2)), seg=12, ring=6)
    k.box((1.5, 1.5, 0.25), (0, 0, -2.75), IRON)
    k.box((1.0, 1.0, 1.4), (0, 0, -3.55), "#F2B45C", emit=0.35)
    for sx in (-0.55, 0.55):
        for sy in (-0.55, 0.55):
            k.box((0.14, 0.14, 1.5), (sx, sy, -3.55), IRON)
    k.box((1.3, 1.3, 0.2), (0, 0, -4.35), IRON)


def lamp_eight_post(k):
    k.cyl(0.55, 0.5, (0, 0, 0.25), IRON, sides=12)
    k.cyl(0.24, 9.0, (0, 0, 4.5), IRON, sides=10)
    k.box((2.4, 0.24, 0.24), (-1.2, 0, 9.0), IRON)


def red_ball(k):
    k.sphere(0.55, (0, 0, 0.55), "#D62B2B", rough=0.25)
    k.torus(0.55, 0.06, (0, 0, 0.55), "#F4F1EC", seg=24, ring=6)


def warning_board(k):
    """A row of nine little posts and a person leaning away from the ninth."""
    k.box((5.2, 0.2, 2.6), (0, 0, 1.3), "#B08A5A", bevel=0.05)
    for i in range(9):
        x, h = 1.9 - i * 0.45, 1.5 if i == 8 else 1.1
        k.box((0.09, 0.06, h), (x, 0.14, 0.45 + h / 2), "#1B1512")
        k.box((0.26, 0.06, 0.24), (x, 0.14, 0.55 + h), "#1B1512")
    k.box((0.2, 0.06, 0.6), (-2.2, 0.14, 1.0), "#A8452F", rot=(0, -24, 0))
    k.sphere(0.17, (-2.34, 0.14, 1.45), "#A8452F")
    k.box((0.9, 0.05, 0.12), (-1.9, 0.14, 0.45), "#1B1512")


def brass_pole(k):
    k.cyl(0.14, 6.2, (0, 0, 0), "#C99A2E", sides=10)
    k.torus(0.3, 0.08, (0.25, 0, 3.2), "#C99A2E", rot=(90, 0, 0), seg=16, ring=6)
    k.cyl(0.36, 0.55, (0, 0, -3.2), "#C99A2E", sides=12)


def pole_half(k):
    k.cyl(0.14, 3.0, (0, 0, 0.18), "#C99A2E", rot=(0, 90, 0), sides=10)
    k.box((0.45, 0.3, 0.3), (1.6, 0, 0.2), "#C99A2E", rot=(0, 35, 20))


def shutter_bar(k):
    k.box((5.6, 0.45, 0.55), (0, 0, 0.3), "#8A5A38", bevel=0.2)


def grab_arm(k):
    """The Tall Guest's arm: the shoulder at the origin, reaching 4.6 studs toward +x, fingers closed round a pole."""
    k.cyl(0.24, 4.0, (2.0, 0, 0), "#1B1028", rot=(0, 90, 0), sides=10)
    k.sphere(0.55, (4.2, 0, 0), "#1B1028")
    for z in (-0.5, 0.0, 0.5):
        k.torus(0.42, 0.14, (4.75, 0, z), "#1B1028", rot=(0, 0, 0), seg=16, ring=6)


BUILDERS = {n: f for n, f in list(globals().items()) if callable(f) and not n.startswith("_")}
