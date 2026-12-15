"""Style 04 Robotic: a friendly service robot (screen face with glowing eyes, white shell plates, ball joints,
segmented fists, a worn scarf). Original procedural geometry on the shared six-part rig (see CHARACTERS.md).
The knees and elbows are joint discs drawn into the shape; they do not bend.
"""
import math

import hero_kit as K
import jointed_rig as J

SIDES = (("Left", -1.0), ("Right", 1.0))


def _disc(col, name, at, radius, width, m, parent):
    """A joint: a fat disc on the x axis with a darker hub."""
    x, y, z = at
    K.loft_x(col, name, [(x - width / 2, y, z, radius), (x + width / 2, y, z, radius)], m["joint"], parent)
    K.loft_x(col, name + "_hub", [(x - width / 2 - 0.03, y, z, radius * 0.52), (x + width / 2 + 0.03, y, z, radius * 0.52)], m["dark"], parent)


def _head(col, name, rec, face_path, m):
    # the screen is the head object (the engine swaps the face picture on it); the shell hangs off it
    head = K.head_mesh(col, name + "_Head", K.face_mat(name + "_face", rec["face"]["screen_color"], face_path, rough=0.15, emit=3.2),
                       radii=(0.47, 0.15, 0.31), at=(0, 0.45, 0.02), chin=0.0, box_power=3.6, uv_w=2.20, uv_h=2.10, uv_z=0.02)
    K.box(col, name + "_shellhead", (0, -0.02, 0.04), (1.26, 1.00, 1.02), m["shell"], head, bevel=0.36, segments=6)
    K.box(col, name + "_bezel", (0, 0.43, 0.02), (1.06, 0.14, 0.76), m["joint"], head, bevel=0.20, segments=5)
    for sx in (-1, 1):                                                   # ear pods with a lit ring
        K.loft_x(col, name + "_ear", [(sx * 0.60, 0, 0.0, 0.30), (sx * 0.78, 0, 0.0, 0.26)], m["shell"], head)
        K.ring(col, name + "_earring", (sx * 0.79, 0, 0.0), 0.17, 0.035, m["light"], head, rot=(0, 90, 0))
        K.loft_x(col, name + "_earcap", [(sx * 0.76, 0, 0.0, 0.11), (sx * 0.83, 0, 0.0, 0.10)], m["dark"], head)
    K.tube(col, name + "_crest", [(0, 0.44, 0.46), (0, 0.20, 0.62), (0, -0.14, 0.64), (0, -0.46, 0.44)], [0.10, 0.13, 0.13, 0.08], m["orange"], head, flat=1.6)
    K.tube(col, name + "_antenna", [(0.52, -0.05, 0.36), (0.66, -0.08, 0.66), (0.70, -0.10, 0.84)], [0.09, 0.06, 0.03], m["shell"], head)
    K.loft(col, name + "_neck", [(0, 0, -0.74, 0.20, 0.20), (0, 0, -0.46, 0.17, 0.17)], m["dark"], head)
    for i in range(3):
        K.ring(col, name + "_neckring", (0, 0, -0.68 + i * 0.09), 0.20, 0.028, m["joint"], head, rot=(0, 0, 0))
    return head


def _torso(col, name, m):
    t = K.loft(col, name + "_Torso", [(0, 0, 0.06, 0.52, 0.34), (0, 0.02, 0.34, 0.72, 0.44), (0, 0.02, 0.72, 0.84, 0.48),
                                      (0, 0, 0.94, 0.66, 0.40)], m["shell"], power=2.8, sides=28)
    add = lambda n, at, size, mat, **kw: K.box(col, name + n, at, size, mat, t, **kw)
    add("_collar", (0, 0.36, 0.78), (0.82, 0.22, 0.26), m["orange"], bevel=0.09)
    add("_lightbar", (0, 0.50, 0.44), (0.46, 0.06, 0.16), m["light"], bevel=0.03)
    add("_lightframe", (0, 0.47, 0.44), (0.56, 0.06, 0.26), m["dark"], bevel=0.04)
    for i in range(5):                                                   # ribbed waist
        K.loft(col, name + "_rib", [(0, 0, -0.56 + i * 0.13, 0.38 - abs(i - 2) * 0.015, 0.29),
                                    (0, 0, -0.47 + i * 0.13, 0.38 - abs(i - 2) * 0.015, 0.29)], m["dark"], t, power=3.0)
    K.loft(col, name + "_spine", [(0, 0, -0.62, 0.22, 0.20), (0, 0, 0.10, 0.22, 0.20)], m["joint"], t)
    K.loft(col, name + "_pelvis", [(0, 0, -1.02, 0.56, 0.32), (0, 0, -0.80, 0.82, 0.42), (0, 0, -0.56, 0.66, 0.38)], m["shell"], t, power=3.2)
    add("_buckle", (0, 0.42, -0.74), (0.26, 0.10, 0.24), m["orange"], bevel=0.04)
    add("_pouch", (0.66, 0.42, -0.90), (0.50, 0.22, 0.50), m["leather"], rot=(0, 0, -10), bevel=0.07)
    add("_pouchflap", (0.66, 0.50, -0.72), (0.54, 0.12, 0.20), m["leather_dark"], rot=(0, 0, -10), bevel=0.04)
    for k, r in ((0.98, 0.14), (0.86, 0.11)):                            # the scarf, wrapped twice
        K.tube(col, name + "_wrap", [(math.sin(a) * (0.60 if k > 0.9 else 0.70), math.cos(a) * 0.42, k + 0.05 * math.sin(a * 2))
                                     for a in (math.tau * i / 18 for i in range(19))], r, m["scarf"], t, sides=10)
    for j, (dy, dz, stripe) in enumerate(((0.0, 0.0, m["stripe"]), (-0.14, -0.34, m["scarf_dark"]))):
        rows = []
        for i in range(9):                                               # tails flying out to the character's right
            u = i / 8.0
            x = 0.30 + u * 2.05
            y = -0.50 - u * 0.75 + dy + 0.14 * math.sin(u * 7 + j)
            z = 0.95 + 0.18 * math.sin(u * 3.0) - u * (0.55 - dz * 0.4)
            half = 0.20 + u * 0.24
            rows.append([(x, y, z + half), (x, y - 0.03, z), (x, y, z - half)])
        K.sheet(col, name + "_tail", rows, m["scarf"] if j == 0 else m["scarf_dark"], t, thickness=0.04)
        K.tube(col, name + "_stripe", [r[1] for r in rows[5:]], 0.035, stripe, t)
    return t


DIMS = dict(thigh=1.35, shin=1.6, torso=1.5, neck=0.22, head_half=0.55, shoulder_x=0.86, shoulder_drop=0.30, hip_x=0.40,
            upper=1.05, fore=1.18)


def _upper(col, name, side, sx, m):
    inner = K.inward(side)
    arm = K.loft(col, "%s_%s Upper" % (name, side), [(0, 0, -0.80, 0.17, 0.18), (0, 0, -0.45, 0.24, 0.26), (0, 0, -0.18, 0.21, 0.23)],
                 m["shell"], power=3.0)
    _disc(col, name + "_shoulder", (0, 0, 0), 0.28, 0.36, m, arm)
    K.box(col, name + "_shoulderplate", (-0.08 * inner, 0, 0.16), (0.44, 0.50, 0.30), m["shell"], arm, bevel=0.13)
    K.box(col, name + "_shoulderstripe", (-0.30 * inner, 0.0, 0.10), (0.08, 0.40, 0.26), m["orange"], arm, bevel=0.03)
    K.loft(col, name + "_piston", [(0, 0, -1.0, 0.09, 0.09), (0, 0, -0.14, 0.09, 0.09)], m["dark"], arm)
    return arm


def _fore(col, name, side, sx, m):
    inner = K.inward(side)
    fore = K.loft(col, "%s_%s Fore" % (name, side), [(0, 0.0, -0.80, 0.19, 0.20), (0, 0.01, -0.55, 0.31, 0.33), (0, 0.0, -0.20, 0.20, 0.22)],
                  m["shell"], power=3.0)
    _disc(col, name + "_elbow", (0, 0, 0), 0.21, 0.42, m, fore)
    K.loft(col, name + "_rod", [(0, 0, -0.30, 0.09, 0.09), (0, 0, -0.05, 0.09, 0.09)], m["dark"], fore)
    K.box(col, name + "_forestripe", (-0.28 * inner, 0.01, -0.52), (0.09, 0.28, 0.34), m["orange"], fore, bevel=0.03)
    K.loft(col, name + "_wrist", [(0, 0, -0.92, 0.12, 0.12), (0, 0, -0.76, 0.12, 0.12)], m["dark"], fore)
    K.box(col, name + "_palm", (0, 0.0, -1.03), (0.36, 0.34, 0.26), m["joint"], fore, bevel=0.07)
    for i in range(4):
        K.box(col, name + "_finger", (-0.132 + i * 0.088, 0.16, -1.12), (0.078, 0.14, 0.20), m["dark"], fore, bevel=0.03)
    K.box(col, name + "_thumb", (0.20 * inner, 0.09, -1.03), (0.11, 0.15, 0.20), m["dark"], fore, bevel=0.04)
    return fore


def _thigh(col, name, side, sx, m):
    leg = K.loft(col, "%s_%s Thigh" % (name, side), [(0, 0.0, -1.10, 0.19, 0.21), (0, 0.02, -0.62, 0.31, 0.34), (0, 0, -0.20, 0.23, 0.26)],
                 m["shell"], power=3.0)
    _disc(col, name + "_hip", (0, 0, 0), 0.24, 0.42, m, leg)
    K.loft(col, name + "_piston", [(0, -0.03, -1.36, 0.10, 0.10), (0, -0.03, -0.10, 0.10, 0.10)], m["dark"], leg)
    K.box(col, name + "_thighstripe", (sx * 0.27, 0.02, -0.60), (0.08, 0.30, 0.38), m["orange"], leg, bevel=0.03)
    return leg


def _shin(col, name, side, sx, m):
    leg = K.loft(col, "%s_%s Shin" % (name, side), [(0, 0, -1.34, 0.19, 0.21), (0, 0.04, -0.92, 0.36, 0.40), (0, 0.02, -0.55, 0.30, 0.33),
                                                    (0, 0.01, -0.22, 0.18, 0.20)], m["shell"], power=3.2)
    add = lambda n, at, size, mat, **kw: K.box(col, name + n, at, size, mat, leg, **kw)
    _disc(col, name + "_knee", (0, 0, 0), 0.25, 0.48, m, leg)
    add("_kneecap", (0, 0.25, -0.04), (0.34, 0.14, 0.34), m["shell"], rot=(-6, 0, 0), bevel=0.06)
    K.loft(col, name + "_rod", [(0, 0, -0.32, 0.10, 0.10), (0, 0, -0.05, 0.10, 0.10)], m["dark"], leg)
    add("_shinstripe", (sx * 0.31, 0.05, -0.84), (0.10, 0.40, 0.44), m["orange"], bevel=0.04)
    K.loft(col, name + "_ankle", [(0, 0, -1.46, 0.16, 0.16), (0, 0, -1.30, 0.14, 0.14)], m["dark"], leg)
    add("_sole", (0, 0.14, -1.54), (0.70, 1.00, 0.12), m["joint"], bevel=0.04)
    add("_foot", (0, 0.13, -1.43), (0.66, 0.92, 0.20), m["shell"], bevel=0.09)
    add("_instep", (0, 0.06, -1.33), (0.42, 0.48, 0.16), m["shell"], bevel=0.07)
    add("_footlight", (0, 0.59, -1.43), (0.32, 0.04, 0.08), m["light"], bevel=0.02)
    return leg


def import_cast(cast_id, name=None, face_path=None):
    rec, name, col = K.begin(cast_id, name, face_path)
    o = rec["outfit"]
    p = lambda key, color, **kw: K.mat("%s_%s" % (name, key), color, **kw)
    m = dict(shell=p("shell", o["shell"], rough=0.35, spec=0.6), orange=p("orange", rec["signature"], rough=0.35, spec=0.6),
             joint=p("joint", o["joint"], rough=0.3, metal=0.6), dark=p("dark", o["dark"], rough=0.4, metal=0.5),
             light=p("light", rec["face"]["traits"]["screen"], emit=2.6), leather=p("leather", "#7A563C"),
             leather_dark=p("leather_dark", "#5C3F2C"), scarf=p("scarf", o["scarf"], rough=0.95),
             scarf_dark=p("scarf_dark", o["scarf_dark"], rough=0.95), stripe=p("stripe", "#D8C3A8", rough=0.95))
    both = lambda make: tuple(make(col, name, side, sx, m) for side, sx in SIDES)
    return J.assemble(rec, name, col, DIMS, _torso(col, name, m), _head(col, name, rec, face_path, m),
                      both(_upper), both(_fore), both(_thigh), both(_shin), torso_scale=(0.82, 0.86, 0.75))
