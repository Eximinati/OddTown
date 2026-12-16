"""Story props for the sect-on-the-peaks world (original procedural geometry), registered into proplib.
Every builder fills a proplib.Kit: parts hang from k.root, base at z = 0, front facing +y, 1 unit = 1 stud.
Big things are built at full size; a plan moves and scales them with "path" keys.
"""
import math
import random

import bmesh
import bpy

import hero_kit as K
import murim_kit as M
import set_kit
import sets

_M = {}


def m(color, rough=0.6, metal=0.0, emit=0.0, spec=0.35):
    key = (color, rough, metal, emit, spec)
    try:
        if key not in _M or _M[key].name not in bpy.data.materials:
            _M[key] = K.mat("mp_%s" % color[1:], color, rough, metal, emit, spec)
    except ReferenceError:
        _M[key] = K.mat("mp_%s" % color[1:], color, rough, metal, emit, spec)
    return _M[key]


def glow(color, strength=1.4, alpha=1.0):
    return sets.emit_mat("mp_glow_%s" % color[1:], color, strength, alpha)


class P:
    """hero_kit shapes parented to a prop root."""

    def __init__(self, k):
        self.k, self.col, self.n = k, bpy.context.scene.collection, k.name

    def _own(self, ob):
        if ob.parent is None:
            ob.parent = self.k.root
        return ob

    def box(self, at, size, mat, rot=(0, 0, 0), bevel=0.05, **kw):
        return self._own(K.box(self.col, self.n, at, size, mat, None, rot=rot, bevel=min(bevel, min(size) * 0.3), **kw))

    def ball(self, at, radii, mat, rot=(0, 0, 0), sides=18):
        return self._own(K.ball(self.col, self.n, at, radii, mat, None, rot=rot, sides=sides))

    def loft(self, rings, mat, sides=20, power=2.0, smooth=True):
        return self._own(K.loft(self.col, self.n, rings, mat, None, sides=sides, power=power, smooth=smooth))

    def cyl(self, at, r, h, mat, r2=None, sides=20, smooth=True):
        x, y, z = at
        return self.loft([(x, y, z, r, r), (x, y, z + h, r if r2 is None else r2, r if r2 is None else r2)], mat, sides=sides, smooth=smooth)

    def tube(self, points, radii, mat, sides=8, flat=1.0):
        return self._own(K.tube(self.col, self.n, points, radii, mat, None, sides=sides, flat=flat))

    def ring(self, at, radius, thick, mat, rot=(0, 0, 0), n=32):
        return self._own(K.ring(self.col, self.n, at, radius, thick, mat, None, rot=rot, n=n))

    def poly(self, points, mat, depth=0.1):
        """A flat shape in the x-z plane, given a little thickness toward y."""
        bm = bmesh.new()
        front = [bm.verts.new((x, depth / 2, z)) for x, z in points]
        back = [bm.verts.new((x, -depth / 2, z)) for x, z in points]
        bm.faces.new(front)
        bm.faces.new(list(reversed(back)))
        for i in range(len(points)):
            j = (i + 1) % len(points)
            bm.faces.new((front[i], back[i], back[j], front[j]))
        return self._own(K.obj(self.col, self.n, bm, mat, None, smooth=False))


# ------------------------------------------------------------------ the three weapons

def heaven_sword(k):
    p = P(k)
    jade, silver, edge = m("#BFEBDD", 0.1, 0.5, 0.16), m("#C9D3E6", 0.2, 0.8), m("#7FE8D6", 0.2, 0.0, 1.0)
    p.poly([(-0.26, 1.35), (0.26, 1.35), (0.20, 4.60), (0.0, 5.10), (-0.20, 4.60)], jade, 0.12)
    p.tube([(0, 0.08, 1.5), (0, 0.08, 4.7)], 0.035, edge, sides=6)
    for sx in (-1, 1):                                                  # cloud-shaped guard
        for dx, dz, r in ((0.22, 1.30, 0.20), (0.48, 1.36, 0.17), (0.66, 1.50, 0.11)):
            p.ball((sx * dx, 0, dz), (r, 0.13, r), silver)
    p.ball((0, 0.06, 1.30), (0.16, 0.14, 0.16), edge)
    p.cyl((0, 0, 0.30), 0.12, 0.98, m("#2D4C7A"), sides=10)
    for z in (0.45, 0.7, 0.95):
        p.ring((0, 0, z), 0.125, 0.025, silver)
    p.ball((0, 0, 0.22), (0.17, 0.17, 0.17), silver)
    p.tube([(0, 0, 0.1), (0.10, 0.02, -0.3), (0.02, 0, -0.62)], [0.05, 0.11, 0.02], m("#E7E2FF"), sides=7)


def dragon_spear(k):
    p = P(k)
    black, gold, red = m("#17131A", 0.2, spec=0.7), m("#E6B54A", 0.22, 0.85, 0.15), m("#C4303A", 0.7)
    p.cyl((0, 0, 0.0), 0.10, 4.6, black, sides=10)
    for z in (0.15, 2.0, 4.45):
        p.cyl((0, 0, z), 0.14, 0.18, gold, sides=12)
    p.poly([(0.0, 4.6), (0.42, 5.15), (0.16, 5.35), (0.0, 6.25), (-0.16, 5.35), (-0.42, 5.15)], gold, 0.14)
    p.tube([(0, 0.09, 4.8), (0, 0.09, 6.0)], 0.03, m("#FFF0B0", emit=1.8), sides=6)
    rng = random.Random(4)
    for i in range(26):                                                # red horsehair tassel
        a = math.tau * i / 26
        p.tube([(math.cos(a) * 0.12, math.sin(a) * 0.12, 4.52), (math.cos(a) * 0.36, math.sin(a) * 0.36, 4.1 - rng.random() * 0.2),
                (math.cos(a) * 0.30, math.sin(a) * 0.30, 3.65 - rng.random() * 0.3)], [0.03, 0.028, 0.008], red, sides=5)


def founder_broom(k):
    p = P(k)
    wood, twig, cord = m("#8A5A3C", 0.85), m("#C49A54", 0.9), m("#B4453A", 0.8)
    handle = [(0.0, 0, 4.9), (0.10, 0, 4.0), (-0.08, 0, 3.0), (0.06, 0, 2.2), (0.0, 0, 1.55)]
    p.tube(handle, [0.11, 0.13, 0.12, 0.14, 0.15], wood, sides=9)
    p.ball((0.02, 0, 4.92), (0.15, 0.15, 0.13), wood)
    p.ball((0.12, 0.02, 3.1), (0.10, 0.09, 0.09), wood)                  # a knot
    rng = random.Random(9)
    for i in range(70):
        a, r = rng.uniform(0, math.tau), math.sqrt(rng.random())
        top = (math.cos(a) * 0.18 * r, math.sin(a) * 0.12 * r, 1.65)
        end = (math.cos(a) * 0.95 * r + rng.uniform(-0.05, 0.05), math.sin(a) * 0.55 * r, rng.uniform(-0.02, 0.35))
        mid = ((top[0] + end[0]) * 0.55, (top[1] + end[1]) * 0.55, 0.95)
        p.tube([top, mid, end], [0.045, 0.040, 0.016], twig if i % 3 else m("#A87F3E", 0.9), sides=5)
    for z, r in ((1.58, 0.24), (1.36, 0.30), (1.16, 0.38)):
        p.ring((0, 0, z), r, 0.055, cord)
    p.ball((0.62, 0.30, 0.55), (0.24, 0.03, 0.13), m("#6F8C3A", 0.4), rot=(0, 35, 10))   # the slimy dead leaf


def light_pillar(k):
    p = P(k)
    for r, a in ((0.22, 0.7), (0.45, 0.28), (0.8, 0.10)):
        p.cyl((0, 0, 0), r, 60.0, glow("#BFF4EA", 0.9, a * 0.7), sides=16)


def spirit_dragon(k):
    """The golden dragon that lives in the spear: a coil with a head."""
    p = P(k)
    gold = glow("#FFC24A", 1.0, 0.85)
    pts = [(math.cos(t * math.tau * 2.3) * (1.3 + 0.5 * t), math.sin(t * math.tau * 2.3) * (1.3 + 0.5 * t), 0.4 + 7.2 * t) for t in (i / 60 for i in range(61))]
    p.tube(pts, [0.06 + 0.42 * math.sin(math.pi * min(1.0, i / 66)) for i in range(61)], gold, sides=9)
    hx, hy, hz = pts[-1]
    p.ball((hx, hy + 0.1, hz + 0.25), (0.75, 0.6, 0.55), gold)
    p.ball((hx + 0.55, hy + 0.3, hz + 0.05), (0.55, 0.4, 0.28), gold)
    for sx in (-1, 1):
        p.tube([(hx + sx * 0.3, hy, hz + 0.65), (hx + sx * 0.8, hy - 0.2, hz + 1.3), (hx + sx * 0.7, hy - 0.3, hz + 1.8)], [0.14, 0.09, 0.02], gold, sides=6)
        p.ball((hx + 0.35, hy + 0.55 * sx * 0.6 + 0.3, hz + 0.45), (0.13, 0.13, 0.13), glow("#FFFFFF", 2.5))
        p.tube([(hx + 0.9, hy + sx * 0.25, hz), (hx + 1.6, hy + sx * 0.9, hz + 0.3), (hx + 1.9, hy + sx * 1.3, hz - 0.3)], [0.06, 0.035, 0.008], gold, sides=5)


# ------------------------------------------------------------------ small things

def leaf_frog(k):
    p = P(k)
    leaf, frog = m("#6F8C3A", 0.35), m("#58B24C", 0.3, spec=0.7)
    p.ball((0, 0, 0.05), (0.75, 0.5, 0.05), leaf)
    p.tube([(-0.95, 0, 0.05), (0.7, 0, 0.11)], 0.028, m("#52682C"), sides=5)
    p.ball((0.05, 0, 0.30), (0.30, 0.27, 0.22), frog)
    p.ball((0.05, 0.18, 0.34), (0.22, 0.16, 0.13), frog)
    for sx in (-1, 1):
        p.ball((0.05 + sx * 0.14, 0.17, 0.52), (0.11, 0.10, 0.11), frog)
        p.ball((0.05 + sx * 0.14, 0.265, 0.53), (0.055, 0.035, 0.055), m("#14140F", 0.1))
        p.ball((0.05 + sx * 0.30, 0.08, 0.14), (0.15, 0.20, 0.08), frog)
    p.ball((0.05, 0.33, 0.30), (0.12, 0.02, 0.015), m("#2E5A28"))


def bun(k):
    p = P(k)
    white = m("#F7EBD6", 0.55, emit=0.12)
    p.ball((0, 0, 0.30), (0.45, 0.45, 0.32), white)
    for i in range(8):
        a = math.tau * i / 8
        p.tube([(math.cos(a) * 0.20, math.sin(a) * 0.20, 0.56), (0, 0, 0.66)], [0.05, 0.02], white, sides=5)


def mooncake(k):
    p = P(k)
    crust, top = m("#C57F32", 0.45), m("#A8641F", 0.45)
    pts = [(math.cos(a) * 0.48, 0.48 + math.sin(a) * 0.48) for a in (math.pi * i / 14 for i in range(15))]
    p.poly(pts + [(-0.48, 0.34), (0.48, 0.34)], crust, 0.24)
    p.ball((0, 0.13, 0.62), (0.18, 0.03, 0.14), top)
    p.poly([(-0.55, 0.30), (0.55, 0.30), (0.42, 0.10), (-0.42, 0.10)], m("#F2ECDC", 0.9), 0.30)


def rice_pot(k):
    p = P(k)
    iron, soot = m("#201D22", 0.35, 0.5), m("#4A3A2C", 0.95)
    p.loft([(0, 0, 0.0, 0.55, 0.55), (0, 0, 0.25, 0.95, 0.95), (0, 0, 0.75, 1.05, 1.05), (0, 0, 1.15, 0.90, 0.90), (0, 0, 1.28, 1.0, 1.0)], iron, sides=24)
    p.cyl((0, 0, 1.28), 0.88, 0.05, soot)
    for sx in (-1, 1):
        p.ring((sx * 1.08, 0, 0.85), 0.20, 0.06, iron, rot=(90, 0, 0))
    rng = random.Random(5)
    for _ in range(40):                                                # the burnt crust round the foot
        a = rng.uniform(0, math.tau)
        p.ball((math.cos(a) * rng.uniform(0.6, 1.02), math.sin(a) * rng.uniform(0.6, 1.02), rng.uniform(-0.04, 0.22)),
               (rng.uniform(0.08, 0.2),) * 3, soot, sides=8)


def brick_stove(k):
    p = P(k)
    rng = random.Random(6)
    mortar = m("#7D6A60", 0.95)
    p.box((0, 0, 0.9), (3.3, 2.5, 1.8), mortar)
    for row in range(5):
        z = 0.2 + row * 0.36
        for i in range(6):
            x = -1.45 + i * 0.58 + (0.29 if row % 2 else 0.0)
            if x > 1.45:
                continue
            for y in (-1.26, 1.26):
                p.box((x, y, z), (0.52, 0.1, 0.31), m(rng.choice(("#A4503C", "#B45C44", "#92463A")), 0.85))
        for i in range(4):
            y = -0.9 + i * 0.6
            for x in (-1.66, 1.66):
                p.box((x, y, z), (0.1, 0.54, 0.31), m(rng.choice(("#A4503C", "#B45C44")), 0.85))
    p.box((0, 0, 1.86), (3.5, 2.7, 0.16), m("#5E514C", 0.7))
    p.box((0, 1.32, 0.55), (1.2, 0.1, 0.8), m("#1A1010"))
    p.box((0, 1.35, 0.35), (0.9, 0.06, 0.35), glow("#FF8A2A", 2.2))


def kitchen_hall(k):
    p = P(k)
    wall, wood, green, edge = m("#E2D2B4", 0.85), m("#8E342C", 0.5), m("#2F6E62", 0.45), m("#214E47", 0.5)
    p.box((0, 0, 0.2), (7.4, 4.4, 0.4), m("#A89F98", 0.8))
    p.box((0, 0, 2.1), (6.6, 3.6, 3.4), wall)
    for x in (-3.35, -1.2, 1.2, 3.35):
        p.cyl((x, 1.85, 0.4), 0.20, 3.45, wood, sides=12)
    p.box((0, 1.86, 1.55), (1.7, 0.12, 2.3), m("#5A2A20", 0.6))
    p.box((-0.42, 1.95, 1.55), (0.76, 0.1, 2.2), wood)
    p.box((0.56, 2.05, 1.55), (0.76, 0.1, 2.2), wood, rot=(0, 0, -26))       # one door flaps
    for x in (-2.3, 2.3):
        p.box((x, 1.84, 2.35), (1.35, 0.08, 1.1), glow("#FFD98E", 1.1))
        p.box((x, 1.91, 2.35), (0.08, 0.04, 1.1), wood)
        p.box((x, 1.91, 2.35), (1.35, 0.04, 0.08), wood)
    for side in (1, -1):                                                 # two roof slopes
        p.box((0, side * 1.18, 4.62), (8.0, 2.85, 0.24), green, rot=(-side * 30, 0, 0))
        for i in range(12):
            x = -3.75 + i * 0.68
            p.tube([(x, 0.0, 5.44), (x, side * 2.42, 4.04)], 0.075, edge, sides=6)
    p.tube([(-4.1, 0, 5.48), (4.1, 0, 5.48)], 0.20, m("#E7B04E", 0.35, 0.6), sides=8)
    for x in (-3.3, 3.3):
        p.box((x, 0, 4.35), (0.2, 3.3, 1.0), wall)
    p.box((2.2, -0.5, 5.6), (1.2, 1.2, 2.0), m("#A4503C", 0.85))                 # the fat chimney
    p.box((2.2, -0.5, 6.68), (1.5, 1.5, 0.22), m("#5E514C", 0.7))
    for i, (dx, dz, r) in enumerate(((0.1, 7.3, 0.45), (0.5, 8.0, 0.6), (0.2, 8.9, 0.75))):
        p.ball((2.2 + dx, -0.5, dz), (r, r, r * 0.8), glow("#D9D6EC", 0.9, 0.75))


def tea_table_set(k):
    p = P(k)
    wood, dark, jade = m("#6B3527", 0.35), m("#4E241B"), m("#4F8C7E", 0.2)
    p.box((0, 0, 1.25), (3.0, 1.8, 0.22), wood)
    for dx in (-1.25, 1.25):
        for dy in (-0.65, 0.65):
            p.box((dx, dy, 0.57), (0.2, 0.2, 1.14), dark)
    p.ball((0, 0, 1.68), (0.34, 0.34, 0.30), jade)
    p.tube([(0.3, 0, 1.66), (0.56, 0, 1.86), (0.62, 0, 2.0)], [0.08, 0.06, 0.05], jade)
    for dx in (-0.95, 0.95):
        p.cyl((dx, 0.3, 1.36), 0.15, 0.24, m("#F2EBDD", 0.25), r2=0.2)
    for i in range(3):
        p.ball((-0.55 + i * 0.3, -0.45, 1.5), (0.2, 0.2, 0.15), m("#F7EBD6", 0.55, emit=0.1))
    for x in (-2.3, 2.3):
        p.cyl((x, 0.2, 0.0), 0.55, 0.85, wood, r2=0.62)


def goose(k):
    p = P(k)
    white, orange = m("#F4F2EC", 0.55, emit=0.1), m("#F29A36", 0.4)
    p.ball((0, -0.05, 1.05), (0.55, 0.85, 0.55), white)
    p.ball((0, -0.85, 1.30), (0.22, 0.32, 0.20), white, rot=(30, 0, 0))
    p.tube([(0, 0.55, 1.30), (0, 0.80, 1.85), (0, 0.68, 2.35)], [0.24, 0.16, 0.14], white, sides=10)
    p.ball((0, 0.72, 2.45), (0.24, 0.28, 0.22), white)
    p.tube([(0, 0.95, 2.43), (0, 1.38, 2.36)], [0.11, 0.045], orange, sides=8, flat=0.6)
    for sx in (-1, 1):
        p.ball((sx * 0.20, 0.82, 2.52), (0.045, 0.05, 0.05), m("#141014", 0.1))
        p.ball((sx * 0.52, -0.15, 1.15), (0.12, 0.60, 0.36), white, rot=(12, 0, 0))
        p.tube([(sx * 0.22, 0, 0.65), (sx * 0.22, 0.05, 0.08)], 0.065, orange, sides=7)
        p.ball((sx * 0.22, 0.18, 0.06), (0.17, 0.28, 0.06), orange)


def duster(k):
    p = P(k)
    p.tube([(0, 0, 0), (0, 0, 1.5)], 0.08, m("#C79A4A", 0.3, 0.8))
    rng = random.Random(2)
    for _ in range(60):
        a, r = rng.uniform(0, math.tau), rng.uniform(0.15, 0.55)
        z = rng.uniform(1.4, 2.5)
        p.tube([(0, 0, 1.45), (math.cos(a) * r, math.sin(a) * r, z)], [0.06, 0.015], m(rng.choice(("#B8323C", "#E8B23C", "#F2EBDD")), 0.8), sides=5)


def paper_tao(k):
    """Tao, squashed flat (lies on the floor, seen from above; front = +y)."""
    p = P(k)
    for pts, color in (([(-0.75, 1.9), (0.75, 1.9), (0.95, 0.45), (-0.95, 0.45)], "#4F9290"),
                       ([(-0.95, 2.0), (-1.9, 1.3), (-1.6, 0.95), (-0.75, 1.55)], "#4F9290"),
                       ([(0.95, 2.0), (1.9, 2.6), (1.7, 2.95), (0.75, 2.35)], "#4F9290"),
                       ([(-0.75, 0.45), (-0.2, 0.45), (-0.5, -0.45), (-1.05, -0.3)], "#43505E"),
                       ([(0.2, 0.45), (0.75, 0.45), (1.1, -0.35), (0.55, -0.5)], "#43505E"),
                       ([(-0.82, 2.0), (0.82, 2.0), (0.82, 3.5), (-0.82, 3.5)], "#F2BE92")):
        p.poly(pts, m(color, 0.8, emit=0.1), 0.08)
    p.poly([(-0.9, 3.05), (0.9, 3.05), (0.9, 3.6), (-0.9, 3.6)], m("#1E1A1F", 0.7), 0.12)
    p.poly([(-0.82, 0.95), (0.82, 0.95), (0.82, 1.18), (-0.82, 1.18)], m("#B23A34"), 0.14)
    ink = m("#2A2326", 0.5)
    for sx in (-1, 1):                                                  # crossed-out eyes
        for d in (-1, 1):
            p.tube([(sx * 0.35 - 0.14, 0.09, 2.75 - 0.14 * d), (sx * 0.35 + 0.14, 0.09, 2.75 + 0.14 * d)], 0.035, ink, sides=5)
    p.tube([(-0.22, 0.09, 2.3), (0.0, 0.09, 2.38), (0.22, 0.09, 2.26)], 0.035, ink, sides=5)


def spirit_tao(k):
    """A see-through blue Tao: the life that just left."""
    p = P(k)
    g, deep = glow("#8FD8FF", 1.3, 0.55), glow("#1E4A78", 1.0, 0.85)
    p.box((0, 0, 2.95), (1.45, 1.25, 1.35), g, bevel=0.2)
    p.box((0, 0, 3.72), (1.6, 1.35, 0.32), g, bevel=0.1)
    p.loft([(0, 0, 0.85, 0.82, 0.5), (0, 0, 2.2, 0.66, 0.4)], g, power=4.0)
    p.tube([(0, 0, 0.95), (0.15, -0.1, 0.45), (-0.1, -0.15, -0.05)], [0.5, 0.25, 0.03], g)
    for sx in (-1, 1):
        p.tube([(sx * 0.75, 0, 2.1), (sx * 1.05, 0.1, 1.45), (sx * 0.95, 0.3, 1.0)], [0.22, 0.24, 0.16], g)
        p.box((sx * 0.32, 0.66, 2.95), (0.26, 0.04, 0.08), deep)
    p.box((0, 0.66, 2.55), (0.34, 0.04, 0.07), deep)


def sneeze_fan(k):
    """A cartoon sneeze: speed streaks and droplets bursting toward -y from z = 0."""
    p = P(k)
    rng = random.Random(8)
    for i in range(22):                                                 # streaks, all pointing away from the mouth
        a, b = rng.uniform(-1.05, 1.05), rng.uniform(-0.55, 0.30)
        d = (math.sin(a), -math.cos(a) * 0.7, math.sin(b))
        r0, r1 = rng.uniform(1.6, 2.6), rng.uniform(5.0, 8.5)
        p.tube([(d[0] * r0, d[1] * r0, d[2] * r0), (d[0] * r1, d[1] * r1, d[2] * r1)], [0.015, 0.085], glow("#D8FFFF", 0.95, 0.75), sides=5)
    for i in range(80):                                                 # droplets
        t = rng.uniform(0.25, 1.0)
        a, b = rng.uniform(-0.9, 0.9), rng.uniform(-0.45, 0.22)
        at = (math.sin(a) * 8 * t, -math.cos(a) * 8 * t, math.sin(b) * 7 * t)
        r = 0.07 + 0.30 * t * rng.random()
        p.ball(at, (r, r, r), glow(rng.choice(("#9BF2D8", "#7FDCE8", "#C9FFF0")), 1.1, 0.7), sides=8)


def dust_puff(k):
    p = P(k)
    rng = random.Random(12)
    for _ in range(70):
        a, r = rng.uniform(0, math.tau), math.sqrt(rng.random()) * 4.0
        s = rng.uniform(0.5, 1.5)
        p.ball((math.cos(a) * r, math.sin(a) * r * 0.6, rng.uniform(0.0, 3.6) * (1 - r / 5.0)), (s, s, s * 0.85),
               glow(rng.choice(("#E8D9AE", "#D9C79A", "#F3E8C8")), 0.85, 0.8), sides=8)


def dust_ring(k):
    """What is left where the moon was."""
    p = P(k)
    rng = random.Random(13)
    for _ in range(420):
        a, r = rng.uniform(0, math.tau), rng.gauss(4.4, 0.4)
        s = rng.uniform(0.05, 0.19)
        p.ball((math.cos(a) * r, 0, math.sin(a) * r), (s, s, s), glow("#DFE8FF", 1.4), sides=6)


# ------------------------------------------------------------------ the sky

def moon(k):
    """Radius 4; its middle at z = 0 (place it by its middle)."""
    p = P(k)
    p.ball((0, 0, 0), (4.0, 4.0, 4.0), m("#C9D2F0", 0.9, emit=0.28), sides=40)
    rng = random.Random(3)
    for _ in range(22):
        a, e = rng.uniform(-1.2, 1.2), rng.uniform(-1.1, 1.1)
        r = rng.uniform(0.2, 0.75)
        at = (math.sin(a) * math.cos(e) * 3.86, math.cos(a) * math.cos(e) * 3.86, math.sin(e) * 3.86)
        p.ball(at, (r, r * 0.45, r), m("#8D9AD0", 0.95, emit=0.16), rot=(0, 0, -math.degrees(a)), sides=12)


def _mountain(k, dirty):
    """The Walking Mountain. Middle of its flat top at z = 0; it hangs below and flies on a ring of violet fire."""
    p = P(k)
    rng = random.Random(17)
    rocks = ("#5E4A58", "#6E5866", "#4C3C4C") if dirty else ("#9E96B8", "#B4ADCC", "#8A83A8")
    p.loft([(0, 0, -15.0, 0.6, 0.6), (0.8, 0, -12.0, 3.4, 3.2), (-0.6, 0, -8.0, 6.6, 6.0), (0.5, 0, -4.0, 9.2, 8.2),
            (0, 0, -1.2, 11.0, 9.6), (0, 0, 0.0, 9.6, 8.4)], m(rocks[0], 0.95), sides=14, smooth=False)
    for _ in range(90):                                                 # crags
        a, z = rng.uniform(0, math.tau), rng.uniform(-11.0, -0.5)
        r = 2.0 + 9.0 * (1 + z / 13.0)
        s = rng.uniform(0.8, 2.3)
        p.box((math.cos(a) * r * 0.93, math.sin(a) * r * 0.82, z), (s, s, s * rng.uniform(0.8, 1.8)), m(rng.choice(rocks), 0.9 if dirty else 0.25),
              rot=(rng.uniform(-30, 30), rng.uniform(-30, 30), rng.uniform(0, 90)), bevel=0.2, segments=1)
    for x, y, h, r in ((-3.0, -1.0, 7.0, 3.0), (3.6, 0.6, 5.0, 2.4), (0.4, -3.0, 4.0, 2.0)):
        p.loft([(x, y, -0.4, r, r), (x * 0.95, y, h * 0.6, r * 0.55, r * 0.55), (x * 1.1, y, h, 0.3, 0.3)], m(rocks[1], 0.9), sides=9, smooth=False)
    # the hooked summit that snags the moon
    p.tube(K.cubic((-3.0, -1.0, 6.4), (-3.6, -1.0, 12.0), (0.6, -1.0, 14.0), (2.6, -1.0, 11.4), 14),
           [0.9 - i * 0.052 for i in range(15)], m(rocks[2], 0.9), sides=8)
    for x, y, w in ((-7.4, 4.6, 1.3), (6.2, 6.2, 1.0)):                          # waterfalls streaming off
        water = "#7A5A38" if dirty else "#DDF2FF"
        p.tube([(x, y, -0.2), (x * 1.12, y * 1.08, -3.5), (x * 1.20, y * 1.12, -9.0), (x * 1.24, y * 1.14, -15.0)],
               [w * 0.6, w, w * 1.1, 0.15], glow(water, 0.9, 0.75), sides=8, flat=0.3)
    for x, z in ((-8.6, 0.2), (-4.4, 1.0), (4.8, 1.0), (8.8, 0.2)):              # war banners
        p.tube([(x, 7.0, z - 0.4), (x, 7.0, z + 6.0)], 0.16, m("#2A1C22"))
        p.poly([(x + 0.15, z + 5.9), (x + 2.6, z + 5.6), (x + 2.2, z + 2.0), (x + 1.4, z + 3.0), (x + 0.15, z + 1.8)], m("#B02638", 0.8, emit=0.15), 0.12)
        k.root.children[-1].location.y = 7.0
    fire = glow("#B45CFF", 2.4, 0.9)
    for r, z, t in ((12.6, -5.0, 0.55), (13.6, -5.4, 0.22)):
        p.ring((0, 0, z), r, t, fire if t > 0.3 else glow("#FF7AD9", 1.8, 0.7), rot=(0, 0, 0), n=56)
    for i in range(30):
        a = math.tau * i / 30
        x, y = math.cos(a) * 12.6, math.sin(a) * 12.6
        p.tube([(x, y, -5.0), (x * 1.04, y * 1.04, -3.4 - rng.random()), (x * 1.02, y * 1.02, -2.0 - rng.random() * 1.4)], [0.5, 0.3, 0.02], fire, sides=6)
    iron = m("#7A5C4A", 0.4, 0.7)
    p.ring((0.0, 5.0, -15.6), 4.2, 0.62, iron, rot=(68, 0, 0), n=40)              # the iron mooring ring
    p.tube([(0, 0, -14.4), (0.0, 6.57, -11.7)], 0.55, iron, sides=10)                   # the ring hangs from this
    for i in range(12):
        a = math.tau * i / 12
        p.ball((math.cos(a) * 15.5, math.sin(a) * 9.0, -7.0 + 5.0 * math.sin(a * 2.0)), (rng.uniform(0.4, 1.0),) * 3, m(rocks[0], 0.9), sides=7)
    if dirty:
        for _ in range(130):                                            # mud and droppings
            a, z = rng.uniform(0.1, math.pi - 0.1), rng.uniform(-10.0, 0.3)
            r = 2.2 + 9.0 * (1 + z / 13.0)
            blob = rng.choice(("#5A3E24", "#6E4E2C", "#4A3A1E", "#D9D6C0", "#4F5A2A"))
            p.ball((math.cos(a) * r, math.sin(a) * r * 0.9, z), (rng.uniform(0.35, 1.1), 0.35, rng.uniform(0.3, 1.4)), m(blob, 0.5), sides=8)
        for _ in range(26):                                             # vines like unwashed hair
            a = rng.uniform(0.1, math.pi - 0.1)
            x, y = math.cos(a) * 10.4, math.sin(a) * 9.2
            p.tube([(x, y, -0.4), (x * 1.05, y * 1.05, -3.0), (x * 1.0, y * 1.02, -5.5 - rng.random() * 3)], [0.16, 0.12, 0.03], m("#4F6B2A", 0.9), sides=5)
    else:
        for _ in range(70):                                             # sparkles
            a, z = rng.uniform(0.0, math.pi), rng.uniform(-10.0, 4.0)
            r = 2.8 + 9.2 * (1 + min(z, 0) / 13.0)
            at = (math.cos(a) * r, math.sin(a) * r * 0.95, z)
            s = rng.uniform(0.14, 0.38)
            w = glow("#FFFFFF", 2.2)
            p.tube([(at[0] - s, at[1], at[2]), at, (at[0] + s, at[1], at[2])], [0.01, 0.08, 0.01], w, sides=4)
            p.tube([(at[0], at[1], at[2] - s), at, (at[0], at[1], at[2] + s)], [0.01, 0.08, 0.01], w, sides=4)
        for x, z in ((-9.5, -2.4), (-5.0, -7.0), (5.6, -6.0), (9.8, -2.8)):          # paper servants with mops
            y = 7.6
            p.tube([(x, y - 0.4, 0.3), (x, y, z + 1.6)], 0.05, m("#E8D9AE"), sides=5)
            p.poly([(x - 0.7, z), (x + 0.7, z), (x + 0.25, z + 1.5), (x - 0.25, z + 1.5)], m("#F4F0E4", 0.9, emit=0.2), 0.1)
            k.root.children[-1].location.y = y
            p.ball((x, y, z + 1.85), (0.42, 0.1, 0.42), m("#F4F0E4", 0.9, emit=0.2))
            p.tube([(x + 0.9, y, z - 0.2), (x + 0.35, y, z + 2.2)], 0.07, m("#8A5A3C"), sides=6)
            for i in range(9):
                p.tube([(x + 0.9, y, z - 0.1), (x + 0.55 + i * 0.09, y + 0.1, z - 0.8)], [0.07, 0.02], m("#9FD4E8", 0.6), sides=5)


def walking_mountain_dirty(k):
    _mountain(k, True)


def walking_mountain_clean(k):
    _mountain(k, False)


def ink_dragon(k):
    """Inkwhisker: a dragon painted in wet ink. It rises from z = 0; the head is near z = 13, facing +y."""
    p = P(k)
    black, grey, red = m("#14121A", 0.18, spec=0.8), glow("#4C5070", 0.9, 0.55), glow("#E0303A", 2.0)
    path = []
    for i in range(97):
        t = i / 96
        a = t * math.tau * 2.1
        path.append((math.sin(a) * (5.6 - 4.4 * t), math.cos(a) * 2.2 * (1 - t) - 0.6, -2.0 + 14.6 * t + 0.9 * math.sin(a * 2)))
    radii = [0.08 + 1.15 * math.sin(math.pi * min(1.0, i / 108)) for i in range(97)]
    p.tube(path, radii, black, sides=14)
    p.tube([(x + 0.5, y - 0.3, z + 0.35) for x, y, z in path], [r * 1.18 for r in radii], grey, sides=10)
    if human:                                                            # an eyebrow, so it reads as a face, not a window
        p.tube([(x, 0.3, 4.3 - 0.07 * x * x) for x in (-3.6, -2.0, 0.0, 2.0, 3.6)], [0.14, 0.34, 0.42, 0.34, 0.14], lid)
    rng = random.Random(21)
    for i in range(10, 92, 3):                                          # dry-brush mane and drips
        x, y, z = path[i]
        r = radii[i]
        p.tube([(x, y - 0.2, z + r * 0.8), (x - 0.5, y - 0.8, z + r + 1.0), (x - 1.3, y - 1.2, z + r + 1.1)], [0.22, 0.14, 0.01], black, sides=5, flat=0.35)
        if i % 9 == 1:
            p.ball((x, y + r * 0.6, z - r - rng.uniform(0.4, 2.0)), (0.2, 0.2, 0.34), black, sides=8)
    hx, hy, hz = path[-1]
    hz += 0.4
    p.ball((hx, hy, hz), (1.9, 1.5, 1.6), black)
    p.ball((hx, hy + 1.5, hz - 0.45), (1.35, 1.3, 0.85), black)                  # snout
    p.ball((hx, hy + 1.3, hz - 1.45), (1.1, 1.1, 0.4), black, rot=(-16, 0, 0))      # jaw
    p.box((hx, hy + 2.2, hz - 1.05), (1.5, 0.5, 0.45), m("#8A1F2C", 0.6))
    for i in range(6):
        p.tube([(hx - 0.7 + i * 0.28, hy + 2.55, hz - 0.8), (hx - 0.7 + i * 0.28, hy + 2.62, hz - 1.16)], [0.09, 0.01], m("#F4F0E4"), sides=5)
    p.ball((hx + 0.15, hy + 2.78, hz - 0.2), (0.46, 0.2, 0.38), m("#05040A", 0.05, spec=1.0))   # the blot on his nose
    for sx in (-1, 1):
        p.box((hx + sx * 0.82, hy + 1.36, hz + 0.42), (0.66, 0.12, 0.66), red)            # square seal eyes
        p.box((hx + sx * 0.82, hy + 1.44, hz + 0.42), (0.30, 0.05, 0.10), m("#FFE8E0", emit=1.0))
        p.box((hx + sx * 0.82, hy + 1.44, hz + 0.42), (0.10, 0.05, 0.30), m("#FFE8E0", emit=1.0))
        p.tube(K.cubic((hx + sx * 1.0, hy + 2.2, hz - 0.4), (hx + sx * 3.6, hy + 2.6, hz + 0.9), (hx + sx * 4.6, hy + 1.0, hz - 2.4), (hx + sx * 6.2, hy + 0.6, hz - 1.2), 18),
               [0.22 - i * 0.011 for i in range(19)], black, sides=7)
        p.tube([(hx + sx * 0.8, hy - 0.4, hz + 1.2), (hx + sx * 1.8, hy - 1.0, hz + 2.6), (hx + sx * 1.6, hy - 1.4, hz + 3.6)], [0.42, 0.24, 0.02], black, sides=8, flat=0.6)
    for sx, s in ((-1, 1.0), (1, 0.75)):                                  # claws flicking ink
        base = (sx * 3.4, 0.8, 4.6 + sx * 1.2)
        p.tube([(sx * 1.6, -0.4, 6.0 + sx), (sx * 3.0, 0.2, 5.4 + sx), base], [0.7, 0.45, 0.34], black, sides=9)
        for j in range(4):
            p.tube([base, (base[0] + sx * 0.8 * s, base[1] + 0.3, base[2] - 0.2 + j * 0.45), (base[0] + sx * 1.3 * s, base[1] + 0.7, base[2] - 0.7 + j * 0.5)], [0.2, 0.12, 0.01], black, sides=6)


def calligraphy_stroke(k):
    """The swept dragon: one flowing brush line streaming toward +x."""
    p = P(k)
    black = m("#14121A", 0.18, spec=0.8)
    pts = [(-22 + 44 * t, math.sin(t * 9) * 1.2, math.sin(t * 6.5) * 3.4 + 2.0 * t) for t in (i / 70 for i in range(71))]
    p.tube(pts, [0.04 + 1.5 * math.sin(math.pi * (i / 70)) ** 2 * (0.55 + 0.45 * math.sin(i * 0.45)) for i in range(71)], black, sides=10, flat=0.45)
    for i in range(5, 66, 6):
        x, y, z = pts[i]
        p.ball((x + 0.8, y, z - 1.8), (0.25, 0.25, 0.4), black, sides=8)


def life_lantern(k):
    """One of Tao's lives: a glowing red paper lantern; its middle at z = 0."""
    p = P(k)
    gold = m("#E7B04E", 0.3, 0.7)
    p.ball((0, 0, 0), (0.62, 0.62, 0.70), glow("#FF5A36", 1.5))
    for dz in (-0.72, 0.62):
        p.cyl((0, 0, dz), 0.32, 0.14, gold)
    for x in (-0.34, 0.0, 0.34):
        p.tube([(x, 0.52, 0.45), (x * 1.3, 0.63, 0.0), (x, 0.52, -0.45)], 0.022, gold, sides=5)
    p.tube([(0, 0, 0.75), (0, 0, 2.2)], 0.035, m("#3A2A22"), sides=5)
    p.tube([(0, 0, -0.72), (0, 0, -1.55)], [0.10, 0.02], gold, sides=6)


def life_lantern_dead(k):
    p = P(k)
    p.ball((0, 0, 0), (0.56, 0.56, 0.64), m("#4B3236", 0.9))
    for dz in (-0.66, 0.56):
        p.cyl((0, 0, dz), 0.30, 0.13, m("#6E5A38", 0.6))
    p.tube([(0, 0, 0.7), (0, 0, 2.2)], 0.035, m("#2A201C"), sides=5)


def sky_carp(k):
    """A koi as long as a temple hall that swims through the air (+x is its head)."""
    p = P(k)
    white, orange = m("#F6F1EA", 0.35, emit=0.18), m("#F27C2E", 0.35, emit=0.22)
    p.ball((0, 0, 0), (5.0, 1.5, 1.9), white, sides=28)
    for x, z, r in ((2.2, 0.9, 1.5), (-0.8, 1.1, 1.7), (-3.0, 0.5, 1.0)):
        p.ball((x, 0, z), (r, 1.35, r * 0.6), orange)
    p.poly([(-4.4, 0.3), (-7.4, 2.4), (-6.4, 0.0), (-7.4, -2.2), (-4.4, -0.3)], orange, 0.25)
    p.poly([(-1.0, 1.6), (0.6, 3.1), (1.8, 1.7)], orange, 0.2)
    p.poly([(0.0, -1.5), (-2.0, -3.0), (-1.2, -1.4)], white, 0.2)
    for sy in (-1, 1):
        p.ball((3.6, sy * 1.0, 0.4), (0.42, 0.3, 0.42), m("#14101A", 0.1))
        p.tube([(4.7, sy * 0.5, -0.4), (5.8, sy * 0.9, -0.9), (6.2, sy * 1.2, -2.2)], [0.14, 0.09, 0.02], orange, sides=6)


def crane_flock(k):
    """A skein of white cranes, about 14 studs across."""
    p = P(k)
    white, dark = m("#F4F6FF", 0.5, emit=0.5), m("#2A2A38")
    rng = random.Random(31)
    for i in range(11):
        side = -1 if i % 2 else 1
        n = (i + 1) // 2
        x, y, z = side * n * 1.25 + rng.uniform(-0.3, 0.3), rng.uniform(-0.8, 0.8), -n * 0.42 + rng.uniform(-0.2, 0.2)
        p.ball((x, y, z), (0.16, 0.45, 0.14), white, sides=8)
        p.tube([(x, y + 0.4, z), (x, y + 0.85, z + 0.12)], [0.07, 0.04], white, sides=5)
        p.ball((x, y + 0.9, z + 0.13), (0.07, 0.09, 0.07), dark, sides=6)
        flap = rng.uniform(0.15, 0.6)
        for w in (-1, 1):
            p.tube([(x, y, z), (x + w * 0.55, y - 0.05, z + flap), (x + w * 1.1, y - 0.15, z + flap * 0.7)], [0.14, 0.11, 0.01], white, sides=5, flat=0.2)


def floating_rock(k):
    """A small sky island with a crooked pine."""
    p = P(k)
    rock = m("#5A5478", 0.95)
    p.loft([(0, 0, -3.0, 0.2, 0.2), (0.3, 0, -1.6, 1.4, 1.2), (0, 0, -0.2, 2.6, 2.0), (0, 0, 0.1, 2.3, 1.8)], rock, sides=9, smooth=False)
    p.cyl((0, 0, 0.05), 2.35, 0.2, m("#4E7A5A", 0.9))
    p.tube([(0.4, 0, 0.2), (0.7, 0, 1.2), (0.2, 0, 2.0), (0.6, 0, 2.6)], [0.25, 0.18, 0.13, 0.08], m("#4A2E2A"), sides=7)
    for x, z, r in ((0.2, 2.2, 1.0), (1.2, 2.7, 0.75), (-0.5, 2.9, 0.6)):
        p.ball((x, 0, z), (r, r * 0.8, r * 0.36), m("#2F5E4C", 0.9))


def blossom(k):
    """One big pink plum blossom; faces +y, middle at z = 0.4."""
    p = P(k)
    petal = m("#F08FBE", 0.6, emit=0.35)
    for i in range(5):
        a = math.tau * i / 5 + math.pi / 2
        p.ball((math.cos(a) * 0.24, 0, 0.4 + math.sin(a) * 0.24), (0.22, 0.07, 0.22), petal, sides=14)
    for i in range(5):
        a = math.tau * i / 5
        p.tube([(0, 0.07, 0.4), (math.cos(a) * 0.14, 0.16, 0.4 + math.sin(a) * 0.14)], 0.014, m("#FFE28A", emit=1.2), sides=4)
    p.ball((0, 0.09, 0.4), (0.09, 0.05, 0.09), m("#FFD24A", emit=0.6))


def eye_window(k, human=False):
    """Seen INSIDE a creature's eye: a wall of dark hide with an eye-shaped opening, placed by the opening's middle,
    between the camera and the person seen in the eye. Push the camera in to go through it."""
    p = P(k)
    hide, lid = m("#C98F6B" if human else "#0B0B10", 0.85), m("#5A3424" if human else "#1C1C26", 0.6)
    n, rx, rz = 72, 3.3, 3.3
    px, pz = (1.0, 1.3) if human else (0.3, 0.3)          # person: an almond; dragon: a square seal
    rings = (("#6B3A1F", 0.8), ("#F4EFEA", 0.95)) if human else (("#FF2A2A", 1.6), ("#7A0E12", 1.0))
    def rim(s, i):
        a = math.tau * i / n
        c, d = math.cos(a), math.sin(a)                                                 # a square seal, like the dragon's eyes
        return math.copysign(abs(c) ** px, c) * rx * s * (1.3 if human else 1.0), math.copysign(abs(d) ** pz, d) * (2.1 if human else rz) * s
    for s0, s1, mat in ((1.0, 1.14, glow(*rings[0])), (1.14, 1.3, glow(*rings[1])), (1.3, 14.0, hide)):
        for i in range(n):
            p.poly([rim(s0, i), rim(s1, i), rim(s1, i + 1), rim(s0, i + 1)], mat, depth=0.08)
    for part in (range(0, n // 2 + 1), range(n // 2, n + 1)):          # upper and lower lid
        pts = [(x, 0.2, z) for x, z in (rim(1.34, i) for i in part)]
        p.tube(pts, [0.16] + [0.38] * (len(pts) - 2) + [0.16], lid)
    p.box((0, 20.0, -3.37), (90.0, 40.0, 0.02), hide, bevel=0.0)          # hides the floor in front (opening middle at z 3.4)
    rng = random.Random(21)
    for _ in range(0 if human else 150):                                # scales around a creature's eye
        x, z = rim(rng.uniform(1.55, 3.4), rng.uniform(0, n))
        r = rng.uniform(0.25, 0.6)
        p.ball((x, 0.05, z), (r, 0.14, r * 0.8), lid, sides=8)
    for size in ((0.9, 0.05, 0.24), (0.24, 0.05, 0.9)):               # the same white cross the dragon's eyes carry
        p.box((-2.05, 0.14, 2.05), size, glow("#FFE8E0", 1.6))


def eye_window_human(k):
    eye_window(k, human=True)


BUILDERS = {f.__name__: f for f in (
    blossom,    life_lantern, life_lantern_dead, sky_carp, crane_flock, floating_rock,
    heaven_sword, dragon_spear, founder_broom, light_pillar, spirit_dragon, leaf_frog, bun, mooncake, rice_pot, brick_stove,
    kitchen_hall, tea_table_set, goose, duster, paper_tao, spirit_tao, sneeze_fan, dust_puff, dust_ring, moon,
    walking_mountain_dirty, walking_mountain_clean, ink_dragon, calligraphy_stroke, eye_window, eye_window_human)}
