"""Style 06 Faceless, detailed design "detective": a blank porcelain face, long wavy hair with a tied braid, a
gold-edged cloak, puffed blouse, gloves, balloon trousers and tall laced boots. Original procedural geometry on the
shared six-part rig; the face stays empty (no eyes, no mouth) and acting is all body.
"""
import math

import hero_kit as K
import jointed_rig as J

SIDES = (("Left", -1.0), ("Right", 1.0))


def _head(col, name, rec, face_path, m):
    head = K.head_mesh(col, name + "_Head", K.face_mat(name + "_face", rec["skin"]["color"], face_path, rough=0.4, base_emit=0.05),
                       radii=(0.45, 0.44, 0.55), chin=0.38, box_power=2.0)
    K.loft(col, name + "_neck", [(0, -0.02, -0.72, 0.15, 0.15), (0, 0, -0.40, 0.17, 0.17)], m["skin"], head)
    for sx in (-1, 1):
        K.ball(col, name + "_ear", (sx * 0.45, -0.02, -0.04), (0.07, 0.10, 0.15), m["skin"], head)
    h = m["hair"]
    K.ball(col, name + "_cap", (0, -0.16, 0.14), (0.58, 0.50, 0.53), h, head, rot=(12, 0, 0))
    K.ball(col, name + "_backfall", (0, -0.40, -0.16), (0.50, 0.26, 0.56), h, head)
    waves = (                                                            # sweeping locks: root, two bends, tip, width
        ((0.06, 0.20, 0.64), (-0.30, 0.56, 0.58), (-0.62, 0.34, 0.20), (-0.54, 0.12, -0.16), 0.17),
        ((0.02, 0.18, 0.66), (0.36, 0.56, 0.60), (0.66, 0.36, 0.30), (0.62, 0.16, -0.02), 0.19),
        ((0.10, 0.02, 0.72), (0.56, 0.24, 0.74), (0.76, 0.02, 0.18), (0.56, -0.06, -0.52), 0.20),
        ((-0.08, 0.00, 0.72), (-0.56, 0.20, 0.70), (-0.74, -0.06, 0.10), (-0.60, -0.02, -0.60), 0.20),
        ((-0.20, -0.22, 0.62), (-0.66, -0.30, 0.30), (-0.44, -0.44, -0.30), (-0.66, -0.26, -0.86), 0.18),
        ((0.22, -0.22, 0.62), (0.68, -0.34, 0.28), (0.40, -0.50, -0.26), (0.64, -0.36, -0.74), 0.18),
        ((0.00, -0.30, 0.62), (0.10, -0.72, 0.34), (-0.16, -0.66, -0.24), (0.04, -0.56, -0.82), 0.24),
    )
    for i, (a, b, c, d, w) in enumerate(waves):
        pts = K.cubic(a, b, c, d, 12)
        K.tube(col, name + "_lock%d" % i, pts, [w * math.sin(math.pi * (0.12 + 0.86 * t / 12)) + 0.012 for t in range(13)], h, head, sides=9, flat=0.55)
    for sx in (-1, 1):                                                   # long loose waves past the shoulders
        pts = K.cubic((sx * 0.44, 0.10, 0.36), (sx * 1.00, 0.24, -0.04), (sx * 0.42, 0.30, -0.44), (sx * 0.84, 0.34, -0.98), 14)
        K.tube(col, name + "_wave", pts, [0.14 * math.sin(math.pi * (0.16 + 0.82 * i / 14)) + 0.01 for i in range(15)], h, head, sides=8, flat=0.5)
    for a, b, c in (((0.05, 0.05, 0.68), (0.20, 0.10, 0.96), (0.38, 0.04, 0.86)), ((-0.04, 0.0, 0.69), (-0.02, -0.06, 0.94), (-0.20, -0.02, 0.92))):
        K.tube(col, name + "_wisp", K.curve(a, b, c, 8), [0.028 - i * 0.003 for i in range(9)], h, head, sides=6)
    K.braid(col, name + "_braid", head, [(0.40, -0.36, -0.10), (1.04, -0.30, -0.50), (1.40, -0.06, -1.14), (1.28, 0.10, -1.95)],
            0.29, 0.15, h, m["ribbon"])
    return head


def _torso(col, name, m):
    t = K.loft(col, name + "_Torso", [(0, 0, -0.52, 0.60, 0.38), (0, 0.02, -0.10, 0.68, 0.43), (0, 0.04, 0.40, 0.84, 0.47),
                                      (0, 0, 0.82, 0.92, 0.42), (0, 0, 1.00, 0.50, 0.32)], m["blouse"], sides=30, power=2.3)
    K.loft(col, name + "_standcollar", [(0, 0.02, 0.92, 0.28, 0.27), (0, 0.02, 1.16, 0.23, 0.22)], m["blouse"], t)
    for z in (0.20, 0.46, 0.72):
        K.ball(col, name + "_button", (0, 0.50, z), (0.035, 0.03, 0.035), m["gold"], t, sides=10)
    K.loft(col, name + "_hips", [(0, 0, -1.02, 0.66, 0.40), (0, 0, -0.74, 0.72, 0.43), (0, 0, -0.48, 0.62, 0.39)], m["trousers"], t, power=2.6)
    K.loft(col, name + "_waistband", [(0, 0.01, -0.54, 0.65, 0.42), (0, 0.02, -0.12, 0.71, 0.46)], m["leather"], t, sides=30, power=2.4)
    for z in (-0.44, -0.23):
        pts = [(math.sin(a) * 0.70, 0.02 + math.cos(a) * 0.455, z) for a in (math.tau * i / 24 for i in range(25))]
        K.tube(col, name + "_belt", pts, 0.038, m["dark"], t, sides=7)
        K.box(col, name + "_buckle", (0.06, 0.49, z), (0.20, 0.05, 0.13), m["gold"], t, bevel=0.02)
        K.box(col, name + "_bucklein", (0.06, 0.52, z), (0.10, 0.02, 0.06), m["leather"], t, bevel=0.005)
    for sx in (-1, 1):                                                   # shoulder capelet, open at the front
        grid = []
        for z, rx, ry in ((1.06, 0.34, 0.34), (0.90, 0.86, 0.52), (0.62, 1.06, 0.62), (0.34, 1.08, 0.64)):
            grid.append([(sx * math.sin(a) * rx, math.cos(a) * ry, z) for a in (math.radians(34 + i * 14.6) for i in range(11))])
        K.sheet(col, name + "_capelet", grid, m["cape"], t, thickness=0.05, trim=m["gold"], trim_radius=0.026)
    K.ring(col, name + "_clasp", (0.28, 0.60, 0.66), 0.13, 0.038, m["gold"], t)
    K.tube(col, name + "_claspchain", K.curve((0.28, 0.62, 0.66), (0.0, 0.66, 0.50), (-0.30, 0.60, 0.68)), 0.016, m["gold"], t, sides=6)
    K.cape(col, name + "_cape", t, m["cape"], m["gold"], top_z=0.86, bottom_z=-3.30, top_w=1.02, bottom_w=2.55, back=-0.60)
    for s in (-1, 1):                                                    # leaf vine near the cloak's edges
        vine = K.cubic((s * 1.62, -0.46, -2.20), (s * 1.10, -0.82, -1.80), (s * 1.70, -0.70, -1.20), (s * 1.12, -0.62, -0.60), 14)
        K.tube(col, name + "_vine", vine, 0.022, m["gold"], t, sides=6)
        for i in (3, 7, 10, 13):
            K.ball(col, name + "_leaf", vine[i] + K.Vector((s * 0.09, 0.02, 0.06)), (0.12, 0.022, 0.055), m["gold"], t, rot=(0, -s * 36, 0), sides=10)
    K.tube(col, name + "_strap", [(-0.62, 0.40, 0.55), (-0.10, 0.50, 0.05), (0.42, 0.48, -0.36), (0.72, 0.34, -0.66)], 0.055, m["dark"], t, flat=0.4)
    K.box(col, name + "_satchel", (0.76, 0.42, -0.90), (0.52, 0.24, 0.56), m["leather"], t, rot=(0, 0, -12), bevel=0.08)
    K.box(col, name + "_flap", (0.76, 0.54, -0.72), (0.56, 0.10, 0.26), m["dark"], t, rot=(0, 0, -12), bevel=0.04)
    K.box(col, name + "_flapbuckle", (0.77, 0.60, -0.80), (0.10, 0.04, 0.14), m["gold"], t, bevel=0.01)
    K.tube(col, name + "_chain", K.curve((0.10, 0.52, -0.44), (0.20, 0.62, -0.78), (0.28, 0.56, -0.98)), 0.020, m["gold"], t, sides=6)
    K.ring(col, name + "_compass", (0.28, 0.54, -1.18), 0.20, 0.045, m["gold"], t)
    K.ball(col, name + "_dial", (0.28, 0.535, -1.18), (0.19, 0.04, 0.19), m["blouse"], t)
    for rot in (0, 90, 45, -45):
        K.box(col, name + "_needle", (0.28, 0.578, -1.18), (0.035, 0.012, 0.30 if rot in (0, 90) else 0.18), m["dark"], t, rot=(0, rot, 0), bevel=0.0)
    return t


DIMS = dict(thigh=1.4, shin=1.48, torso=1.55, neck=0.20, head_half=0.54, shoulder_x=0.66, shoulder_drop=0.26, hip_x=0.27,
            upper=1.02, fore=1.14)


def _upper(col, name, side, sx, m):
    return K.puffed_upper(col, name, side, m["blouse"], m["blouse_shade"])


def _fore(col, name, side, sx, m):
    arm = K.puffed_fore(col, name, side, m["blouse"], m["blouse_shade"], m["glove"], m["gold"], m["gold"], length=DIMS["fore"])
    K.hand(col, name, arm, K.inward(side), m["glove"], z=-(DIMS["fore"] - 0.12))
    return arm


def _thigh(col, name, side, sx, m):
    leg = K.loft(col, "%s_%s Thigh" % (name, side), [(0, 0, -1.40, 0.19, 0.20), (0, 0, -1.15, 0.27, 0.28), (0, 0, -0.75, 0.25, 0.26),
                                                      (0, 0, -0.20, 0.27, 0.28), (0, 0, 0.10, 0.22, 0.26)], m["trousers"], sides=24)
    for x in (-0.12, 0.02, 0.15):                                        # pinstripes
        K.tube(col, name + "_stripe", [(x * 0.95, 0.268, -0.10), (x, 0.262, -0.65), (x * 1.15, 0.285, -1.12), (x * 0.8, 0.22, -1.36)], 0.007, m["stripe"], leg, sides=5)
    return leg


def _shin(col, name, side, sx, m):
    return K.boot_shin(col, name, side, sx, m["trousers"], m["boot"], m["dark"], m["gold"], DIMS["shin"])


def build(cast_id, name=None, face_path=None):
    rec, name, col = K.begin(cast_id, name, face_path)
    o = rec["outfit"]
    p = lambda key, color, **kw: K.mat("%s_%s" % (name, key), color, **kw)
    m = dict(skin=p("skin", rec["skin"]["color"], rough=0.4, emit=0.05), hair=p("hair", rec["hair"]["color"], rough=0.45, spec=0.5),
             ribbon=p("ribbon", o["ribbon"], rough=0.5), blouse=p("blouse", o["blouse"], rough=0.8),
             blouse_shade=p("blouse_shade", "#D9CBB4", rough=0.8), cape=p("cape", rec["signature"], rough=0.65),
             gold=p("gold", o["trim"], rough=0.3, metal=0.85), trousers=p("trousers", o["trousers"], rough=0.85),
             stripe=p("stripe", "#7C6470"), leather=p("leather", o["leather"], rough=0.45), dark=p("dark", "#2E1E1C", rough=0.5),
             glove=p("glove", "#33221F", rough=0.4), boot=p("boot", o["boots"], rough=0.35, spec=0.55))
    both = lambda make: tuple(make(col, name, side, sx, m) for side, sx in SIDES)
    return J.assemble(rec, name, col, DIMS, _torso(col, name, m), _head(col, name, rec, face_path, m),
                      both(_upper), both(_fore), both(_thigh), both(_shin), torso_scale=(0.64, 0.78, 0.78))
