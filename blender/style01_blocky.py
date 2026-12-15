"""Style 01 Blocky: chunky faceted adventurers with big shapes (tilted-cube hair, layered jacket, cargo pockets,
chunky sneakers). Original procedural geometry on the shared six-part rig (see CHARACTERS.md).
"""
import hero_kit as K
import jointed_rig as J

SIDES = (("Left", -1.0), ("Right", 1.0))


def _head(col, name, rec, face_path, m):
    head = K.head_mesh(col, name + "_Head", K.face_mat(name + "_face", rec["skin"]["color"], face_path),
                       radii=(0.55, 0.50, 0.58), box_power=4.6, chin=0.16, uv_w=2.05, uv_h=2.15, uv_z=-0.03)
    for sx in (-1, 1):                                                   # big square ears
        K.box(col, name + "_ear", (sx * 0.60, -0.02, -0.04), (0.13, 0.24, 0.34), m["skin"], head, rot=(0, sx * 8, 0), bevel=0.05)
        K.box(col, name + "_ear_in", (sx * 0.665, 0.0, -0.04), (0.02, 0.12, 0.18), m["skin_dark"], head, bevel=0.005)
    K.box(col, name + "_nose", (0.0, 0.505, -0.12), (0.13, 0.11, 0.15), m["skin"], head, rot=(14, 0, 0), bevel=0.04)
    K.box(col, name + "_neck", (0.0, -0.02, -0.64), (0.40, 0.38, 0.22), m["skin"], head, bevel=0.06)
    K.box(col, name + "_cap", (0.0, -0.08, 0.50), (1.22, 1.00, 0.30), m["hair"], head, bevel=0.07)
    K.box(col, name + "_back", (0.0, -0.46, 0.16), (1.18, 0.24, 0.72), m["hair"], head, bevel=0.07)
    for sx in (-1, 1):
        K.box(col, name + "_side", (sx * 0.57, -0.20, 0.26), (0.16, 0.66, 0.46), m["hair"], head, bevel=0.05)
    spikes = ((-0.46, 0.26, 0.64, 0.38, (8, -28, 14)), (-0.10, 0.34, 0.76, 0.42, (-10, 16, 28)), (0.30, 0.30, 0.72, 0.38, (6, 30, -12)),
              (0.55, 0.06, 0.58, 0.32, (-4, 40, 10)), (-0.56, -0.12, 0.60, 0.34, (10, -38, -8)), (-0.22, -0.04, 0.86, 0.44, (4, -14, 42)),
              (0.22, -0.08, 0.88, 0.40, (-8, 24, 18)), (-0.36, -0.40, 0.66, 0.40, (-20, -22, 30)), (0.10, -0.44, 0.74, 0.42, (-28, 12, -24)),
              (0.44, -0.34, 0.60, 0.34, (-16, 34, 36)), (-0.34, 0.50, 0.50, 0.22, (18, -30, 20)), (0.02, 0.52, 0.54, 0.24, (24, 14, -34)),
              (0.36, 0.48, 0.50, 0.22, (16, 36, 10)))
    for i, (x, y, z, s, rot) in enumerate(spikes):
        K.box(col, "%s_spike%d" % (name, i), (x * 1.08, y, z + 0.03), (s * 1.18, s * 1.18, s), m["hair" if i % 3 else "hair_light"], head, rot=rot, bevel=0.035, segments=1)
    return head


def _torso(col, name, m):
    t = K.box(col, name + "_Torso", (0, 0, 0.02), (1.76, 0.86, 1.92), m["shirt"], bevel=0.14)
    add = lambda n, at, size, mat, **kw: K.box(col, name + n, at, size, mat, t, **kw)
    add("_back", (0, -0.43, 0.12), (1.96, 0.18, 1.68), m["jacket"], bevel=0.06)
    for sx in (-1, 1):
        add("_panel", (sx * 0.62, 0.45, 0.12), (0.70, 0.12, 1.66), m["jacket"], bevel=0.04)
        add("_flank", (sx * 0.90, 0.0, 0.12), (0.20, 0.90, 1.68), m["jacket"], bevel=0.05)
        add("_lapel", (sx * 0.36, 0.52, 0.55), (0.22, 0.07, 0.66), m["jacket_dark"], rot=(0, sx * 24, 0), bevel=0.02)
        add("_pocket", (sx * 0.64, 0.535, -0.34), (0.46, 0.07, 0.34), m["jacket"], bevel=0.03)
        add("_flap", (sx * 0.64, 0.575, -0.14), (0.50, 0.06, 0.12), m["jacket_dark"], bevel=0.02)
        K.tube(col, name + "_cord", [(sx * 0.17, 0.52, 0.90), (sx * 0.22, 0.56, 0.55), (sx * 0.20, 0.55, 0.16)], 0.030, m["shirt_light"], t)
        add("_tip", (sx * 0.20, 0.55, 0.08), (0.08, 0.08, 0.18), m["shirt_light"], bevel=0.02)
        K.tube(col, name + "_strap", [(sx * 0.50, -0.55, 0.70), (sx * 0.56, -0.20, 1.04), (sx * 0.62, 0.30, 0.98), (sx * 0.66, 0.58, 0.55),
                                      (sx * 0.70, 0.60, -0.05), (sx * 0.86, 0.45, -0.55)], 0.085, m["strap"], t, flat=0.45)
    add("_zip", (0, 0.445, -0.12), (0.05, 0.03, 1.3), m["shirt_light"], bevel=0.005)
    add("_hem", (0, 0.0, -0.84), (1.72, 0.92, 0.26), m["shirt_light"], bevel=0.05)
    add("_hips", (0, 0.0, -0.98), (1.82, 0.90, 0.22), m["pants"], bevel=0.04)
    K.tube(col, name + "_hood", [(-0.56, 0.30, 0.86), (-0.74, -0.18, 1.00), (-0.42, -0.62, 1.04), (0.42, -0.62, 1.04),
                                 (0.74, -0.18, 1.00), (0.56, 0.30, 0.86)], [0.13, 0.22, 0.27, 0.27, 0.22, 0.13], m["shirt"], t, sides=14)
    add("_pack", (0, -0.80, 0.02), (1.36, 0.54, 1.38), m["pack"], bevel=0.14)
    add("_packlid", (0, -0.84, 0.62), (1.42, 0.62, 0.36), m["pack"], bevel=0.10)
    add("_packpocket", (0, -1.12, -0.24), (0.96, 0.20, 0.54), m["pack_dark"], bevel=0.07)
    for sx in (-1, 1):
        add("_buckle", (sx * 0.30, -1.20, 0.12), (0.14, 0.06, 0.42), m["strap"], bevel=0.02)
        add("_sidebag", (sx * 0.74, -0.82, -0.22), (0.20, 0.36, 0.56), m["pack_dark"], bevel=0.06)
    return t


DIMS = dict(thigh=1.2, shin=1.35, torso=1.6, neck=0.12, head_half=0.58, shoulder_x=0.90, shoulder_drop=0.30, hip_x=0.40,
            upper=0.98, fore=1.08)


def _upper(col, name, side, sx, m):
    arm = K.loft(col, "%s_%s Upper" % (name, side), [(0, 0, -1.0, 0.25, 0.26), (0, 0, -0.55, 0.29, 0.30), (0, 0, 0.02, 0.31, 0.33),
                                                      (0, 0, 0.18, 0.22, 0.26)], m["jacket"], power=3.6)
    K.ball(col, name + "_shoulder", (0, 0, 0), (0.33, 0.35, 0.32), m["jacket"], arm)
    K.box(col, name + "_cuff", (0, 0, -0.90), (0.64, 0.66, 0.24), m["cuff"], arm, bevel=0.07)
    return arm


def _fore(col, name, side, sx, m):
    inner = K.inward(side)
    fore = K.loft(col, "%s_%s Fore" % (name, side), [(0, 0.01, -0.82, 0.15, 0.15), (0, 0.01, -0.45, 0.22, 0.22), (0, 0, 0.02, 0.23, 0.24)],
                  m["skin"], power=3.2)
    K.ball(col, name + "_elbow", (0, 0, 0), (0.25, 0.26, 0.24), m["jacket"], fore)
    K.box(col, name + "_hand", (0, 0.0, -0.93), (0.34, 0.40, 0.32), m["skin"], fore, bevel=0.10)
    K.box(col, name + "_thumb", (0.19 * inner, 0.11, -0.87), (0.12, 0.14, 0.24), m["skin"], fore, bevel=0.05)
    for i in range(3):
        K.box(col, name + "_knuckle", (-0.09 + i * 0.09, 0.205, -0.98), (0.016, 0.02, 0.20), m["skin_dark"], fore, bevel=0.004)
    if side == "Left":                                                   # wrist watch
        K.box(col, name + "_band", (0, 0.01, -0.68), (0.42, 0.42, 0.13), m["strap"], fore, bevel=0.04)
        K.box(col, name + "_watch", (0.0, 0.23, -0.68), (0.24, 0.07, 0.20), m["watch"], fore, bevel=0.03)
    return fore


def _thigh(col, name, side, sx, m):
    leg = K.loft(col, "%s_%s Thigh" % (name, side), [(0, 0, -1.22, 0.27, 0.28), (0, 0, -0.62, 0.33, 0.34), (0, 0, 0.0, 0.37, 0.38),
                                                      (0, 0, 0.14, 0.30, 0.34)], m["pants"], power=3.8)
    add = lambda n, at, size, mat, **kw: K.box(col, name + n, at, size, mat, leg, **kw)
    add("_cargo", (sx * 0.33, 0.04, -0.74), (0.16, 0.48, 0.50), m["pocket"], bevel=0.04)
    add("_cargoflap", (sx * 0.37, 0.04, -0.50), (0.14, 0.52, 0.14), m["pocket"], rot=(0, sx * 8, 0), bevel=0.03)
    add("_button", (sx * 0.45, 0.04, -0.50), (0.03, 0.08, 0.06), m["cuff"], bevel=0.01)
    return leg


def _shin(col, name, side, sx, m):
    leg = K.loft(col, "%s_%s Shin" % (name, side), [(0, 0, -1.05, 0.25, 0.26), (0, 0, -0.45, 0.28, 0.29), (0, 0.01, 0.02, 0.28, 0.29)],
                 m["pants_dark"], power=3.8)
    add = lambda n, at, size, mat, **kw: K.box(col, name + n, at, size, mat, leg, **kw)
    K.ball(col, name + "_knee", (0, 0, 0), (0.29, 0.30, 0.26), m["pants"], leg)
    add("_roll", (0, 0.01, -0.90), (0.66, 0.68, 0.22), m["cuff"], bevel=0.06)
    add("_sole", (0, 0.16, -1.28), (0.62, 0.98, 0.14), m["sole"], bevel=0.05)
    add("_shoe", (0, 0.14, -1.14), (0.58, 0.88, 0.18), m["shoe"], bevel=0.07)
    add("_toe", (0, 0.45, -1.15), (0.55, 0.32, 0.20), m["shoe"], bevel=0.09)
    add("_ankle", (0, 0.0, -1.02), (0.52, 0.56, 0.18), m["shoe"], bevel=0.06)
    add("_heel", (0, -0.24, -1.12), (0.62, 0.22, 0.26), m["jacket"], bevel=0.04)
    add("_tongue", (0, 0.30, -0.99), (0.28, 0.16, 0.18), m["shoe"], rot=(24, 0, 0), bevel=0.04)
    for y in (0.26, 0.04):
        add("_lace", (0, y, -1.02), (0.63, 0.10, 0.16), m["shoe_dark"], bevel=0.02)
    return leg


def import_cast(cast_id, name=None, face_path=None):
    rec, name, col = K.begin(cast_id, name, face_path)
    o, hair, skin = rec["outfit"], rec["hair"], rec["skin"]["color"]
    p = lambda key, color, **kw: K.mat("%s_%s" % (name, key), color, **kw)
    m = dict(skin=p("skin", skin, rough=0.6, emit=0.06), skin_dark=p("skin_dark", "#C98663"), hair=p("hair", hair["color"]),
             hair_light=p("hair_light", hair["light"]), shirt=p("shirt", o["shirt"], rough=0.75),
             shirt_light=p("shirt_light", o["shirt_light"]), jacket=p("jacket", o["jacket"], rough=0.7),
             jacket_dark=p("jacket_dark", o["jacket_dark"]), pants=p("pants", o["pants"], rough=0.8),
             pants_dark=p("pants_dark", o["pants_dark"], rough=0.8), pocket=p("pocket", o["pocket"]), cuff=p("cuff", o["cuff"]),
             shoe=p("shoe", o["shoes"], rough=0.45), shoe_dark=p("shoe_dark", "#55504C"), sole=p("sole", "#CFC3AE"),
             pack=p("pack", o["pack"], rough=0.8), pack_dark=p("pack_dark", "#3A2D25"), strap=p("strap", "#2B231F"),
             watch=p("watch", "#1C1F27", rough=0.25, spec=0.6))
    both = lambda make: tuple(make(col, name, side, sx, m) for side, sx in SIDES)
    return J.assemble(rec, name, col, DIMS, _torso(col, name, m), _head(col, name, rec, face_path, m),
                      both(_upper), both(_fore), both(_thigh), both(_shin), torso_scale=(0.76, 0.90, 0.80), head_scale=1.14)
