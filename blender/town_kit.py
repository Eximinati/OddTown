"""Reusable town components for the Phase 3B romance sets (original procedural geometry, Style 02 friendly).

Every component takes a set_kit.Set and world coordinates (camera usually on the +y side looking towards -y).
Boxes are batched per material by set_kit, so a lived-in street stays a few objects to draw. `mood` is the set's
lighting mood ("day", "sunset", "night"): windows, lamps and string lights glow at sunset and night only, and point
lights are added only at night and only near the stage (camera-aware detail).

    mood_of(lk)                          "day" | "sunset" | "night" from the look the renderer chose
    house(s, x, y, ...)                  a two-storey house facing +y: windows, shutters, door, porch, roof, chimney
    window(s, x, y, z, ...)              a framed pane (lit at night), optional shutters, curtains and a flower box
    lamp_post(s, x, y, ...)              a street lamp; glows (and lights the stage) at night
    bench(s, x, y, yaw)                  slatted park bench
    tree(s, x, y, ...)                   trunk + layered cube crown; blossom colours optional
    planter(s, x, y, ...)                a box of flowers
    fence(s, x0, x1, y)                  white pickets
    shopfront(s, x, y, ...)              shop with a striped awning, display window and sign board
    string_lights(s, a, b, ...)          a sagging line of warm bulbs
    fountain(s, x, y, ...)               round fountain with a basin and a spout
    fantasy_house(s, x, y, ...)          timber-frame storybook house with an overhanging upper floor and a crooked roof
    lantern(s, x, y, z, ...)             a floating paper lantern
    glow_flowers(s, x, y, ...)           a patch of softly glowing fantasy flowers
    room(s, ...)                         an interior: floor, walls as cutaways, a window, skirting
    sofa / table / floor_lamp / shelf / rug   interior furniture
"""
import math

import sets

WALL_TONES = ("#EED9BE", "#E3C7A6", "#D5DDC4", "#F2DCC6", "#E7D2B0", "#D8E0DA", "#EBCFC4")
TRIMS = ("#F7F1E5", "#EFE6D2")
ROOFS = ("#B95C47", "#4E7A93", "#5C8A6C", "#C98A4B", "#7B5B76")
SHUTTERS = ("#3F6E8C", "#7C9A62", "#A8573F", "#C9942B", "#6E5A84")
WARM = "#FFD08A"


def mood_of(lk):
    name = (lk or {}).get("name", "day")
    if (lk or {}).get("night") or name in ("night", "moonlit"):
        return "night"
    if name in ("dusk", "dusk_clear", "hero_golden"):
        return "sunset"
    return "day"


def _rot(x, y, yaw, px, py):
    c, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return x + px * c - py * s_, y + px * s_ + py * c


def window(s, x, y, z, w=1.5, h=1.9, mood="day", frame="#F7F1E5", shutters=None, curtains=None, box=None, glow=1.0):
    """A pane on a wall whose outer face is at y (facing +y)."""
    s.box((x, y + 0.06, z), (w + 0.36, 0.12, h + 0.36), frame)
    pane = "#9FC4D6" if mood == "day" else WARM
    if mood == "day":
        s.box((x, y + 0.02, z), (w, 0.06, h), pane, rough=0.15, spec=0.8)
    else:
        s.lit((x, y + 0.02, z), (w, 0.06, h), pane, (0.9 if mood == "sunset" else 1.5) * glow)
    s.box((x, y + 0.12, z), (0.08, 0.06, h), frame)
    s.box((x, y + 0.12, z + h * 0.1), (w, 0.06, 0.08), frame)
    if curtains:
        for e in (-1, 1):
            s.box((x + e * w * 0.36, y + 0.09, z + 0.05), (w * 0.26, 0.04, h * 0.95), curtains)
    if shutters:
        for e in (-1, 1):
            s.box((x + e * (w / 2 + 0.42), y + 0.14, z), (0.62, 0.12, h + 0.2), shutters)
            for k in range(4):
                s.box((x + e * (w / 2 + 0.42), y + 0.21, z - h / 2 + 0.3 + k * h / 4.2), (0.5, 0.04, 0.06),
                      shutters, rough=0.6)
    s.box((x, y + 0.26, z - h / 2 - 0.22), (w + 0.6, 0.5, 0.14), frame)
    if box:
        s.box((x, y + 0.42, z - h / 2 - 0.5), (w + 0.3, 0.5, 0.42), "#7A4F35")
        for k in range(7):
            s.box((x - w / 2 + k * w / 6, y + 0.45, z - h / 2 - 0.22 + (k % 2) * 0.08), (0.32, 0.32, 0.28),
                  box[k % len(box)], yaw=20 * k)


def house(s, x, y, w=7.0, d=6.0, h=8.6, wall=None, roof=None, trim="#F7F1E5", shutter=None, door="#3F6E8C",
          mood="day", porch=False, chimney=True, flowers=("#E86C8C", "#F2C94C", "#F4F1EA"), i=0, glow=1.0):
    """A house whose front wall faces +y; (x, y) is the centre of its footprint."""
    rng = s.rng
    wall = wall or WALL_TONES[i % len(WALL_TONES)]
    roof = roof or ROOFS[i % len(ROOFS)]
    shutter = shutter or SHUTTERS[i % len(SHUTTERS)]
    front = y + d / 2
    s.box((x, y, h / 2), (w, d, h), wall)
    s.box((x, front + 0.08, 0.6), (w + 0.2, 0.2, 1.2), "#B3AAA0")                    # stone base
    for e in (-1, 1):
        s.box((x + e * (w / 2 - 0.12), front + 0.1, h / 2), (0.3, 0.24, h), trim)    # corner boards
    s.box((x, front + 0.1, h * 0.5), (w + 0.1, 0.22, 0.26), trim)                     # floor band
    lit = [glow * (0.6 + 0.6 * rng.random()) for _ in range(4)]
    for k, (dx, z) in enumerate(((-w * 0.25, h * 0.73), (w * 0.25, h * 0.73), (w * 0.25, h * 0.28))):
        window(s, x + dx, front, z, mood=mood, shutters=shutter, box=flowers if z < h * 0.5 or k == 0 else None,
               curtains="#F4E6D0" if k % 2 == 0 else "#E8C4B8", glow=lit[k])
    dx = -w * 0.25
    s.box((x + dx, front + 0.08, 1.75), (1.7, 0.16, 3.5), trim)                       # door frame and panel
    s.box((x + dx, front + 0.14, 1.7), (1.35, 0.1, 3.2), door)
    for k in range(2):
        s.box((x + dx, front + 0.2, 0.9 + k * 1.45), (1.0, 0.05, 1.0), door, rough=0.55)
    s.ball((x + dx + 0.48, front + 0.26, 1.65), (0.09, 0.09, 0.09), "#D8B45A", sides=8)
    if mood != "day":
        s.lit((x + dx, front + 0.1, 3.0), (0.9, 0.06, 0.3), WARM, 1.2 * glow)
    if porch:
        s.box((x + dx, front + 1.1, 0.15), (3.0, 2.2, 0.3), "#C9BBA4")
        for e in (-1, 1):
            s.box((x + dx + e * 1.35, front + 2.0, 1.9), (0.22, 0.22, 3.5), trim)
        s.box((x + dx, front + 1.2, 3.7), (3.4, 2.6, 0.22), roof)
        s.lit((x + dx + 1.0, front + 0.3, 3.0), (0.3, 0.3, 0.4), WARM, 1.6 if mood != "day" else 0.2)
    else:
        s.box((x + dx, front + 0.55, 0.1), (1.9, 1.0, 0.2), "#C9BBA4")
    s.gable((x, y, h), (w + 0.8, d + 1.4, 3.2 + w * 0.12), roof)
    s.box((x, front + 0.7, h + 0.06), (w + 0.9, 0.3, 0.3), trim)
    if chimney:
        s.box((x + w * 0.28, y - d * 0.15, h + 2.6), (0.9, 0.9, 2.6), "#A96248")
        s.box((x + w * 0.28, y - d * 0.15, h + 3.95), (1.2, 1.2, 0.25), "#7E4636")


def lamp_post(s, x, y, h=6.4, mood="day", light=True, color="#2D2C33", glow=1.0):
    s.cyl((x, y, 0.0), 0.42, 0.35, color)
    s.cyl((x, y, 0.0), 0.16, h, color, sides=10)
    s.box((x, y, h + 0.1), (0.9, 0.9, 0.16), color)
    lit = mood != "day"
    if lit:
        s.lit((x, y, h - 0.45), (0.6, 0.6, 0.78), "#FFC77A", 1.6 * glow)
    else:
        s.box((x, y, h - 0.45), (0.6, 0.6, 0.78), "#EDE6D4", rough=0.2)
    s.box((x, y, h - 0.9), (0.78, 0.78, 0.12), color)
    if lit and light and mood == "night":
        s.point((x, y, h - 0.6), "#FFB867", 140.0 * glow, 0.6)


def bench(s, x, y, yaw=0.0, wood="#9A6A44", iron="#2F3236"):
    for k in range(4):
        px, py = _rot(x, y, yaw, 0.0, -0.35 + k * 0.24)
        s.box((px, py, 1.05), (3.2, 0.2, 0.1), wood, yaw=yaw)
    for k in range(3):
        px, py = _rot(x, y, yaw, 0.0, -0.62)
        s.box((px, py, 1.45 + k * 0.32), (3.2, 0.1, 0.2), wood, yaw=yaw)
    for e in (-1, 1):
        px, py = _rot(x, y, yaw, e * 1.45, 0.0)
        s.box((px, py, 0.5), (0.14, 1.1, 1.0), iron, yaw=yaw)
        px, py = _rot(x, y, yaw, e * 1.45, -0.62)
        s.box((px, py, 1.4), (0.14, 0.12, 1.0), iron, yaw=yaw)


def tree(s, x, y, h=7.0, crown=("#5E8F4A", "#6FA356", "#4F7D3F"), blossom=None, trunk="#6A4A34", spread=2.6):
    s.cyl((x, y, 0.0), 0.42, h * 0.6, trunk, r2=0.3, sides=10)
    for k in range(3):
        cz = h * (0.62 + 0.14 * k)
        sp = spread * (1.0 - 0.22 * k)
        s.cubes((x, y, cz), (sp, sp, sp * 0.62), int(26 - 6 * k), 0.95, crown)
        if blossom:
            s.cubes((x, y, cz + 0.2), (sp * 1.02, sp * 1.02, sp * 0.6), int(14 - 3 * k), 0.42, blossom)


def planter(s, x, y, w=2.4, d=1.0, flowers=("#E86C8C", "#F2C94C", "#F4F1EA", "#B98AD8"), wood="#7D5138"):
    s.box((x, y, 0.45), (w, d, 0.9), wood)
    s.box((x, y, 0.92), (w - 0.1, d - 0.1, 0.06), "#4A3A2C")
    n = int(w * 7)
    for k in range(n):
        s.box((x - w / 2 + 0.15 + (w - 0.3) * s.rng.random(), y + (s.rng.random() - 0.5) * (d - 0.3),
               1.05 + 0.25 * s.rng.random()), (0.28, 0.28, 0.24), flowers[k % len(flowers)], yaw=s.rng.uniform(0, 90))
    for k in range(int(w * 4)):
        s.box((x - w / 2 + 0.15 + (w - 0.3) * s.rng.random(), y + (s.rng.random() - 0.5) * (d - 0.3), 1.0),
              (0.2, 0.2, 0.35), "#5E8F4A", yaw=s.rng.uniform(-40, 40))


def fence(s, x0, x1, y, h=1.5, color="#F4F0E6"):
    s.box(((x0 + x1) / 2, y, h * 0.75), (x1 - x0, 0.12, 0.16), color)
    s.box(((x0 + x1) / 2, y, h * 0.3), (x1 - x0, 0.12, 0.16), color)
    xx = x0
    while xx <= x1 + 1e-6:
        s.box((xx, y + 0.08, h / 2), (0.2, 0.1, h), color)
        s.box((xx, y + 0.08, h + 0.08), (0.14, 0.1, 0.16), color, yaw=45)
        xx += 0.55


def shopfront(s, x, y, w=7.0, h=7.6, wall="#E9D5B8", awning=("#C24B4B", "#F4EDE2"), sign="#2F4B5C",
              goods=("#E8A33C", "#D1543C", "#86B04A", "#F2D27A"), mood="day", d=5.0, glow=1.0):
    front = y + d / 2
    s.box((x, y, h / 2), (w, d, h), wall)
    s.box((x, front + 0.1, h - 0.4), (w + 0.3, 0.3, 0.6), "#F7F1E5")
    s.box((x, front + 0.18, 4.15), (w * 0.7, 0.16, 0.85), sign)
    s.box((x, front + 0.27, 4.15), (w * 0.6, 0.04, 0.18), "#EBD9A8")
    win = w - 2.6
    s.box((x + 0.8, front + 0.06, 1.85), (win + 0.3, 0.12, 2.6), "#5A3E2C")
    if mood == "day":
        s.box((x + 0.8, front + 0.03, 1.9), (win, 0.06, 2.3), "#A8CBDA", rough=0.12, spec=0.8)
    else:
        s.lit((x + 0.8, front + 0.03, 1.9), (win, 0.06, 2.3), "#FFD9A0", 1.2 * glow)
    for k in range(10):
        s.box((x + 0.8 - win / 2 + 0.3 + k * (win - 0.6) / 9, front + 0.3, 0.95 + 0.25 * (k % 2)),
              (0.36, 0.36, 0.36), goods[k % len(goods)], yaw=15 * k)
    s.box((x + 0.8, front + 0.32, 0.75), (win, 0.5, 0.18), "#6B4A34")
    s.box((x - w / 2 + 0.95, front + 0.08, 1.7), (1.3, 0.16, 3.4), "#6B4A34")       # door
    n = int(w / 0.7)
    for k in range(n):                                                               # striped awning
        s.box((x - w / 2 + 0.35 + k * w / n, front + 0.9, 3.35), (w / n + 0.01, 1.8, 0.12), awning[k % 2],
              yaw=0.0)
        s.box((x - w / 2 + 0.35 + k * w / n, front + 1.78, 3.15), (w / n + 0.01, 0.08, 0.45), awning[k % 2])
    if mood == "night":
        s.point((x + 0.8, front + 1.2, 2.2), "#FFC68A", 90.0 * glow, 1.0)


def string_lights(s, a, b, sag=0.9, n=14, color="#FFD38A", mood="day", wire="#3A3530"):
    pts = []
    for k in range(n + 1):
        u = k / n
        pts.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u,
                    a[2] + (b[2] - a[2]) * u - sag * 4 * u * (1 - u)))
    s.tube(pts, 0.03, wire, sides=5)
    for p in pts[1:-1]:
        if mood == "day":
            s.box((p[0], p[1], p[2] - 0.18), (0.2, 0.2, 0.26), "#F3EBD8", rough=0.2)
        else:
            s.lit((p[0], p[1], p[2] - 0.18), (0.2, 0.2, 0.26), color, 2.2 if mood == "night" else 1.4)


def fountain(s, x, y, r=3.0, stone="#C9C2BA", water="#7FB6C8"):
    s.cyl((x, y, 0.0), r, 1.0, stone, sides=28)
    s.cyl((x, y, 0.98), r - 0.35, 0.06, water, sides=28, rough=0.1, spec=0.9)
    s.cyl((x, y, 1.0), 0.5, 1.8, stone, sides=14)
    s.cyl((x, y, 2.8), 1.3, 0.35, stone, r2=1.5, sides=20)
    s.cyl((x, y, 3.13), 1.15, 0.05, water, sides=20, rough=0.1, spec=0.9)
    s.ball((x, y, 3.6), (0.4, 0.4, 0.55), stone, sides=12)
    for k in range(8):
        a = k * math.tau / 8
        s.tube([(x + 0.3 * math.cos(a), y + 0.3 * math.sin(a), 3.9), (x + 0.9 * math.cos(a), y + 0.9 * math.sin(a), 3.6),
                (x + 1.2 * math.cos(a), y + 1.2 * math.sin(a), 3.2)], 0.05, "#CFEAF2", sides=5, rough=0.1)


def fantasy_house(s, x, y, w=6.0, d=5.4, h=9.0, plaster="#F1E6CF", beam="#5A3D2C", roof="#5E6E8E",
                  stone="#9C9488", mood="day", lean=4.0, sign=None, glow=1.0):
    """Storybook timber house facing +y: stone ground floor, jettied plaster upper floor with dark beams, steep
    slightly crooked roof, round attic window, hanging lantern."""
    front = y + d / 2
    s.box((x, y, 1.8), (w, d, 3.6), stone)
    for k in range(int(w / 1.1)):
        s.box((x - w / 2 + 0.55 + k * 1.1, front + 0.03, 0.6 + (k % 3) * 1.0), (1.0, 0.08, 0.5), "#B2AA9E")
    up = (w + 0.6, d + 0.4, h - 3.6)
    s.box((x, y + 0.2, 3.6 + up[2] / 2), up, plaster)
    uf = y + 0.2 + up[1] / 2
    for k in range(5):
        xx = x - up[0] / 2 + k * up[0] / 4
        s.box((xx, uf + 0.08, 3.6 + up[2] / 2), (0.24, 0.12, up[2]), beam)
    s.box((x, uf + 0.08, 3.7), (up[0], 0.14, 0.26), beam)
    s.box((x, uf + 0.08, h - 0.1), (up[0], 0.14, 0.26), beam)
    for k in range(2):
        xx = x - up[0] / 2 + (k + 1) * up[0] / 4
        s.tube([(xx - up[0] / 8, uf + 0.12, 3.8), (xx + up[0] / 8, uf + 0.12, h - 0.25)], 0.1, beam, sides=4)
    for dx in (-w * 0.27, w * 0.27):
        window(s, x + dx, uf, 3.6 + up[2] * 0.52, w=1.2, h=1.6, mood=mood, frame=beam, glow=glow)
    window(s, x + w * 0.22, front, 1.9, w=1.4, h=1.5, mood=mood, frame=beam, box=("#C96B9A", "#F2C94C", "#E8E0F2"),
           glow=glow)
    s.box((x - w * 0.22, front + 0.08, 1.5), (1.5, 0.16, 3.0), beam)
    s.box((x - w * 0.22, front + 0.14, 1.45), (1.2, 0.1, 2.8), "#7B4E9A" if sign is None else sign)
    roof_obj = s.gable((x, y + 0.2, h), (up[0] + 0.9, up[1] + 1.4, 4.6), roof)
    if roof_obj is not None:
        roof_obj.rotation_euler[1] = math.radians(lean)
    s.disc((x, uf + 0.75, h + 1.4), 0.55, s.glow(WARM, 1.3 * glow) if mood != "day" else s.mat("#9FC4D6", rough=0.2))
    lantern(s, x - w * 0.22 + 1.1, front + 0.9, 3.3, mood=mood, hanging=True, glow=glow)


def lantern(s, x, y, z, color="#FFB869", mood="day", hanging=False, glow=1.0, size=0.45):
    if hanging:
        s.tube([(x, y - 0.8, z + 0.9), (x, y, z + 0.9), (x, y, z + size)], 0.04, "#3A2E26", sides=5)
    s.box((x, y, z + size * 0.55), (size * 1.1, size * 1.1, 0.08), "#3A2E26")
    if mood == "day":
        s.box((x, y, z), (size, size, size * 1.1), "#F3D9A8", rough=0.3)
    else:
        s.lit((x, y, z), (size, size, size * 1.1), color, 2.0 * glow)
        if mood == "night" and glow >= 1.0:
            s.point((x, y + 0.3, z), color, 40.0 * glow, 0.4)


def glow_flowers(s, x, y, n=18, spread=1.2, colors=("#9FE0F0", "#F2B8E6", "#FFF0B8"), mood="day"):
    for k in range(n):
        px, py = x + (s.rng.random() - 0.5) * 2 * spread, y + (s.rng.random() - 0.5) * 2 * spread
        hh = 0.4 + 0.5 * s.rng.random()
        s.box((px, py, hh / 2), (0.06, 0.06, hh), "#4F7D5A")
        c = colors[k % len(colors)]
        if mood == "day":
            s.box((px, py, hh + 0.08), (0.22, 0.22, 0.18), c)
        else:
            s.lit((px, py, hh + 0.08), (0.2, 0.2, 0.16), c, 1.8)


# ------------------------------------------------------------------ interiors

def room(s, x0, x1, y0, y1, h=9.0, wall="#EAD9C3", floor=("#B07A4E", "#A36E45", "#BB8657"), skirting="#F4EEE2",
         window_at=None, mood="day"):
    """Floor planks, a back wall (y0) and side walls; walls are cutaways so any camera angle sees in."""
    for k in range(int((x1 - x0) / 1.2) + 1):
        s.box((x0 + 0.6 + k * 1.2, (y0 + y1) / 2, -0.04), (1.16, y1 - y0, 0.08), floor[k % len(floor)], rough=0.5)
    m = s.mat(wall, rough=0.85)
    back = sets.box(s.name + "_back", ((x0 + x1) / 2, y0 - 0.2, h / 2), (x1 - x0 + 0.8, 0.4, h), m)
    left = sets.box(s.name + "_left", (x0 - 0.2, (y0 + y1) / 2, h / 2), (0.4, y1 - y0, h), m)
    right = sets.box(s.name + "_right", (x1 + 0.2, (y0 + y1) / 2, h / 2), (0.4, y1 - y0, h), m)
    sets.cutaway([back], ((x0 + x1) / 2, y0, h / 2), (0, 1, 0))
    sets.cutaway([left], (x0, (y0 + y1) / 2, h / 2), (1, 0, 0))
    sets.cutaway([right], (x1, (y0 + y1) / 2, h / 2), (-1, 0, 0))
    s.box(((x0 + x1) / 2, y0 + 0.05, 0.35), (x1 - x0, 0.12, 0.7), skirting)
    if window_at is not None:
        wx, wz = window_at
        window(s, wx, y0, wz, w=3.0, h=3.2, mood=mood, curtains="#D98C7A", frame="#F7F1E5")


def sofa(s, x, y, color="#8C5A6E", w=4.6):
    s.soft((x, y, 0.75), (w, 1.9, 0.9), color)
    s.soft((x, y - 0.75, 1.9), (w, 0.5, 1.6), color)
    for e in (-1, 1):
        s.soft((x + e * (w / 2 - 0.25), y, 1.4), (0.5, 1.9, 1.0), color)
    for e in (-0.25, 0.25):
        s.soft((x + e * w, y - 0.1, 1.35), (w * 0.42, 1.4, 0.3), "#E8D7C2")
    s.box((x + w * 0.32, y - 0.3, 1.75), (0.7, 0.3, 0.7), "#E0B04A")


def table(s, x, y, w=2.4, d=1.4, h=1.6, wood="#8A5A3B"):
    s.soft((x, y, h), (w, d, 0.14), wood)
    for ex in (-1, 1):
        for ey in (-1, 1):
            s.box((x + ex * (w / 2 - 0.15), y + ey * (d / 2 - 0.15), h / 2), (0.14, 0.14, h), wood)


def floor_lamp(s, x, y, mood="day", h=5.2):
    s.cyl((x, y, 0.0), 0.5, 0.12, "#3A3530")
    s.cyl((x, y, 0.0), 0.07, h, "#3A3530", sides=8)
    if mood == "day":
        s.cyl((x, y, h - 0.6), 0.7, 0.9, "#F2E6CC", r2=0.45)
    else:
        s.cyl((x, y, h - 0.6), 0.7, 0.9, "#F2E6CC", r2=0.45)
        s.lit((x, y, h - 0.55), (0.6, 0.6, 0.7), WARM, 1.6)
        s.point((x, y, h - 0.4), "#FFC07A", 120.0, 0.8)


def shelf(s, x, y, w=3.0, h=5.5, wood="#7A5236"):
    s.box((x, y, h / 2), (w, 0.9, h), wood)
    for k in range(4):
        z = 0.9 + k * 1.25
        s.box((x, y + 0.1, z), (w - 0.2, 0.8, 0.08), "#5E3E28")
        xx = x - w / 2 + 0.25
        while xx < x + w / 2 - 0.3:
            bw = 0.16 + 0.12 * s.rng.random()
            s.box((xx + bw / 2, y + 0.15, z + 0.45), (bw, 0.6, 0.8 + 0.2 * s.rng.random()),
                  s.rng.choice(("#A8573F", "#3F6E8C", "#E0B04A", "#6F8F5E", "#EDE4D2", "#7B5B76")))
            xx += bw + 0.03


def rug(s, x, y, w=5.0, d=3.4, color="#C9876A", border="#EAD6B6"):
    s.box((x, y, 0.02), (w, d, 0.04), border)
    s.box((x, y, 0.03), (w - 0.4, d - 0.4, 0.04), color)
