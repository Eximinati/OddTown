"""Style 05 Voxel, detailed design "adventurer": goggles, curly cube hair, a flying scarf, vest, belt pouch and a hanging
lantern. Built from 1/8-stud cubes on the shared six-part rig. Original procedural geometry.
"""
import random

import hero_kit as K
import jointed_rig as J
import voxel_mesh as V
from style02_materials import shade, token_mat

U = 0.125
SIDES = (("Left", -1.0), ("Right", 1.0))


def _mesh(col, name, cells, origin, families=None, vary=(0.93, 1.0, 1.06)):
    return V.mesh_object(name, cells, U, origin, link=col, families=families, vary=vary)


def _glow(col, name, cells, origin, color, parent, strength=3.0):
    ob = V.mesh_object(name, cells, U, origin, link=col, vary=None)
    m = token_mat(name + "_glow", "painted_wood", color, emission_strength=strength)
    for i in range(len(ob.data.materials)):
        ob.data.materials[i] = m
    ob.parent = parent
    return ob


DIMS = dict(thigh=1.25, shin=1.25, torso=1.5, neck=0.0, head_half=0.65, shoulder_x=0.76, shoulder_drop=0.32, hip_x=0.38,
            upper=0.875, fore=1.0)


def _segment(col, label, cells, width, length, families=None):
    """Cells hanging below the joint: x, y centred on it, z from -length (studs) to just above 0."""
    return _mesh(col, label, cells, (-width / 2 * U, -width / 2 * U, -length * U), families=families)


def _upper(col, name, side, sx, rec):
    o = rec["outfit"]
    c = {}
    V.fill(c, 1, 5, 1, 5, 0, 8, o["shirt"])                               # sleeve, one layer above the joint
    for i in (1, 4):
        for j in (1, 4):
            c.pop((i, j, 7), None)                                        # rounded shoulder
    V.fill(c, 0, 6, 0, 6, 0, 2, o["shirt_light"])                       # rolled cuff
    return _segment(col, "%s_%s Upper" % (name, side), c, 6, 7)


def _fore(col, name, side, sx, rec):
    o, skin, gold = rec["outfit"], rec["skin"]["color"], rec["outfit"]["buckle"]
    c = {}
    V.fill(c, 1, 5, 1, 5, 5, 9, skin)                                     # forearm
    V.fill(c, 0, 6, 0, 6, 2, 5, o["glove"])                               # bracer
    V.fill(c, 1, 5, 1, 5, 0, 2, o["glove"])                               # fist
    thumb = 0 if side == "Right" else 5
    V.fill(c, thumb, thumb + 1, 3, 6, 0, 2, o["glove"])
    for j in (2, 3):
        c[((-1 if sx < 0 else 6), j, 3)] = gold                           # buckle on the outer side
    V.fill(c, 2, 4, 6, 7, 3, 4, gold)
    return _segment(col, "%s_%s Fore" % (name, side), c, 6, 8, families={skin: "skin"})


def _thigh(col, name, side, sx, rec):
    o = rec["outfit"]
    c = {}
    V.fill(c, 0, 7, 0, 7, 0, 11, o["pants"])
    V.fill(c, 0, 7, -1, 8, 0, 5, o["pants"])                             # baggy at the knee
    return _segment(col, "%s_%s Thigh" % (name, side), c, 7, 10)


def _shin(col, name, side, sx, rec):
    o = rec["outfit"]
    c = {}
    V.fill(c, 0, 7, 0, 7, 6, 11, o["pants_dark"])
    V.fill(c, 0, 7, 0, 7, 1, 6, o["shoes"])                               # boot
    V.fill(c, 0, 7, 7, 8, 1, 3, o["shoes"])                              # toe
    V.fill(c, 0, 7, -1, 8, 5, 7, o["shoes"])                              # boot cuff
    V.fill(c, 0, 7, -1, 9, 0, 1, o["sole"])
    V.fill(c, 2, 5, 8, 9, 4, 6, o["buckle"])
    V.fill(c, 3, 4, 9, 10, 4, 6, shade(o["shoes"], 0.6))
    if side == "Right":                                                   # a patch on one knee (picture left)
        V.fill(c, 0, 7, 7, 8, 8, 10, o["vest"])
        V.fill(c, 1, 5, 7, 8, 7, 8, o["buckle"])
    return _segment(col, "%s_%s Shin" % (name, side), c, 7, 10)


def _torso(col, name, rec):
    o = rec["outfit"]
    scarf, tip = rec["signature"], rec["signature_tip"]
    c = {}
    V.fill(c, 0, 16, 0, 8, 0, 16, o["shirt"])
    for i in (0, 15):
        V.fill(c, i, i + 1, 0, 8, 15, 16, o["shirt_light"])
    for i0, i1, edge in ((0, 5, 5), (11, 16, 10)):                        # vest fronts and gold edges
        V.fill(c, i0, i1, 8, 9, 3, 14, o["vest"])
        V.fill(c, edge, edge + 1, 8, 9, 3, 14, o["buckle"])
    V.fill(c, 0, 16, -1, 0, 3, 15, o["vest"])
    V.fill(c, -1, 0, 0, 8, 3, 9, o["vest"])
    V.fill(c, 16, 17, 0, 8, 3, 9, o["vest"])
    for i0, i1 in ((-1, 3), (13, 17)):                                    # coat tails over the hips
        V.fill(c, i0, i1, -1, 9, -5, 1, o["vest"])
        V.fill(c, i0, i1, -1, 9, -6, -5, o["buckle"])
    V.fill(c, 0, 16, -1, 9, 0, 3, o["belt"])                              # belt
    V.fill(c, 6, 11, 9, 10, -1, 4, o["buckle"])
    V.fill(c, 7, 10, 9, 10, 0, 3, "#3A2418")
    V.fill(c, 8, 9, 10, 11, 1, 2, o["buckle"])
    V.fill(c, 11, 16, 9, 12, -5, 1, o["pouch"])                           # belt pouch (picture left = +x)
    V.fill(c, 11, 16, 12, 13, -2, 1, shade(o["pouch"], 1.15))
    V.fill(c, 13, 14, 13, 14, -2, 0, o["shirt_light"])
    for k in range(3, 14):                                                # strap from one shoulder to the other hip
        i = 1 + (k - 3) * 13 // 11
        for di in (0, 1):
            c[(i + di, 9, k)] = o["strap"]
    V.fill(c, 1, 15, -1, 10, 14, 17, scarf)                               # scarf wrap, two rolls
    V.fill(c, 2, 14, 0, 9, 17, 18, shade(scarf, 1.12))
    V.fill(c, -1, 17, 0, 8, 14, 16, scarf)
    V.fill(c, 3, 8, 10, 11, 13, 16, shade(scarf, 0.82))
    for tail, (drop, back, length) in enumerate(((0.18, 0.30, 22), (0.62, 0.16, 18))):
        for s in range(length):                                           # tails fly out to the character's right
            i = 15 + s
            k = int(13 - s * drop + (1 if (s // 3) % 2 else 0) - tail * 2)
            j = int(-1 - s * back)
            colour = scarf if s < length - 7 else (tip if s > length - 4 else shade(scarf, 1.18))
            V.fill(c, i, i + 1, j - 1, j + 1, k - 2 - s // 6, k + 1, shade(colour, 0.88) if tail else colour)
    torso = _mesh(col, name + "_Torso", c, (-1.0, -0.5, -1.0))
    frame = {}
    V.fill(frame, 0, 5, 0, 3, 0, 1, o["strap"])
    V.fill(frame, 0, 5, 0, 3, 5, 6, o["strap"])
    for i in (0, 4):
        for j in (0, 2):
            V.fill(frame, i, i + 1, j, j + 1, 1, 5, o["buckle"])
    V.fill(frame, 1, 4, 0, 3, 6, 7, o["buckle"])
    V.fill(frame, 2, 3, 1, 2, 7, 9, o["strap"])
    lantern = V.mesh_object(name + "_lantern", frame, U * 0.8, (-0.72, 0.60, -0.02), link=col, vary=None)
    lantern.parent = torso
    core = {}
    V.fill(core, 0, 3, 0, 1, 0, 4, "#7CEBFF")
    _glow(col, name + "_lanternlight", core, (-0.62, 0.66, 0.09), "#7CEBFF", torso, 4.0)
    return torso


def _head(col, name, rec, face_path):
    skin, hair = rec["skin"]["color"], rec["hair"]["color"]
    rng = random.Random(rec["id"])
    c = {}
    V.fill(c, 0, 10, 0, 10, 0, 10, skin)
    V.fill(c, -1, 11, -2, 8, 9, 12, hair)                                 # crown
    V.fill(c, -1, 11, -2, 0, 3, 10, hair)                                 # back
    for i in (-1, 10):
        V.fill(c, i, i + 1, 0, 5, 6, 10, hair)
    for i, k in ((0, 8), (1, 8), (2, 8), (3, 9), (4, 8), (5, 8), (7, 8), (8, 8), (9, 8), (9, 6)):
        c[(i, 10, k)] = hair                                              # fringe locks
    V.fill(c, 0, 10, 8, 11, 9, 11, hair)
    for _ in range(150):                                                  # curls: little clumps over the surface
        i, k = rng.randrange(-3, 12), rng.randrange(6, 14)
        j = rng.randrange(-4, 8)
        if (k < 9 and -1 < i < 10 and j > -2) or (j > 5 and k < 11):
            continue
        V.fill(c, i, i + 2, j, j + 2, k, k + 2 if k < 12 else k + 1, hair if rng.random() < 0.65 else shade(hair, 1.25))
    for i in (-1, 10):                                                    # ears
        V.fill(c, i, i + 1, 3, 6, 3, 6, skin)
    V.fill(c, 4, 6, 10, 11, 3, 4, shade(skin, 0.93))                      # nose
    face = K.face_mat(name + "_face", skin, face_path)
    for n in face.node_tree.nodes:
        if n.type == "TEX_IMAGE":
            n.interpolation = "Closest"
    y = 0.628
    corners = ((0.6, y, -0.6), (-0.6, y, -0.6), (-0.6, y, 0.5), (0.6, y, 0.5))
    uvs = [(0.5 + x / 1.95, 0.50 + (z + 0.06) / 2.05) for x, _, z in corners]
    head = V.mesh_object(name + "_Head", c, U, (-0.625, -0.625, -0.625), link=col, families={skin: "skin"},
                         quads=[(corners, uvs, face)])
    frame = K.mat(name + "_goggle", rec["hair"]["goggles"], rough=0.3, metal=0.5)
    lens = K.mat(name + "_lens", rec["face"]["lens"], rough=0.05, emit=0.9, spec=0.8)
    K.box(col, name + "_gstrap", (0, -0.02, 0.77), (1.56, 1.36, 0.13), K.mat(name + "_gband", rec["outfit"]["strap"]), head, bevel=0.0)
    for sx in (-1, 1):
        K.box(col, name + "_gframe", (sx * 0.34, 0.74, 0.79), (0.52, 0.22, 0.38), frame, head, rot=(-14, 0, 0), bevel=0.0)
        K.box(col, name + "_glens", (sx * 0.34, 0.86, 0.81), (0.34, 0.06, 0.22), lens, head, rot=(-14, 0, 0), bevel=0.0)
    K.box(col, name + "_gbridge", (0, 0.76, 0.80), (0.20, 0.14, 0.12), frame, head, bevel=0.0)
    return head


def build(cast_id, name=None, face_path=None):
    rec, name, col = K.begin(cast_id, name, face_path)
    both = lambda make: tuple(make(col, name, side, sx, rec) for side, sx in SIDES)
    return J.assemble(rec, name, col, DIMS, _torso(col, name, rec), _head(col, name, rec, face_path),
                      both(_upper), both(_fore), both(_thigh), both(_shin), torso_scale=(0.66, 0.82, 0.75), head_scale=1.06)
