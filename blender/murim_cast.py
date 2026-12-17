"""The Nine Lantern Sect: six people who are deliberately drawn in six different ways, on the shared jointed rig
(elbows and knees bend). body.type in the identity record picks the design:
  cube_disciple, painted_heroine, river_stone, porcelain_doll, watercolour_man, brass_lord.
Original procedural geometry.
"""
import math
import random

from mathutils import Matrix

import hero_kit as K
import jointed_rig as J

SIDES = (("Left", -1.0), ("Right", 1.0))


def _m(name, rec, **extra):
    """Materials from the record's outfit colours; extra: key -> colour, or (colour, keyword arguments)."""
    def p(key, color, **kw):
        kw.setdefault("rough", 0.7)
        return K.mat("%s_%s" % (name, key), color, **kw)
    m = {k: p(k, v) for k, v in rec["outfit"].items() if str(v).startswith("#")}
    m["skin"] = p("skin", rec["skin"]["color"], rough=0.6, emit=0.1)
    m["hair"] = p("hair", rec["hair"]["color"], rough=0.45, spec=0.5)
    for key, v in extra.items():
        color, kw = v if isinstance(v, tuple) else (v, {})
        m[key] = p(key, color, **kw)
    return m


def _limb(col, label, rings, material, power=2.0, sides=18):
    return K.loft(col, label, [(0, 0, z, r, r * 1.05) for z, r in rings], material, sides=sides, power=power)


def _pair(make):
    return tuple(make(side, sx) for side, sx in SIDES)


def _blossom(col, name, at, r, mat, heart, parent):
    for i in range(5):
        a = math.tau * i / 5
        K.ball(col, name + "_petal", (at[0] + math.cos(a) * r, at[1], at[2] + math.sin(a) * r), (r * 0.72, r * 0.3, r * 0.72), mat, parent, sides=10)
    K.ball(col, name + "_heart", (at[0], at[1] + r * 0.3, at[2]), (r * 0.4,) * 3, heart, parent, sides=8)


# ------------------------------------------------------------------ Tao: a cube boy lost in a big robe

TAO = dict(thigh=0.80, shin=0.85, torso=1.45, neck=0.05, head_half=0.72, shoulder_x=0.80, shoulder_drop=0.28, hip_x=0.34,
           upper=0.82, fore=0.92)


def cube_disciple(rec, name, col, face):
    m = _m(name, rec, nose="#E4584A", dark="#2A2326", cloth="#EDE6D6")
    head = K.head_mesh(col, name + "_Head", K.face_mat(name + "_face", rec["skin"]["color"], face, base_emit=0.14),
                       radii=(0.76, 0.66, 0.72), box_power=7.0, chin=0.0, uv_w=2.75, uv_h=2.75, uv_z=-0.10)
    B = lambda n, at, size, mat, parent, **kw: K.box(col, name + n, at, size, mat, parent, **kw)
    B("_nose", (0, 0.69, -0.22), (0.17, 0.13, 0.15), m["nose"], head, bevel=0.03)
    for sx in (-1, 1):
        B("_ear", (sx * 0.80, -0.04, -0.14), (0.14, 0.24, 0.30), m["skin"], head, bevel=0.04)
        B("_side", (sx * 0.74, -0.08, 0.30), (0.20, 1.30, 0.56), m["hair"], head, bevel=0.06)
    B("_top", (0, -0.02, 0.68), (1.68, 1.44, 0.34), m["hair"], head, bevel=0.10)          # the rice-bowl cut
    B("_fringe", (0, 0.64, 0.46), (1.52, 0.16, 0.30), m["hair"], head, bevel=0.05)
    B("_back", (0, -0.66, 0.10), (1.60, 0.20, 0.92), m["hair"], head, bevel=0.06)
    for i in range(7):                                                                  # ragged fringe
        B("_tooth", (-0.60 + i * 0.20, 0.66, 0.27 - 0.05 * (i % 2)), (0.17, 0.12, 0.16), m["hair"], head, bevel=0.02)
    K.tube(col, name + "_tuft", K.cubic((0.0, 0.0, 0.82), (-0.06, 0.02, 1.16), (0.16, 0.04, 1.34), (0.40, 0.06, 1.20), 10),
           [0.13 - i * 0.012 for i in range(11)], m["hair"], head, sides=7)

    t = K.loft(col, name + "_Torso", [(0, 0, -0.76, 0.86, 0.54), (0, 0, -0.30, 0.74, 0.47), (0, 0, 0.30, 0.68, 0.44),
                                      (0, 0, 0.66, 0.70, 0.40), (0, 0, 0.74, 0.34, 0.26)], m["robe"], power=4.2, sides=28)
    for sx in (-1, 1):                                                                  # crossed collar
        K.tube(col, name + "_collar", [(sx * 0.34, 0.30, 0.74), (sx * 0.10, 0.47, 0.34), (-sx * 0.16, 0.50, -0.10)], 0.085, m["trim"], t, sides=8, flat=0.5)
    K.loft(col, name + "_sash", [(0, 0, -0.38, 0.80, 0.53), (0, 0, -0.12, 0.76, 0.51)], m["sash"], t, power=4.2, sides=28)
    for dx, ln in ((-0.12, 0.62), (0.06, 0.48)):
        B("_tail", (dx - 0.18, 0.55, -0.38 - ln / 2), (0.15, 0.05, ln), m["sash"], t, rot=(0, dx * 60, 0), bevel=0.02)
    B("_hanky", (0.36, 0.54, -0.40), (0.26, 0.06, 0.34), m["cloth"], t, rot=(0, -18, 0), bevel=0.03)
    for sx, ln in ((-1, 0.62), (0, 0.72), (1, 0.58)):                                    # the too-long robe skirt
        K.panel(col, name + "_skirt", t, (sx * 0.52, 0.46 - abs(sx) * 0.06, -0.68), 0.52, 0.60, ln, m["robe"], m["trim"], lean=(sx * 0.14, 0.10), point=0.06)
        K.panel(col, name + "_skirtback", t, (sx * 0.52, -0.44, -0.68), 0.54, 0.64, ln, m["robe"], m["trim"], lean=(sx * 0.14, -0.10), point=0.06)

    upper = _pair(lambda side, sx: _limb(col, "%s_%s Upper" % (name, side), [(-0.84, 0.27), (-0.30, 0.24), (0.02, 0.24), (0.14, 0.14)], m["robe"], 4.0))

    def fore(side, sx):
        arm = _limb(col, "%s_%s Fore" % (name, side), [(-0.66, 0.37), (-0.42, 0.31), (0.02, 0.26)], m["robe"], 4.0)
        K.loft(col, name + "_cuff", [(0, 0, -0.70, 0.39, 0.40), (0, 0, -0.58, 0.37, 0.38)], m["trim"], arm, power=4.0)
        B("_hand", (0, 0.02, -0.80), (0.36, 0.38, 0.30), m["skin"], arm, bevel=0.07)
        B("_thumb", (0.19 * K.inward(side), 0.10, -0.76), (0.12, 0.14, 0.20), m["skin"], arm, bevel=0.04)
        return arm

    thigh = _pair(lambda side, sx: _limb(col, "%s_%s Thigh" % (name, side), [(-0.80, 0.27), (0.0, 0.29), (0.10, 0.24)], m["pants"], 4.0))

    def shin(side, sx):
        leg = _limb(col, "%s_%s Shin" % (name, side), [(-0.66, 0.24), (-0.30, 0.27), (0.02, 0.26)], m["pants"], 4.0)
        B("_wrap", (0, 0, -0.60), (0.52, 0.56, 0.24), m["cloth"], leg, bevel=0.05)
        B("_shoe", (0, 0.12, -0.76), (0.54, 0.80, 0.18), m["dark"], leg, bevel=0.07)
        return leg

    return J.assemble(rec, name, col, TAO, t, head, upper, _pair(fore), thigh, _pair(shin))


# ------------------------------------------------------------------ Mei: a painted manhwa heroine

MEI = dict(thigh=1.36, shin=1.46, torso=1.45, neck=0.16, head_half=0.57, shoulder_x=0.62, shoulder_drop=0.24, hip_x=0.25,
           upper=0.98, fore=1.10)


def painted_heroine(rec, name, col, face):
    m = _m(name, rec, silver=("#C4CCE4", dict(rough=0.25, metal=0.7)), blossom=("#F58AB8", dict(emit=0.25)), dark="#2A1C2A")
    h = m["hair"]
    head = K.head_mesh(col, name + "_Head", K.face_mat(name + "_face", rec["skin"]["color"], face, base_emit=0.14),
                       radii=(0.50, 0.47, 0.56), chin=0.40, box_power=2.15, uv_w=2.05, uv_h=2.05, uv_z=-0.03)
    K.loft(col, name + "_neck", [(0, -0.02, -0.72, 0.13, 0.13), (0, 0, -0.40, 0.15, 0.15)], m["skin"], head)
    K.ball(col, name + "_nose", (0, 0.485, -0.13), (0.03, 0.035, 0.045), m["skin"], head, sides=10)
    K.ball(col, name + "_cap", (0, -0.16, 0.16), (0.58, 0.50, 0.53), h, head, rot=(12, 0, 0))
    locks = (((0.04, 0.28, 0.66), (-0.30, 0.62, 0.60), (-0.64, 0.36, 0.24), (-0.56, 0.20, -0.18), 0.17),
             ((0.04, 0.28, 0.66), (0.42, 0.62, 0.60), (0.70, 0.34, 0.20), (0.58, 0.22, -0.14), 0.15),
             ((0.00, 0.10, 0.74), (-0.60, 0.16, 0.76), (-0.72, -0.14, 0.20), (-0.56, -0.20, -0.60), 0.21),
             ((0.00, 0.10, 0.74), (0.62, 0.14, 0.74), (0.74, -0.14, 0.18), (0.58, -0.22, -0.62), 0.21))
    for i, (a, b, c, d, w) in enumerate(locks):
        K.tube(col, name + "_lock%d" % i, K.cubic(a, b, c, d, 12), [w * math.sin(math.pi * (0.14 + 0.84 * t / 12)) + 0.012 for t in range(13)], h, head, sides=9, flat=0.55)
    for sx in (-1, 1):                                                                  # long side strands
        K.tube(col, name + "_strand", K.cubic((sx * 0.48, 0.20, 0.20), (sx * 0.72, 0.34, -0.40), (sx * 0.46, 0.34, -0.90), (sx * 0.62, 0.24, -1.55), 14),
               [0.09 - i * 0.0052 for i in range(15)], h, head, sides=8, flat=0.5)
    K.ball(col, name + "_tie", (0, -0.34, 0.66), (0.26, 0.26, 0.24), h, head)               # the high tie
    for i, sx in enumerate((-0.45, -0.15, 0.15, 0.45)):                                  # the long fall of hair
        K.tube(col, name + "_fall%d" % i, K.cubic((sx * 0.3, -0.42, 0.70), (sx * 0.8, -1.05, 0.50), (sx * 1.3, -0.80, -1.20), (sx * 1.55, -0.95 - 0.1 * (i % 2), -2.95), 18),
               [0.16 + 0.22 * math.sin(math.pi * min(1.0, t / 16.0)) for t in range(18)] + [0.02], h, head, sides=10, flat=0.4)
    _blossom(col, name + "_pin", (0.34, -0.14, 0.72), 0.11, m["blossom"], m["gold"], head)
    K.tube(col, name + "_pinstick", [(-0.34, -0.30, 0.62), (0.46, -0.16, 0.76)], 0.025, m["gold"], head, sides=6)
    K.tube(col, name + "_hairribbon", K.cubic((0.0, -0.45, 0.76), (0.9, -0.7, 1.05), (1.1, -0.9, 0.1), (1.6, -0.8, 0.25), 16),
           [0.06 - i * 0.0028 for i in range(17)], m["ribbon"], head, sides=6, flat=0.25)

    t = K.loft(col, name + "_Torso", [(0, 0, -0.56, 0.50, 0.33), (0, 0.02, -0.10, 0.52, 0.35), (0, 0.04, 0.34, 0.66, 0.42),
                                      (0, 0, 0.74, 0.72, 0.36), (0, 0, 0.92, 0.36, 0.26)], m["robe"], sides=30, power=2.3)
    for sx in (-1, 1):
        K.tube(col, name + "_collar", [(sx * 0.30, 0.22, 0.92), (sx * 0.16, 0.44, 0.56), (-sx * 0.10, 0.42, 0.12)], 0.085, m["under"], t, sides=8, flat=0.45)
    K.loft(col, name + "_obi", [(0, 0.01, -0.46, 0.55, 0.38), (0, 0.02, -0.08, 0.57, 0.40)], m["under"], t, sides=30, power=2.4)
    K.ring(col, name + "_cord", (0, 0.02, -0.27), 0.57, 0.032, m["gold"], t, rot=(0, 0, 0))
    for sx in (-1, 1):
        K.tube(col, name + "_streamer", K.cubic((sx * 0.10, 0.42, -0.30), (sx * 0.34, 0.66, -1.1), (sx * 0.05, 0.62, -1.9), (sx * 0.55, 0.60, -2.5), 16),
               [0.075] * 14 + [0.05, 0.03, 0.01], m["gold"], t, sides=6, flat=0.2)
    for sx in (-1, 1):                                                                  # the long white robe, open at the front
        K.panel(col, name + "_front", t, (sx * 0.36, 0.34, -0.48), 0.42, 0.90, 2.30, m["robe"], m["silver"], lean=(sx * 0.36, 0.14), point=0.10, rows=10)
        K.panel(col, name + "_side", t, (sx * 0.54, 0.02, -0.48), 0.50, 1.00, 2.34, m["robe"], m["silver"], lean=(sx * 0.46, -0.04), point=0.10, rows=10)
        K.panel(col, name + "_rear", t, (sx * 0.30, -0.32, -0.48), 0.56, 1.00, 2.36, m["robe"], m["silver"], lean=(sx * 0.24, -0.20), point=0.10, rows=10)
    K.panel(col, name + "_underskirt", t, (0.0, 0.36, -0.48), 0.56, 0.90, 2.20, m["under"], m["gold"], lean=(0.0, 0.08), point=0.14, rows=10)
    for bx, bz, s in ((-0.62, -1.85, 1.0), (0.70, -1.35, 0.8)):                           # silver cranes on the skirt
        K.tube(col, name + "_wing", [(bx - 0.26 * s, 0.56, bz + 0.20 * s), (bx - 0.05 * s, 0.57, bz), (bx + 0.28 * s, 0.56, bz + 0.26 * s)], [0.012, 0.05 * s, 0.012], m["silver"], t, sides=6, flat=0.4)
        K.tube(col, name + "_cranehead", [(bx - 0.05 * s, 0.57, bz), (bx + 0.02 * s, 0.57, bz + 0.22 * s), (bx + 0.14 * s, 0.57, bz + 0.30 * s)], 0.024, m["silver"], t, sides=6)
        K.tube(col, name + "_cranelegs", [(bx - 0.05 * s, 0.57, bz), (bx - 0.14 * s, 0.57, bz - 0.28 * s)], 0.012, m["silver"], t, sides=5)

    upper = _pair(lambda side, sx: _limb(col, "%s_%s Upper" % (name, side), [(-0.98, 0.19), (-0.40, 0.17), (0.0, 0.18), (0.12, 0.09)], m["robe"]))

    def fore(side, sx):
        arm = _limb(col, "%s_%s Fore" % (name, side), [(-0.74, 0.22), (-0.40, 0.18), (0.02, 0.17)], m["robe"])
        K.loft(col, name + "_cuff", [(0, 0, -0.80, 0.235, 0.245), (0, 0, -0.72, 0.23, 0.24)], m["under"], arm)
        K.panel(col, name + "_sleeve", arm, (0.0, -0.12, -0.34), 0.34, 0.80, 0.80, m["robe"], m["silver"], lean=(0.0, -0.22), point=0.30)
        K.loft(col, name + "_wrist", [(0, 0, -0.95, 0.075, 0.08), (0, 0, -0.72, 0.095, 0.10)], m["skin"], arm, sides=12)
        K.hand(col, name, arm, K.inward(side), m["skin"], z=-0.98)
        return arm

    thigh = _pair(lambda side, sx: _limb(col, "%s_%s Thigh" % (name, side), [(-1.36, 0.14), (-0.2, 0.22), (0.10, 0.18)], m["under"]))

    def shin(side, sx):
        leg = _limb(col, "%s_%s Shin" % (name, side), [(-1.34, 0.10), (-0.8, 0.14), (0.02, 0.14)], m["under"])
        K.loft(col, name + "_boot", [(0, 0, -1.40, 0.14, 0.16), (0, 0, -1.10, 0.13, 0.14), (0, 0, -0.98, 0.15, 0.16)], m["dark"], leg)
        K.loft(col, name + "_toe", [(0, 0.16, -1.44, 0.12, 0.26), (0, 0.14, -1.34, 0.11, 0.22)], m["dark"], leg)
        return leg

    return J.assemble(rec, name, col, MEI, t, head, upper, _pair(fore), thigh, _pair(shin), torso_scale=(0.84, 0.90, 0.90))


# ------------------------------------------------------------------ Senior Bo: a huge young man of river stone

BO = dict(thigh=0.95, shin=1.00, torso=1.90, neck=0.0, head_half=0.46, shoulder_x=1.36, shoulder_drop=0.34, hip_x=0.55,
          upper=1.10, fore=1.28)


def _rock(col, name, at, size, mat, parent, seed):
    r = random.Random(seed)
    return K.box(col, name, at, size, mat, parent, rot=(r.uniform(-7, 7), r.uniform(-7, 7), r.uniform(-9, 9)),
                 bevel=min(size) * 0.16, segments=1)


def river_stone(rec, name, col, face):
    m = _m(name, rec, dark=("#59636B", dict(rough=0.95)), moss=("#6F8A52", dict(rough=1.0)))
    head = K.head_mesh(col, name + "_Head", K.face_mat(name + "_face", rec["skin"]["color"], face, rough=0.9, base_emit=0.10),
                       radii=(0.47, 0.43, 0.46), box_power=4.0, chin=0.02, uv_w=1.70, uv_h=1.78, uv_z=-0.04)
    _rock(col, name + "_brow", (0, 0.36, 0.30), (0.90, 0.20, 0.20), m["dark"], head, 3)
    _rock(col, name + "_crown", (0.04, -0.04, 0.50), (0.60, 0.56, 0.24), m["dark"], head, 4)
    K.ball(col, name + "_mosscap", (-0.14, 0.0, 0.62), (0.30, 0.30, 0.12), m["moss"], head, sides=10)
    t = K.box(col, name + "_Torso", (0, 0, 0.14), (2.30, 1.14, 1.40), m["stone"], bevel=0.26, segments=1)
    t.data.transform(Matrix.Translation((0, 0, 0.14)))                    # keep the joint at the middle of the chest
    t.location = (0, 0, 0)
    _rock(col, name + "_belly", (0, 0.0, -0.62), (1.66, 1.00, 0.76), m["stone"], t, 5)
    for i, (x, z) in enumerate(((-0.56, 0.42), (0.56, 0.44))):
        _rock(col, name + "_pec", (x, 0.50, z), (0.96, 0.30, 0.68), m["stone_light"], t, 10 + i)
    for i, x in enumerate((-1.06, 1.06)):
        _rock(col, name + "_yoke", (x, -0.02, 0.76), (0.80, 0.94, 0.54), m["dark"], t, 20 + i)
    K.tube(col, name + "_sash", [(-0.98, 0.66, 0.78), (-0.34, 0.74, 0.20), (0.36, 0.70, -0.30), (0.90, 0.58, -0.72)], 0.19, m["sash"], t, sides=8, flat=0.3)
    K.loft(col, name + "_waist", [(0, 0, -0.98, 0.88, 0.56), (0, 0, -0.70, 0.92, 0.58)], m["sash"], t, power=4.0)
    K.panel(col, name + "_apron", t, (0.0, 0.58, -0.90), 0.70, 0.86, 0.72, m["cloth"], m["sash"], lean=(0.0, 0.08), point=0.16)

    def upper(side, sx):
        arm = K.loft(col, "%s_%s Upper" % (name, side), [(0, 0, -1.02, 0.30, 0.32), (0, 0, -0.52, 0.34, 0.36), (0, 0, -0.02, 0.30, 0.32)], m["stone"], sides=10, power=3.4)
        _rock(col, name + "_boulder", (0, 0, 0.0), (0.84, 0.86, 0.60), m["stone_light"], arm, 30)
        return arm

    def fore(side, sx):
        arm = _limb(col, "%s_%s Fore" % (name, side), [(-0.84, 0.34), (-0.40, 0.31), (0.04, 0.30)], m["stone"], 3.4, 10)
        _rock(col, name + "_fist", (0, 0.04, -1.04), (0.76, 0.76, 0.62), m["stone_light"], arm, 40)
        return arm

    thigh = _pair(lambda side, sx: _limb(col, "%s_%s Thigh" % (name, side), [(-0.95, 0.36), (0.0, 0.44), (0.10, 0.36)], m["pants"], 3.6, 12))

    def shin(side, sx):
        leg = _limb(col, "%s_%s Shin" % (name, side), [(-0.80, 0.40), (-0.40, 0.34), (0.02, 0.36)], m["stone"], 3.6, 10)
        _rock(col, name + "_foot", (0, 0.08, -0.81), (0.82, 0.80, 0.30), m["dark"], leg, 50)
        return leg

    return J.assemble(rec, name, col, BO, t, head, _pair(upper), _pair(fore), thigh, _pair(shin), head_scale=1.05)


# ------------------------------------------------------------------ Senior Lin: a tall porcelain doll

LIN = dict(thigh=1.50, shin=1.56, torso=1.60, neck=0.24, head_half=0.55, shoulder_x=0.58, shoulder_drop=0.24, hip_x=0.22,
           upper=1.04, fore=1.14)


def porcelain_doll(rec, name, col, face):
    white = rec["skin"]["color"]
    m = _m(name, rec, porcelain=(white, dict(rough=0.08, spec=0.9, emit=0.08)), blue=("#2D55A8", dict(rough=0.12, spec=0.8)),
           lacquer=(rec["hair"]["color"], dict(rough=0.08, spec=0.9)), red=("#B9323C", dict(rough=0.2)))
    head = K.head_mesh(col, name + "_Head", K.face_mat(name + "_face", white, face, rough=0.08, base_emit=0.08),
                       radii=(0.44, 0.43, 0.56), chin=0.34, box_power=2.0, uv_w=1.85, uv_h=1.95)
    K.loft(col, name + "_neck", [(0, -0.02, -0.86, 0.10, 0.10), (0, 0, -0.42, 0.12, 0.12)], m["porcelain"], head)
    for z in (-0.80, -0.70):
        K.ring(col, name + "_neckring", (0, -0.01, z), 0.115, 0.022, m["blue"], head, rot=(0, 0, 0))
    K.ball(col, name + "_cap", (0, -0.12, 0.22), (0.50, 0.46, 0.46), m["lacquer"], head, rot=(10, 0, 0))
    K.ball(col, name + "_bun", (0, -0.16, 0.82), (0.30, 0.30, 0.26), m["lacquer"], head)
    K.ring(col, name + "_bunring", (0, -0.14, 0.64), 0.19, 0.045, m["gold"], head, rot=(0, 0, 0))
    for sx in (-1, 1):
        K.tube(col, name + "_pin", [(sx * 0.18, -0.16, 0.80), (sx * 0.72, -0.18, 1.00)], 0.022, m["gold"], head, sides=6)
        K.ball(col, name + "_bead", (sx * 0.74, -0.18, 0.99), (0.06, 0.06, 0.06), m["red"], head, sides=8)
        K.tube(col, name + "_side", K.curve((sx * 0.40, 0.14, 0.30), (sx * 0.58, 0.20, -0.02), (sx * 0.44, 0.26, -0.34), 8), 0.055, m["lacquer"], head, sides=7, flat=0.6)
    t = K.loft(col, name + "_Torso", [(0, 0, -0.58, 0.40, 0.29), (0, 0, -0.14, 0.38, 0.28), (0, 0.04, 0.34, 0.56, 0.38),
                                      (0, 0, 0.74, 0.66, 0.34), (0, 0, 0.94, 0.30, 0.22)], m["porcelain"], sides=30, power=2.2)
    K.loft(col, name + "_belt", [(0, 0, -0.40, 0.43, 0.32), (0, 0, -0.10, 0.42, 0.31)], m["blue"], t, sides=30)
    K.loft(col, name + "_skirt", [(0, 0, -2.50, 1.02, 0.74), (0, 0, -2.00, 0.80, 0.58), (0, 0, -1.10, 0.54, 0.40), (0, 0, -0.52, 0.42, 0.30)], m["porcelain"], t, sides=36)
    for z, rx, ry in ((-2.44, 1.01, 0.735), (-2.20, 0.89, 0.645)):
        K.tube(col, name + "_band", [(math.sin(a) * rx, math.cos(a) * ry, z) for a in (math.tau * i / 36 for i in range(37))], 0.028, m["blue"], t, sides=6)

    def vine(cx, cy, cz, s, lean):                                                      # glaze painting
        K.tube(col, name + "_vine", K.cubic((cx - 0.22 * s, cy, cz - 0.30 * s), (cx + 0.34 * s * lean, cy, cz - 0.16 * s), (cx - 0.30 * s * lean, cy, cz + 0.20 * s), (cx + 0.14 * s, cy, cz + 0.42 * s), 14), 0.022, m["blue"], t, sides=5)
        for dx, dz in ((0.16, -0.10), (-0.14, 0.12), (0.12, 0.36)):
            _blossom(col, name + "_glaze", (cx + dx * s * lean, cy, cz + dz * s), 0.055 * s, m["blue"], m["red"], t)

    vine(-0.30, 0.66, -1.90, 1.3, 1)
    vine(0.38, 0.54, -1.30, 1.0, -1)
    vine(0.0, 0.40, 0.26, 0.6, 1)
    upper = _pair(lambda side, sx: _limb(col, "%s_%s Upper" % (name, side), [(-1.02, 0.13), (-0.2, 0.12), (0.02, 0.16), (0.12, 0.08)], m["porcelain"]))

    def fore(side, sx):
        arm = _limb(col, "%s_%s Fore" % (name, side), [(-0.92, 0.075), (-0.40, 0.11), (0.02, 0.12)], m["porcelain"])
        K.ball(col, name + "_elbowball", (0, 0, 0), (0.13, 0.13, 0.13), m["blue"], arm, sides=14)
        K.loft(col, name + "_sleeve", [(0, 0, -0.72, 0.27, 0.28), (0, 0, -0.20, 0.15, 0.16)], m["blue"], arm)
        K.hand(col, name, arm, K.inward(side), m["porcelain"], z=-0.98)
        if side == "Right":                                                             # the fan
            ribs = []
            for i in range(9):
                a = math.radians(-62 + i * 15.5)
                ribs.append((math.sin(a) * 0.72, 0.16, -0.98 - math.cos(a) * 0.72))
                K.tube(col, name + "_rib", [(0, 0.16, -0.98), ribs[-1]], 0.012, m["gold"], arm, sides=5)
            inner = [(p[0] * 0.34, p[1], -0.98 + (p[2] + 0.98) * 0.34) for p in ribs]
            K.sheet(col, name + "_fan", [inner, ribs], m["red"], arm, thickness=0.02, trim=m["gold"], trim_radius=0.016)
        return arm

    thigh = _pair(lambda side, sx: _limb(col, "%s_%s Thigh" % (name, side), [(-1.50, 0.10), (0.0, 0.16), (0.08, 0.12)], m["porcelain"]))

    def shin(side, sx):
        leg = _limb(col, "%s_%s Shin" % (name, side), [(-1.46, 0.08), (0.02, 0.11)], m["porcelain"])
        K.ball(col, name + "_kneeball", (0, 0, 0), (0.12, 0.12, 0.12), m["blue"], leg, sides=14)
        K.loft(col, name + "_shoe", [(0, 0.12, -1.55, 0.11, 0.24), (0, 0.10, -1.44, 0.10, 0.18)], m["blue"], leg)
        return leg

    return J.assemble(rec, name, col, LIN, t, head, upper, _pair(fore), thigh, _pair(shin), head_scale=1.04)


# ------------------------------------------------------------------ Senior Pomp: round, soft, outlined like a picture book

POMP = dict(thigh=0.62, shin=0.66, torso=1.80, neck=0.0, head_half=0.62, shoulder_x=1.02, shoulder_drop=0.50, hip_x=0.40,
            upper=0.74, fore=0.86)


def _ink_outline(col, ink, width):
    """A drawn line round every shape: a slightly bigger inside-out shell that only shows at the rim."""
    ink.use_backface_culling = True
    if hasattr(ink, "shadow_method"):
        ink.shadow_method = "NONE"
    for ob in list(col.objects):
        if ob.type == "MESH" and len(ob.data.materials) == 1 and "_face" not in ob.data.materials[0].name and len(ob.data.polygons) > 8:
            ob.data.materials.append(ink)
            mod = ob.modifiers.new("ink", "SOLIDIFY")
            mod.thickness, mod.offset = width, 1.0
            mod.use_flip_normals, mod.use_rim = True, False
            mod.material_offset = 1


def watercolour_man(rec, name, col, face):
    m = _m(name, rec, pink=("#F49A9A", dict(emit=0.25)), ink=("#3A2A33", dict(rough=1.0)), white="#F7F1E4",
           tea=("#8FBFB4", dict(rough=0.25)))
    head = K.head_mesh(col, name + "_Head", K.face_mat(name + "_face", rec["skin"]["color"], face, rough=1.0, base_emit=0.18),
                       radii=(0.68, 0.60, 0.60), box_power=2.3, chin=0.0, uv_w=2.35, uv_h=2.25, uv_z=-0.02)
    for sx in (-1, 1):
        K.ball(col, name + "_cheek", (sx * 0.43, 0.49, -0.20), (0.14, 0.06, 0.09), m["pink"], head, sides=12)
        K.ball(col, name + "_ear", (sx * 0.68, -0.02, -0.06), (0.09, 0.12, 0.16), m["skin"], head, sides=12)
        K.ball(col, name + "_tuft", (sx * 0.58, -0.14, 0.16), (0.22, 0.30, 0.30), m["hair"], head, sides=14)
    K.ball(col, name + "_knot", (0, -0.06, 0.62), (0.17, 0.17, 0.17), m["hair"], head, sides=14)
    K.ball(col, name + "_nose", (0, 0.61, -0.10), (0.09, 0.08, 0.08), m["pink"], head, sides=10)
    K.tube(col, name + "_chin", K.curve((-0.34, 0.46, -0.44), (0.0, 0.60, -0.56), (0.34, 0.46, -0.44), 8), 0.03, m["skin"], head, sides=6)
    t = K.loft(col, name + "_Torso", [(0, 0, -0.90, 0.62, 0.52), (0, 0.04, -0.62, 1.02, 0.86), (0, 0.08, -0.14, 1.14, 0.98),
                                      (0, 0.02, 0.42, 0.90, 0.76), (0, 0, 0.82, 0.62, 0.52), (0, 0, 0.98, 0.34, 0.30)], m["robe"], sides=32)
    for sx in (-1, 1):
        K.tube(col, name + "_collar", [(sx * 0.34, 0.32, 0.92), (sx * 0.22, 0.74, 0.50), (-sx * 0.04, 0.98, 0.04)], 0.10, m["white"], t, sides=8, flat=0.45)
    K.ring(col, name + "_belt", (0, 0.07, -0.36), 1.10, 0.085, m["sash"], t, rot=(0, 0, 0), n=32)
    for x, z in ((-0.62, 0.10), (0.66, -0.66), (0.50, 0.30)):                              # painted dots
        K.ball(col, name + "_dot", (x, 0.82, z), (0.11, 0.07, 0.11), m["trim"], t, sides=10)
    K.ball(col, name + "_pot", (-0.46, 1.04, -0.58), (0.25, 0.22, 0.22), m["tea"], t, sides=16)
    K.tube(col, name + "_spout", [(-0.66, 1.08, -0.60), (-0.84, 1.12, -0.46), (-0.88, 1.12, -0.36)], [0.06, 0.045, 0.035], m["tea"], t, sides=7)
    K.ring(col, name + "_handle", (-0.22, 1.08, -0.56), 0.12, 0.03, m["tea"], t)
    upper = _pair(lambda side, sx: _limb(col, "%s_%s Upper" % (name, side), [(-0.76, 0.27), (-0.3, 0.33), (0.04, 0.34), (0.20, 0.18)], m["robe"]))

    def fore(side, sx):
        arm = _limb(col, "%s_%s Fore" % (name, side), [(-0.56, 0.31), (-0.3, 0.27), (0.02, 0.26)], m["robe"])
        K.ring(col, name + "_cuff", (0, 0, -0.56), 0.30, 0.06, m["white"], arm, rot=(0, 0, 0))
        K.ball(col, name + "_hand", (0, 0.02, -0.72), (0.19, 0.17, 0.18), m["skin"], arm, sides=14)
        return arm

    thigh = _pair(lambda side, sx: _limb(col, "%s_%s Thigh" % (name, side), [(-0.62, 0.30), (0.05, 0.36)], m["pants"]))

    def shin(side, sx):
        leg = _limb(col, "%s_%s Shin" % (name, side), [(-0.52, 0.22), (0.02, 0.28)], m["pants"])
        K.ball(col, name + "_slipper", (0, 0.06, -0.48), (0.24, 0.27, 0.12), m["sash"], leg, sides=14)
        return leg

    rig = J.assemble(rec, name, col, POMP, t, head, upper, _pair(fore), thigh, _pair(shin))
    _ink_outline(rig["collection"], m["ink"], 0.035)
    return rig


# ------------------------------------------------------------------ Demon Lord Gahm: a lacquer-and-brass machine

GAHM = dict(thigh=1.34, shin=1.40, torso=1.85, neck=0.10, head_half=0.62, shoulder_x=1.16, shoulder_drop=0.30, hip_x=0.42,
            upper=1.08, fore=1.18)


def _gear(col, name, at, radius, mat, parent, teeth=10, axis="y"):
    x, y, z = at

    def point(a, r):
        return (x + math.cos(a) * r, y, z + math.sin(a) * r) if axis == "y" else (x, y + math.cos(a) * r, z + math.sin(a) * r)

    K.tube(col, name + "_wheel", [point(math.tau * i / 24, radius) for i in range(25)], radius * 0.22, mat, parent, sides=6)
    for i in range(teeth):
        K.box(col, name + "_tooth", point(math.tau * i / teeth, radius * 1.28), (radius * 0.26,) * 3, mat, parent, bevel=0.02)
    for i in range(3):
        a = math.pi * i / 3
        K.tube(col, name + "_spoke", [point(a + math.pi, radius), point(a, radius)], radius * 0.11, mat, parent, sides=5)


def brass_lord(rec, name, col, face):
    m = _m(name, rec, lacquer=("#151016", dict(rough=0.12, spec=0.8)), red=("#A8232E", dict(rough=0.25)),
           brass=("#C79A4A", dict(rough=0.28, metal=0.85)), eye=("#FF6A2A", dict(emit=2.2)))
    head = K.head_mesh(col, name + "_Head", K.face_mat(name + "_face", rec["skin"]["color"], face, rough=0.3, base_emit=0.22),
                       radii=(0.58, 0.40, 0.62), box_power=3.2, chin=0.24, uv_w=2.05, uv_h=2.15, uv_z=-0.03)
    K.tube(col, name + "_maskrim", [(math.sin(a) * 0.62, 0.20, math.cos(a) * 0.65 * (1.0 if math.cos(a) > 0 else 0.92)) for a in (math.tau * i / 32 for i in range(33))],
           0.05, m["brass"], head, sides=7)
    K.ball(col, name + "_helm", (0, -0.20, 0.20), (0.68, 0.46, 0.58), m["lacquer"], head)
    for sx in (-1, 1):                                                                  # root-like horns
        main = K.cubic((sx * 0.34, -0.10, 0.60), (sx * 0.80, -0.14, 1.00), (sx * 1.30, -0.10, 0.90), (sx * 1.34, -0.04, 1.62), 14)
        K.tube(col, name + "_horn", main, [0.15 - i * 0.0095 for i in range(15)], m["brass"], head, sides=8)
        for i, (dx, dz) in ((5, (0.10, 0.48)), (9, (0.40, 0.16))):
            p = main[i]
            K.tube(col, name + "_twig", [tuple(p), (p[0] + sx * dx * 0.6, p[1], p[2] + dz * 0.7), (p[0] + sx * dx, p[1], p[2] + dz)], [0.075, 0.05, 0.012], m["brass"], head, sides=6)
    t = K.loft(col, name + "_Torso", [(0, 0, -0.80, 0.60, 0.42), (0, 0, -0.20, 0.62, 0.46), (0, 0.02, 0.40, 0.98, 0.58),
                                      (0, 0, 0.84, 1.10, 0.52), (0, 0, 0.98, 0.50, 0.32)], m["lacquer"], power=3.2, sides=28)
    for z, rx, ry in ((0.80, 1.11, 0.53), (0.36, 0.95, 0.59), (-0.22, 0.63, 0.47)):
        K.tube(col, name + "_edge", [(math.sin(a) * rx * 1.01, math.cos(a) * ry * 1.02, z) for a in (math.tau * i / 30 for i in range(31))], 0.045, m["red"], t, sides=6)
    _gear(col, name + "_core", (0.0, 0.60, 0.34), 0.30, m["brass"], t)
    K.ball(col, name + "_heart", (0.0, 0.61, 0.34), (0.11, 0.07, 0.11), m["eye"], t, sides=10)
    for sx in (-1, 1):                                                                  # great shoulder plates
        for i in range(3):
            K.loft(col, name + "_pauldron", [(sx * (1.10 + i * 0.12), 0, 0.66 + i * 0.16, 0.48 - i * 0.09, 0.52 - i * 0.09),
                                             (sx * (1.16 + i * 0.14), 0, 0.82 + i * 0.16, 0.30 - i * 0.06, 0.40 - i * 0.07)], m["lacquer"], t, power=2.6)
            K.ring(col, name + "_pedge", (sx * (1.10 + i * 0.12), 0, 0.67 + i * 0.16), 0.50 - i * 0.09, 0.035, m["red"], t, rot=(0, 0, 0))
        rows = [[(sx * (1.55 + 0.45 * v) + u * (0.10 + 0.30 * v), -0.95 - 0.35 * v, 1.30 - 2.5 * v + 0.10 * math.sin(u * 5 + v * 7))
                 for u in (-1.0, -0.5, 0.0, 0.5, 1.0)] for v in (i / 8 for i in range(9))]      # two sleeves that float alone
        K.sheet(col, name + "_floatsleeve", rows, m["robe"], t, thickness=0.05, trim=m["brass"], trim_radius=0.03)
    K.loft(col, name + "_skirt", [(0, -0.04, -2.90, 1.36, 0.86), (0, 0, -1.90, 0.94, 0.62), (0, 0, -0.78, 0.64, 0.45)], m["robe"], t, sides=34, power=2.4)
    for sx in (-1, 0, 1):
        K.panel(col, name + "_tasset", t, (sx * 0.52, 0.48, -0.70), 0.42, 0.56, 1.10 if sx == 0 else 0.90, m["lacquer"], m["brass"], lean=(sx * 0.24, 0.30), point=0.26)
    upper = _pair(lambda side, sx: _limb(col, "%s_%s Upper" % (name, side), [(-1.08, 0.20), (-0.5, 0.25), (0.02, 0.28), (0.16, 0.14)], m["lacquer"], 3.0))

    def fore(side, sx):
        arm = _limb(col, "%s_%s Fore" % (name, side), [(-0.90, 0.20), (-0.40, 0.23), (0.02, 0.19)], m["lacquer"], 3.0)
        _gear(col, name + "_elbowgear", (sx * 0.26, 0.0, 0.0), 0.22, m["brass"], arm, 9, axis="x")
        K.loft(col, name + "_sleeve", [(0, -0.06, -1.00, 0.44, 0.48), (0, -0.02, -0.55, 0.30, 0.34), (0, 0, -0.18, 0.21, 0.22)], m["robe"], arm)
        K.ring(col, name + "_sleeveedge", (0, -0.06, -1.00), 0.46, 0.035, m["brass"], arm, rot=(0, 0, 0))
        K.hand(col, name, arm, K.inward(side), m["brass"], z=-1.04)
        return arm

    thigh = _pair(lambda side, sx: _limb(col, "%s_%s Thigh" % (name, side), [(-1.34, 0.20), (0.0, 0.30), (0.08, 0.24)], m["lacquer"], 3.0))

    def shin(side, sx):
        leg = _limb(col, "%s_%s Shin" % (name, side), [(-1.28, 0.24), (-0.6, 0.20), (0.02, 0.22)], m["lacquer"], 3.0)
        K.box(col, name + "_foot", (0, 0.14, -1.30), (0.52, 0.86, 0.24), m["brass"], leg, bevel=0.07)
        return leg

    return J.assemble(rec, name, col, GAHM, t, head, upper, _pair(fore), thigh, _pair(shin))


DESIGNS = {"cube_disciple": cube_disciple, "painted_heroine": painted_heroine, "river_stone": river_stone,
           "porcelain_doll": porcelain_doll, "watercolour_man": watercolour_man, "brass_lord": brass_lord}


def import_cast(cast_id, name=None, face_path=None):
    rec, name, col = K.begin(cast_id, name, face_path)
    return DESIGNS[rec["body"]["type"]](rec, name, col, face_path)
