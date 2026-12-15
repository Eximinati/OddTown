"""Style 03 Fantasy: storybook heroes with big glassy eyes, long wavy hair, layered cloaks, leather belts and buckled
boots. Original procedural geometry on the shared six-part rig (see CHARACTERS.md).
"""
import math

import hero_kit as K
import jointed_rig as J

SIDES = (("Left", -1.0), ("Right", 1.0))


def _head(col, name, rec, face_path, m):
    head = K.head_mesh(col, name + "_Head", K.face_mat(name + "_face", rec["skin"]["color"], face_path, base_emit=0.12),
                       radii=(0.50, 0.47, 0.56), chin=0.36, box_power=2.15, uv_w=2.05, uv_h=2.05, uv_z=-0.03)
    K.loft(col, name + "_neck", [(0, -0.02, -0.72, 0.15, 0.15), (0, 0, -0.40, 0.17, 0.17)], m["skin"], head)
    K.ball(col, name + "_nose", (0, 0.485, -0.13), (0.035, 0.04, 0.05), m["skin"], head, sides=10)
    for sx in (-1, 1):
        K.ball(col, name + "_ear", (sx * 0.51, -0.02, -0.06), (0.06, 0.10, 0.15), m["skin"], head)
        K.tube(col, name + "_drop", [(sx * 0.54, 0.02, -0.18), (sx * 0.55, 0.03, -0.30)], 0.012, m["gold"], head, sides=6)
        K.box(col, name + "_gem", (sx * 0.56, 0.03, -0.42), (0.11, 0.08, 0.22), m["gem"], head, rot=(0, 45, 0), bevel=0.03)
    h = m["hair"]
    K.ball(col, name + "_cap", (0, -0.17, 0.17), (0.60, 0.50, 0.52), h, head, rot=(12, 0, 0))
    K.ball(col, name + "_backfall", (0, -0.40, -0.14), (0.52, 0.28, 0.56), h, head)
    locks = (((0.20, 0.26, 0.66), (-0.20, 0.62, 0.66), (-0.66, 0.38, 0.32), (-0.60, 0.10, -0.06), 0.20),
             ((0.22, 0.22, 0.68), (0.50, 0.52, 0.66), (0.70, 0.30, 0.34), (0.60, 0.16, 0.02), 0.16),
             ((0.02, 0.06, 0.74), (-0.56, 0.20, 0.82), (-0.80, -0.10, 0.26), (-0.60, -0.14, -0.34), 0.23),
             ((0.18, 0.02, 0.74), (0.68, 0.18, 0.76), (0.80, -0.14, 0.24), (0.58, -0.28, -0.30), 0.22),
             ((-0.10, -0.16, 0.72), (-0.30, -0.66, 0.62), (-0.66, -0.50, 0.00), (-0.40, -0.46, -0.66), 0.23),
             ((0.14, -0.20, 0.72), (0.34, -0.72, 0.52), (0.10, -0.68, -0.08), (0.42, -0.52, -0.56), 0.24))
    for i, (a, b, c, d, w) in enumerate(locks):
        K.tube(col, name + "_lock%d" % i, K.cubic(a, b, c, d, 12), [w * math.sin(math.pi * (0.14 + 0.84 * t / 12)) + 0.012 for t in range(13)],
               h, head, sides=9, flat=0.6)
    for sx in (-1, 1):                                                   # loose strands by the cheeks
        K.tube(col, name + "_strand", K.cubic((sx * 0.46, 0.24, 0.30), (sx * 0.68, 0.36, 0.0), (sx * 0.46, 0.34, -0.30), (sx * 0.62, 0.22, -0.66), 10),
               [0.075 - i * 0.0065 for i in range(11)], h, head, sides=7, flat=0.5)
    K.tube(col, name + "_wisp", K.curve((0.10, 0.04, 0.72), (0.34, 0.08, 1.02), (0.02, 0.06, 0.96), 8), [0.03 - i * 0.003 for i in range(9)], h, head, sides=6)
    K.braid(col, name + "_braid", head, [(0.40, -0.34, -0.06), (1.05, -0.24, -0.44), (1.34, 0.02, -1.02), (1.20, 0.20, -1.70)],
            0.28, 0.15, h, m["ribbon"])
    K.ring(col, name + "_clip", (0.58, -0.04, 0.34), 0.11, 0.03, m["gold"], head, rot=(0, 90, 0))
    return head


def _torso(col, name, m):
    t = K.loft(col, name + "_Torso", [(0, 0, -0.56, 0.62, 0.39), (0, 0.02, -0.10, 0.66, 0.42), (0, 0.04, 0.40, 0.84, 0.48),
                                      (0, 0, 0.82, 0.92, 0.42), (0, 0, 1.00, 0.50, 0.32)], m["blouse"], sides=30, power=2.3)
    K.loft(col, name + "_corset", [(0, 0.01, -0.58, 0.66, 0.43), (0, 0.02, -0.14, 0.70, 0.46), (0, 0.04, 0.20, 0.80, 0.50)], m["leather"], t, sides=30, power=2.4)
    for z, r in ((-0.50, 0.68), (-0.18, 0.71), (0.12, 0.78)):
        pts = [(math.sin(a) * r, 0.02 + math.cos(a) * 0.49, z) for a in (math.tau * i / 24 for i in range(25))]
        K.tube(col, name + "_belt", pts, 0.036, m["dark"], t, sides=7)
        K.box(col, name + "_buckle", (0.0, 0.53, z), (0.18, 0.05, 0.12), m["gold"], t, bevel=0.02)
    for sx in (-1, 1):
        K.tube(col, name + "_harness", [(sx * 0.62, 0.34, 0.78), (sx * 0.40, 0.52, 0.50), (sx * 0.30, 0.52, 0.16)], 0.05, m["dark"], t, flat=0.4)
        K.box(col, name + "_clip", (sx * 0.42, 0.56, 0.48), (0.12, 0.05, 0.14), m["gold"], t, bevel=0.02)
    for i in range(8):                                                   # sun brooch
        a = math.tau * i / 8
        K.box(col, name + "_ray", (math.cos(a) * 0.17, 0.56, 0.70 + math.sin(a) * 0.17), (0.20 if i % 2 == 0 else 0.13, 0.04, 0.06),
              m["gold"], t, rot=(0, -math.degrees(a), 0), bevel=0.012)
    K.ring(col, name + "_brooch", (0, 0.57, 0.70), 0.11, 0.035, m["gold"], t)
    K.box(col, name + "_stone", (0, 0.59, 0.70), (0.11, 0.06, 0.11), m["gem"], t, rot=(0, 45, 0), bevel=0.035)
    K.tube(col, name + "_hood", [(-0.40, 0.52, 0.66), (-0.82, 0.24, 0.92), (-0.66, -0.46, 1.04), (0.0, -0.70, 1.02), (0.66, -0.46, 1.04),
                                 (0.82, 0.24, 0.92), (0.40, 0.52, 0.66)], [0.05, 0.12, 0.21, 0.26, 0.21, 0.12, 0.05], m["cape"], t, sides=14)
    K.cape(col, name + "_cape", t, m["cape"], m["gold"], top_z=0.90, bottom_z=-3.20, top_w=1.05, bottom_w=2.55, back=-0.62)
    for s in (-1, 1):                                                    # gold scrollwork at the lower corners
        scroll = K.cubic((s * 1.80, -0.56, -2.30), (s * 0.90, -0.92, -2.20), (s * 1.00, -0.90, -1.55), (s * 1.50, -0.76, -1.66), 16)
        K.tube(col, name + "_scroll", scroll, [0.036 - i * 0.0015 for i in range(17)], m["gold"], t, sides=6)
    K.loft(col, name + "_hips", [(0, 0, -1.02, 0.68, 0.40), (0, 0, -0.78, 0.74, 0.44), (0, 0, -0.52, 0.64, 0.40)], m["legging"], t, power=2.6)
    K.panel(col, name + "_tabard", t, (0.02, 0.47, -0.56), 0.46, 0.62, 1.05, m["teal"], m["gold"], lean=(0.04, 0.10), point=0.32)
    for sx in (-1, 1):
        K.panel(col, name + "_frontskirt", t, (sx * 0.46, 0.43, -0.56), 0.42, 0.66, 1.20, m["blouse"], m["gold"], lean=(sx * 0.24, 0.10), point=0.36)
        K.panel(col, name + "_sideskirt", t, (sx * 0.74, 0.12, -0.54), 0.50, 0.84, 1.45, m["wine"], m["gold"], lean=(sx * 0.46, -0.06), point=0.34)
        K.panel(col, name + "_backskirt", t, (sx * 0.34, -0.40, -0.54), 0.66, 0.90, 1.35, m["blouse"], m["gold"], lean=(sx * 0.20, -0.16), point=0.24)
    bx = -0.88                                                           # spellbook on one hip (picture right)
    K.box(col, name + "_book", (bx, 0.44, -0.92), (0.66, 0.24, 0.84), m["leather"], t, rot=(0, 0, 14), bevel=0.05)
    K.box(col, name + "_pages", (bx + 0.02, 0.455, -0.92), (0.69, 0.15, 0.74), m["blouse"], t, rot=(0, 0, 14), bevel=0.01)
    K.box(col, name + "_bookcover", (bx - 0.03, 0.565, -0.92), (0.66, 0.05, 0.84), m["leather"], t, rot=(0, 0, 14), bevel=0.02)
    for a in (0, 90, 45, -45):
        K.box(col, name + "_bookstar", (bx - 0.035, 0.60, -0.92), (0.05, 0.02, 0.36 if a in (0, 90) else 0.22), m["gold"], t, rot=(0, a, 14), bevel=0.0)
    K.box(col, name + "_bookgem", (bx - 0.035, 0.62, -0.92), (0.10, 0.04, 0.10), m["gem"], t, rot=(0, 45, 14), bevel=0.025)
    K.box(col, name + "_bag", (0.82, 0.40, -0.90), (0.46, 0.30, 0.46), m["leather"], t, rot=(0, 0, -16), bevel=0.09)
    for i in range(3):                                                   # rolled scrolls in the bag
        x = 0.70 + i * 0.16
        K.tube(col, name + "_roll", [(x, 0.44 - i * 0.05, -0.74), (x + 0.10, 0.40 - i * 0.05, -0.30 + i * 0.06)], 0.085, m["blouse"], t)
        K.ring(col, name + "_rolltie", (x + 0.05, 0.42 - i * 0.05, -0.52), 0.092, 0.014, m["dark"], t, rot=(0, 14, 0))
    K.tube(col, name + "_vialchain", K.curve((0.36, 0.52, -0.50), (0.44, 0.66, -0.72), (0.48, 0.62, -0.90)), 0.018, m["gold"], t, sides=6)
    K.loft(col, name + "_vial", [(0.48, 0.63, -1.36, 0.06, 0.06), (0.48, 0.63, -1.28, 0.11, 0.11), (0.48, 0.63, -0.98, 0.11, 0.11),
                                 (0.48, 0.63, -0.92, 0.07, 0.07)], m["liquid"], t)
    for z in (-0.92, -1.36):
        K.loft(col, name + "_vialcap", [(0.48, 0.63, z - 0.04, 0.085, 0.085), (0.48, 0.63, z + 0.04, 0.085, 0.085)], m["gold"], t)
    return t


DIMS = dict(thigh=1.32, shin=1.46, torso=1.55, neck=0.18, head_half=0.57, shoulder_x=0.70, shoulder_drop=0.26, hip_x=0.29,
            upper=1.00, fore=1.10)


def _upper(col, name, side, sx, m):
    return K.puffed_upper(col, name, side, m["blouse"], m["blouse_shade"])


def _fore(col, name, side, sx, m):
    arm = K.puffed_fore(col, name, side, m["blouse"], m["blouse_shade"], m["leather"], m["gold"], m["gold"], length=DIMS["fore"])
    K.loft(col, name + "_bracer", [(0, 0, -(DIMS["fore"] - 0.15), 0.105, 0.11), (0, 0, -0.58, 0.155, 0.165)], m["leather"], arm)
    for z, r in ((-0.66, 0.15), (-0.86, 0.12)):
        K.ring(col, name + "_brstrap", (0, 0, z), r, 0.018, m["dark"], arm, rot=(0, 0, 0))
        K.box(col, name + "_brbuckle", (sx * r, 0.04, z), (0.045, 0.07, 0.065), m["gold"], arm, bevel=0.01)
    K.hand(col, name, arm, K.inward(side), m["dark"], z=-(DIMS["fore"] - 0.12), fingers=m["skin"])
    return arm


def _thigh(col, name, side, sx, m):
    return K.loft(col, "%s_%s Thigh" % (name, side), [(0, 0, -1.32, 0.165, 0.17), (0, 0, -0.80, 0.19, 0.20), (0, 0, -0.20, 0.25, 0.26),
                                                       (0, 0, 0.10, 0.21, 0.24)], m["legging"], sides=22)


def _shin(col, name, side, sx, m):
    return K.boot_shin(col, name, side, sx, m["legging"], m["boot"], m["dark"], m["gold"], DIMS["shin"], heel=False, lace=False)


def import_cast(cast_id, name=None, face_path=None):
    rec, name, col = K.begin(cast_id, name, face_path)
    o = rec["outfit"]
    p = lambda key, color, **kw: K.mat("%s_%s" % (name, key), color, **kw)
    m = dict(skin=p("skin", rec["skin"]["color"], rough=0.6, emit=0.12), hair=p("hair", rec["hair"]["color"], rough=0.4, spec=0.55),
             ribbon=p("ribbon", o["ribbon"]), blouse=p("blouse", o["blouse"], rough=0.8), blouse_shade=p("blouse_shade", "#D6C3A2", rough=0.8),
             cape=p("cape", rec["signature"], rough=0.6), wine=p("wine", o["wine"], rough=0.6), teal=p("teal", o["teal"], rough=0.65),
             gold=p("gold", o["trim"], rough=0.3, metal=0.85), leather=p("leather", o["leather"], rough=0.45),
             dark=p("dark", "#33201A", rough=0.5), legging=p("legging", o["legging"], rough=0.85), boot=p("boot", o["boots"], rough=0.35, spec=0.55),
             gem=p("gem", rec["face"]["traits"]["anime"]["iris"], rough=0.05, emit=1.2, spec=0.9),
             liquid=p("liquid", "#8FF0E8", rough=0.05, emit=1.4, spec=0.9))
    both = lambda make: tuple(make(col, name, side, sx, m) for side, sx in SIDES)
    return J.assemble(rec, name, col, DIMS, _torso(col, name, m), _head(col, name, rec, face_path, m),
                      both(_upper), both(_fore), both(_thigh), both(_shin), torso_scale=(0.66, 0.78, 0.78))
