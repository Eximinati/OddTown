"""Writes plan.json for broom_999 from the approved story bible (bible/production.json).
    python bounce/clips/broom_999/build_plan.py
Camera looks toward -y, +x is picture left. Each beat: the words, the place, who stands where, what they do,
the camera (exact "cam" -> "to" points), props (moving ones have "path" keys) and the System panel (jade signs).
"""
import json
import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
YARD, DARK, LIP, PAN = "lantern_terrace", "lantern_terrace_dark", "heavens_lip", "great_dustpan"
BEATS = []

# ------------------------------------------------------------------ little helpers


def cam(pos, to, fov=38, at="w0", on=None, move="push", amount=0.1, roll=0, **kw):
    d = dict(at=at, cam=list(pos), to=list(to), fov=fov, move=move, amount=amount, **kw)
    if on:
        d["on"] = on if isinstance(on, list) else [on]
    if roll:
        d["roll"] = roll
    return d


def D(who, do, at="w0", **kw):
    return dict(who=who, do=do, at=at, **kw)


def face(who, emotion, at="w0"):
    return D(who, "face", at, face=emotion)


def P(prop, pos, scale=1.0, yaw=0, path=None, **kw):
    d = dict(prop=prop, pos=list(pos), scale=scale, yaw=yaw, **kw)
    if path:
        d["path"] = path
    return d


def key(t, x, y, z, yaw=0, pitch=0, scale=1.0):
    return [t, x, y, yaw, z, pitch, scale]


def move(prop, *keys, **kw):
    """A moving prop from (t, x, y, z, yaw, pitch, scale) keys."""
    ks = [key(*k) for k in keys]
    return P(prop, (ks[0][1], ks[0][2], ks[0][4]), scale=ks[0][6], yaw=ks[0][3], path=ks, **kw)


def panel(text, pos, show="w0", red=False, size=0.75, **kw):
    """The System window. By default it is placed from the camera that shows it (see place_panels), like a game
    window at the top of the screen; hud=False keeps it at "pos", a thing standing in the world."""
    return dict(text=text, pos=list(pos), show=show, style="jade_red" if red else "jade", size=size, focus=True, **kw)


def tag(text, who, show="w0", red=False, **kw):
    """A manhwa status window floating above a character's head (the engine places it: core/syswin.py)."""
    return dict(text=text, follow=who, show=show, style="holo_red" if red else "holo", focus=True, hud=False, **kw)


def _when(v):
    m = re.match(r"w(\d+)([+-][\d.]+)?$", str(v))
    return (int(m.group(1)), float(m.group(2) or 0.0)) if m else (0, float(v))


def place_panels(b):
    """Put each window in the top part of the picture of the shot that is running when it appears, and take it away at
    the next cut (another camera would cut it off)."""
    shots = sorted(b["shots"], key=lambda s: _when(s["at"]))
    for sg in b.get("signs", []):
        if not sg.pop("hud", True) or not shots:
            continue
        k = max([i for i, s in enumerate(shots) if _when(s["at"]) <= _when(sg["show"])] or [0])
        s = shots[k]
        eye, to = s["cam"], s["to"]
        f = [to[i] - eye[i] for i in range(3)]
        dist = math.sqrt(sum(v * v for v in f))
        f = [v / dist for v in f]
        r = [f[1], -f[0], 0.0]
        n = math.hypot(r[0], r[1]) or 1.0
        r = [v / n for v in r]
        up = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]]
        lines = sg["text"].split("\n")
        unit = max(3.0, 0.52 * max(map(len, lines)) + 1.0)
        th, d = math.tan(math.radians(s["fov"]) / 2), dist * sg.pop("near", 0.82)
        size = (0.56 if unit > 4 else 0.44) * 2 * d * th * 0.5625 / unit
        grow = d / max(1.0, d - s.get("amount", 0.0) * dist) if s.get("move") == "push" else 1.0
        size /= math.sqrt(grow)
        tall = (0.95 * len(lines) + 0.9) * size / (2 * d * th)          # share of the picture's height
        lift = (0.5 - max(0.085, 0.5 - 0.46 / grow)) - tall / 2
        sg["pos"] = [round(eye[i] + d * (f[i] + 2 * th * lift * up[i]), 3) for i in range(3)]
        sg["size"] = round(size, 3)
        if k + 1 < len(shots) and ("hide" not in sg or _when(sg["hide"]) > _when(shots[k + 1]["at"])):
            sg["hide"] = shots[k + 1]["at"]


def beat(text, set_, place=None, do=None, shots=None, props=None, signs=None, fx=None, **kw):
    b = dict(text=text, set=set_, place=place or {}, do=do or [], shots=shots or [], props=props or [], life=[0, 0])
    if signs:
        b["signs"] = signs
    if fx:
        b["fx"] = fx
    b.update(kw)
    BEATS.append(b)
    return b


# ------------------------------------------------------------------ background life: something always moves

def sky(n=0, moon=True, carp=True):
    """Behind the courtyard: the moon, a giant koi swimming past, cranes flying in, floating islands."""
    out = []
    if moon:
        out.append(P("moon", (-7.5, -62, 29), scale=1.15))
    s = 1 if n % 2 == 0 else -1
    if carp:
        out.append(move("sky_carp", (0, -13 * s, -58, 17.5, 0 if s > 0 else 180), (8, 9 * s, -58, 20.0, 0 if s > 0 else 180)))
    out.append(move("crane_flock", (0, 8 * s, -75, 25, 0, 0, 0.9), (8, 5 * s, -46, 20, 0, 0, 0.9)))
    out.append(move("floating_rock", (0, -19, -52, 9.0), (4, -19, -52, 10.0), (8, -19, -52, 9.0)))
    out.append(move("floating_rock", (0, 17, -64, 15.0, 0, 0, 1.5), (4, 17, -64, 13.8, 0, 0, 1.5), (8, 17, -64, 15.0, 0, 0, 1.5)))
    return out


LANTERN_A, LANTERN_B = (10.3, -5.7, 5.9), (8.6, -5.7, 5.2)


def lanterns(lit=1):
    a = P("life_lantern", LANTERN_A, name="lantern")
    b = P("life_lantern" if lit == 2 else "life_lantern_dead", LANTERN_B)
    return [a, b]


def kitchen():
    return [P("kitchen_hall", (-11.0, -12.0, 0.0), yaw=-18), ]


def table(x=5.4, y=3.4):
    return [P("tea_table_set", (x, y, 0.0), yaw=8)]


def broom(scale=1.15, x=1.55, y=3.0, z=0.0, **kw):
    return [P("founder_broom", (x, y, z), scale=scale, **kw)]


# standard cameras in the courtyard (Tao stands at 0, 2.6)
TAO, MEI = (0.0, 2.6, 0), (-2.8, 0.0, -24)
WIDE = lambda **k: cam((0.0, 23.0, 6.2), (0.0, -3.0, 5.4), 44, **k)
MED = lambda x=0.0, y=2.6, **k: cam((x + 0.5, y + 11.0, 4.8), (x, y, 3.9), 34, **k)
UP = lambda x=0.0, y=2.6, **k: cam((x + 1.2, y + 10.0, 2.2), (x, y, 4.6), 40, **k)
SIGNCAM = lambda x=0.0, y=2.6, **k: cam((x + 0.4, y + 12.6, 4.3), (x, y, 5.45), 40, **k)
CLOSE = lambda x=0.0, y=2.6, **k: cam((x + 0.3, y + 7.8, 4.95), (x, y, 4.45), 33, **k)
XCLOSE = lambda x=0.0, y=2.6, **k: cam((x, y + 6.0, 4.75), (x, y, 4.6), 29, **k)
SIGNCLOSE = lambda x=0.0, y=2.6, **k: cam((x + 0.3, y + 8.4, 4.8), (x, y, 5.2), 37, **k)

# ------------------------------------------------------------------ 1. the hook

beat("In this murim world,", YARD, {"tao": TAO, "mei": (-3.9, -0.6, -24)},
     do=[face("tao", "scared"), face("mei", "shocked"), D("tao", "shock", "w1"), D("mei", "pose", "w0", pose="recoil")],
     props=sky(0, carp=True) + [move("walking_mountain_dirty", (0, 3, -66, 58, 0, 0, 0.55), ("w3", 0, -36, 31, 0, -8, 1.1), (3.5, 0, -30, 27, 0, -10, 1.2))]
     + lanterns(2) + kitchen(),
     shots=[cam((0.6, 15.0, 0.9), (-0.9, -8.0, 9.5), 64, on=["tao", "mei"], move="push", amount=0.16, shout="w2")],
     sfx=[["thud", "w0", 1.0], ["whoosh", "w1", 0.9]])

beat("you only get ninety-nine lives.", YARD, {"tao": TAO},
     do=[face("tao", "worried")],
     props=sky(0) + lanterns(2),
     shots=[cam((12.5, 7.0, 6.5), (13.5, -7.0, 6.5), 44, move="push", amount=0.14, roll=-7),
            cam((8.2, 4.5, 5.0), (9.5, -5.7, 6.0), 34, at="w3", move="push", amount=0.2, roll=6, punch="w3")],
     sfx=[["whoosh", "w3", 0.7]])

beat("I just lost number ninety-eight.", YARD, {"tao": TAO, "mei": MEI},
     do=[D("tao", "hide"), face("mei", "shocked"), D("mei", "look", "w1", turn=-20, nod=24)],
     props=sky(1) + lanterns(2)[:1] + [P("life_lantern", LANTERN_B, hide="w3"), P("life_lantern_dead", LANTERN_B, show="w3"),
            move("paper_tao", (0, 0, 3.0, 0.12, 0, 90, 1.0), (4, 0, 3.0, 0.12, 0, 90, 1.0)),
            move("spirit_tao", ("w1", 0.1, 2.4, 0.2, 0, 0, 0.3), ("w4", 0.1, 2.6, 3.3, 0, 0, 0.9), (4, 0.1, 2.6, 4.2, 0, 0, 0.9))],
     shots=[cam((-1.2, 11.5, 15.5), (-1.3, 1.8, 0.6), 42, on="mei", move="pull", amount=0.12),
            cam((-0.6, 14.0, 4.8), (-1.4, 1.4, 3.6), 40, at="w3", move="push", amount=0.1, on="mei")],
     sfx=[["bodyfall", "w0", 1.0], ["ui_pop", "w3", 0.6]])

beat("Ding! System unlocked.", YARD, {"tao": TAO, "mei": MEI},
     do=[face("tao", "shocked"), D("tao", "shock"), face("mei", "happy")],
     props=sky(1) + lanterns(1),
     signs=[panel("SYSTEM\nUNLOCKED", (0.0, 2.9, 7.5), show="w1")],
     shots=[SIGNCAM(on="tao", move="push", amount=0.16, roll=9, punch="w1")],
     sfx=[["ding", "w0", 1.0], ["sparkle", "w1", 0.6]])

WEAPONS = [(2.1, 3.2), (0.0, 3.2), (-2.1, 3.2)]


def weapons(rise=False, sword=1.0, spear=0.82, broom_=0.95):
    out = []
    for prop, (x, y), s in zip(("heaven_sword", "dragon_spear", "founder_broom"), WEAPONS, (sword, spear, broom_)):
        if rise:
            out.append(move(prop, (0, x, y, -4.5, 0, 0, s), ("w2", x, y, 2.0, 0, 0, s), (3, x, y, 2.3, 8, 0, s)))
        else:
            out.append(move(prop, (0, x, y, 2.0, -6, 0, s), (3, x, y, 2.3, 8, 0, s)))
    return out


beat("Choose your weapon.", YARD,
     props=sky(0) + weapons(rise=True),
     signs=[panel("CHOOSE\nWEAPON", (0.0, 1.6, 8.6), show="w0", hud=False, size=0.8)],
     shots=[cam((0.0, 17.5, 3.0), (0.0, 3.0, 5.4), 40, move="push", amount=0.1)],
     sfx=[["sparkle", "w0", 0.7], ["ding", "w2", 0.6]])

beat("Heaven Sword.", YARD,
     props=sky(0, carp=False) + [move("heaven_sword", (0, 0, 3.0, 1.9, -20, 0, 1.15), (2.5, 0, 3.0, 2.3, 20, 0, 1.15)),
                                 P("light_pillar", (0.0, -1.5, 0.0), show="w1")],
     signs=[panel("HEAVEN\nSWORD", (0.0, 3.4, 1.0), show="w0", size=0.55)],
     shots=[cam((2.2, 15.0, 0.9), (0.0, 3.0, 4.6), 47, move="push", amount=0.22, roll=-5, punch="w1")],
     sfx=[["thud", "w1", 1.0], ["sparkle", "w1", 0.8]])

beat("Dragon Spear.", YARD,
     props=sky(0, carp=False) + [move("dragon_spear", (0, 0, 3.0, 0.6, -30, 0, 1.0), (2.5, 0, 3.0, 0.9, 30, 0, 1.0)),
                                 move("spirit_dragon", ("w1", 0, 3.0, 0.2, 0, 0, 0.3), ("w1+0.5", 0, 3.0, 0.4, 120, 0, 0.85), (3, 0, 3.0, 0.6, 260, 0, 0.85))],
     signs=[panel("DRAGON\nSPEAR", (0.0, 3.4, 0.9), show="w0", size=0.55)],
     shots=[cam((-3.4, 14.5, 7.6), (0.0, 3.0, 4.3), 42, move="orbit", amount=0.3, roll=11)],
     sfx=[["whoosh", "w1", 1.0]])

beat("Or broom.", YARD,
     props=sky(1) + [P("founder_broom", (0.0, 3.0, 0.3), scale=1.0),
                     move("leaf_frog", (0, 0.75, 3.45, 0.95, 15, 0, 0.55), (2, 0.75, 3.45, 0.95, 15, 0, 0.55))],
     signs=[panel("BROOM", (-0.2, 2.4, 6.3), show="w1", hud=False, size=0.6)],
     shots=[cam((1.0, 14.0, 6.2), (0.0, 3.0, 3.9), 39, move="hold")],
     sfx=[["boing", "w1", 0.7]])

beat("Every life, I picked the sword.", YARD, {"tao": TAO},
     do=[face("tao", "determined"), D("tao", "pose", "w0", pose={"rarm.swing": 82, "rarm.raise": 10, "head.nod": -4})],
     props=sky(1) + [P("heaven_sword", (2.0, 4.0, 1.4), scale=0.8)]
     + [P("spirit_tao", (-2.5 - 1.7 * i, 1.4 - 2.4 * i, 0.3), scale=1.0, yaw=-10) for i in range(4)],
     shots=[cam((3.6, 14.0, 5.4), (-1.6, 0.0, 3.6), 40, on="tao", move="orbit", amount=0.22),
            MED(0.4, at="w3", on="tao", move="push", amount=0.14)],
     sfx=[["sparkle", "w0", 0.5]])

beat("Then a blossom made me sneeze.", YARD, {"tao": TAO},
     do=[face("tao", "confused"), D("tao", "pose", "w2", pose={"head.nod": -24, "torso.pitch": -12}), face("tao", "scared", "w3"),
         D("tao", "pose", "w5", pose={"head.nod": 30, "torso.pitch": 20}), face("tao", "disgusted", "w5")],
     props=sky(0) + [move("blossom", (0, 1.8, 4.0, 8.0, 0, 0, 0.7), ("w2", 0.7, 3.55, 4.2, 0, 0, 0.55), ("w5", 0.7, 3.55, 4.2, 0, 0, 0.55),
                          ("w5+0.4", 1.8, 8.0, 6.0, 90, 40, 0.55)),
                     move("sneeze_fan", ("w5", 0, 3.6, 4.0, 180, 0, 0.05), ("w5+0.45", 0, 3.6, 3.4, 180, 0, 0.42), show="w5")],
     shots=[CLOSE(on="tao", move="push", amount=0.1),
            XCLOSE(at="w3", on="tao", move="push", amount=0.2),
            cam((0.8, 13.0, 3.0), (0.0, 3.2, 4.2), 40, at="w5", on="tao", move="pull", amount=0.14, roll=-12, kick="w5")],
     sfx=[["whoosh", "w5", 1.0], ["thud", "w5", 0.9]])

beat("Ding! Broom rule:", YARD, {"tao": TAO, "mei": MEI},
     do=[face("tao", "shocked"), D("tao", "shock", "w0"), face("mei", "curious")],
     props=sky(0) + broom() + [move("heaven_sword", (0, 2.6, 0.5, 2.0, 0, 0, 0.8), ("w1", 2.6, 0.5, 2.0, 180, 0, 0.8), (2.4, 6.0, -8, 26.0, 180, -30, 0.8)),
                               move("dragon_spear", (0, -1.9, -0.5, 1.6, 0, 0, 0.75), ("w1", -1.9, -0.5, 1.6, 180, 0, 0.75), (2.4, -5.0, -9, 27.0, 180, -30, 0.75))],
     signs=[panel("BROOM\nRULE", (0.0, 2.9, 7.5), show="w1")],
     shots=[cam((0.8, 15.0, 1.4), (0.0, 2.6, 5.6), 46, on="tao", move="push", amount=0.14, punch="w1", roll=4)],
     sfx=[["ding", "w0", 1.0], ["whoosh", "w1", 0.9]])

beat("it sweeps anything you call dirt.", YARD, {"tao": TAO},
     do=[face("tao", "curious"), D("tao", "look", "w0", nod=-18)],
     props=sky(0) + broom(),
     signs=[panel("SWEEPS\nWHAT YOU\nCALL DIRT", (0.0, 2.9, 7.7), size=0.7, hide="w3")],
     shots=[SIGNCAM(on="tao", move="push", amount=0.14),
            CLOSE(at="w3", on="tao", move="push", amount=0.1)],
     sfx=[["sparkle", "w0", 0.6], ["sparkle", "w3", 0.6]])

beat("Lie to it, and you lose a life.", YARD, {"tao": TAO},
     do=[face("tao", "nervous"), D("tao", "nod", "w5")],
     props=sky(1) + broom(),
     signs=[panel("LIE =\n-1 LIFE", (0.0, 2.9, 7.6), red=True, size=0.85, sfx="thud", hide="w4")],
     shots=[cam((1.8, 14.0, 2.0), (0.0, 2.6, 5.6), 42, on="tao", move="push", amount=0.16, punch="w0"),
            CLOSE(at="w4", on="tao", move="push", amount=0.14)],
     sfx=[["thud", "w0", 1.0]])

beat("I had one left.", YARD, {"tao": TAO},
     do=[face("tao", "worried"), D("tao", "look", "w1", turn=38, nod=-12)],
     props=sky(0) + lanterns(1) + broom(),
     signs=[panel("LIVES: 1", (2.4, 2.0, 7.2), red=True, show="w2", size=0.7)],
     shots=[cam((-3.0, 18.5, 9.0), (3.6, -3.0, 4.4), 44, on="tao", move="pull", amount=0.14),
            cam((8.6, 3.0, 5.6), (10.0, -5.7, 5.9), 36, at="w2", move="push", amount=0.18, punch="w2")],
     sfx=[["thud", "w2", 0.6]])

SENIORS = {"bo": (5.4, -3.2, 24), "lin": (1.5, 0.4, 16), "pomp": (8.8, -0.2, 34)}

beat("I tried one dirty leaf.", YARD, {"tao": TAO},
     do=[face("tao", "determined"), D("tao", "point", "w1", xyz=[0.2, 4.6, 0.3]), D("tao", "look", "w1", nod=26)],
     props=sky(1) + broom() + [P("leaf_frog", (-0.55, 4.7, 0.05), scale=0.9, yaw=10)],
     shots=[cam((-1.6, 12.6, 1.4), (-0.2, 3.2, 2.7), 42, on="tao", move="push", amount=0.14),
            cam((-0.4, 8.0, 2.2), (-0.5, 4.6, 0.5), 30, at="w3", move="push", amount=0.14)],
     sfx=[["ui_pop", "w3", 0.5]])

beat("The frog on it left, too.", YARD, {"tao": TAO},
     do=[face("tao", "surprised"), D("tao", "look", "w2", turn=40, nod=-20), face("tao", "worried", "w4"),
         D("tao", "pose", "w0", pose={"rarm.swing": 75, "torso.twist": 28})],
     props=sky(1) + broom(x=1.9, y=3.3) + [move("leaf_frog", (0, -0.55, 4.7, 0.05, 10, 0, 0.9), ("w1", -0.2, 4.6, 0.3, 30, 0, 0.9),
                                               ("w3", 1.6, 4.0, 4.6, 140, 25, 0.9), (2.4, 9.0, -3.0, 11.0, 420, 50, 0.9))],
     shots=[cam((0.0, 14.5, 4.4), (0.6, 3.0, 3.4), 40, on="tao", move="hold", punch="w1")],
     sfx=[["whoosh", "w1", 1.0], ["boing", "w4", 0.5]])

beat("The seniors laughed.", YARD, {**SENIORS, "tao": (-2.0, 3.2, 30)},
     do=[face("bo", "happy"), face("lin", "happy"), face("pomp", "happy"), face("bo", "laughing", "w1"), face("lin", "laughing", "w1"),
         face("pomp", "laughing", "w1"), face("tao", "annoyed"),
         D("bo", "pose", "w1", pose="recoil"), D("lin", "pose", "w1", pose="chin_hand"), D("pomp", "hop", "w1"),
         D("bo", "point", "w2", xyz=[-2.0, 3.2, 4.0]), D("pomp", "point", "w2", xyz=[-2.0, 3.2, 4.0]), D("bo", "hop", "w2+0.3")],
     props=sky(0) + table(5.4, 3.4) + lanterns(1) + broom(x=-1.9, y=3.0),
     shots=[cam((2.0, 20.0, 1.6), (5.3, -1.4, 4.8), 46, on=["bo", "lin", "pomp"], move="push", amount=0.14, roll=-5)],
     signs=[tag("SENIOR\nLevel 90", "bo")],
     sfx=[["boing", "w1", 0.7], ["ui_pop", "w2", 0.7]])

beat("I called them dirt.", YARD, {**SENIORS, "tao": (-2.0, 3.2, -22)},
     do=[face("tao", "angry"), D("tao", "pose", "w1", pose={"rarm.swing": 92, "rarm.twist": -30}), face("bo", "surprised", "w3"), face("lin", "shocked", "w3"),
         face("pomp", "surprised", "w3"), D("lin", "shock", "w3")],
     props=sky(0) + table(5.4, 3.4) + broom(x=-1.9, y=3.0),
     shots=[CLOSE(-2.0, 3.2, at="w0", on="tao", move="push", amount=0.14, roll=12),
            cam((1.5, 18.0, 6.4), (5.3, -1.4, 3.8), 42, at="w2", on=["bo", "lin", "pomp"], move="push", amount=0.12)],
     sfx=[["thud", "w3", 0.6]])

beat("I meant it.", YARD, {"tao": TAO},
     do=[face("tao", "tired"), D("tao", "nod", "w1")],
     props=sky(1) + broom(),
     signs=[panel("TRUE", (0.0, 2.2, 6.6), show="w1", size=0.5)],
     shots=[SIGNCLOSE(on="tao", move="push", amount=0.16)],
     sfx=[["ding", "w2", 0.9]])

beat("Ding! Level fifty.", YARD, {**SENIORS, "tao": (-2.6, 3.6, 20)},
     do=[face("tao", "shocked"), face("bo", "scared"), face("lin", "scared"), face("pomp", "scared"),
         D("tao", "pose", "w0", pose={"rarm.swing": 88, "torso.twist": 35}),
         D("bo", "jump", "w1", dx=7.0, dy=-4.0, height=6.0), D("lin", "jump", "w1", dx=8.0, dy=-4.0, height=8.0),
         D("pomp", "jump", "w1", dx=8.0, dy=3.0, height=5.0)],
     props=sky(0) + [move("tea_table_set", (0, 5.4, 3.4, 0, 8, 0, 1.0), ("w1", 5.4, 3.4, 0, 8, 0, 1.0), (2.6, 17.0, -6.0, 8.0, 200, 140, 1.0)),
                     move("goose", ("w1", 6.0, -1.0, 3.0, 90, 0, 1.0), (2.6, -6.0, -3.0, 11.0, 110, -18, 1.0)),
                     move("dust_puff", ("w1", 3.0, 0.0, 0.0, 0, 0, 0.2), ("w2", 9.0, -2.0, 0.5, 0, 0, 1.1), (3.0, 15.0, -3.0, 1.0, 0, 0, 1.3), show="w1"),
                     move("founder_broom", (0, -0.4, 3.2, 0, 0, 0, 1.15), ("w2", -0.3, 3.2, 0, 0, 0, 1.15), ("w2+0.35", -0.2, 3.2, 0, 0, 0, 1.75), (3.0, -0.2, 3.2, 0, 0, 0, 1.7))],
     signs=[tag("TAO\nLevel 50", "tao", show="w1")],
     shots=[cam((0.0, 23.0, 1.2), (1.2, -1.0, 6.0), 52, on=["tao"], move="push", amount=0.08, kick="w1", roll=-6)],
     sfx=[["ding", "w0", 1.0], ["whoosh", "w1", 1.0], ["thud", "w1", 1.0], ["sparkle", "w2", 0.9]])

BIG = dict(scale=1.75, x=1.9, y=2.9)

beat("Elder Sister Mei remembers none of this.", YARD, {"mei": (-1.6, 3.0, -8)},
     do=[face("mei", "happy"), D("mei", "hold", "w0", item="mooncake", arm="down"), D("mei", "pose", "w0", pose={"rarm.swing": 48, "rarm.raise": 26}), D("mei", "look", "w3", turn=18, nod=8), face("mei", "curious", "w5")],
     props=sky(1),
     signs=[panel("SHE FORGOT", (-1.6, 3.0, 7.0), show="w1", hide="w4", size=0.55)],
     shots=[cam((0.4, 11.4, 6.6), (-1.6, 3.0, 4.6), 32, on="mei", move="orbit", amount=0.22),
            cam((-3.6, 9.5, 4.0), (-1.7, 3.0, 4.2), 32, at="w4", on="mei", move="push", amount=0.12)],
     sfx=[["sparkle", "w0", 0.4]])

beat("I've lived this night ninety-nine times.", YARD, {"tao": (0.9, 2.8, 26), "mei": (-2.4, 0.2, -28)},
     do=[face("tao", "tired"), face("mei", "surprised", "w3"), D("tao", "say", "w0", until="w5"), D("mei", "say", "w1", until="w5"),
         D("tao", "pose", "w1", pose="shrug"), D("mei", "shock", "w4")],
     props=sky(1) + broom(**{**BIG, "x": 3.1, "y": 2.2}),
     shots=[cam((-3.6, 15.0, 1.3), (-0.6, 1.8, 4.6), 44, on=["tao", "mei"], move="orbit", amount=0.26),
            cam((0.2, 15.5, 4.8), (-0.7, 1.6, 4.0), 36, at="w4", on=["tao", "mei"], move="push", amount=0.12)],
     signs=[tag("TAO\nLoop 99", "tao", hide="w4"), tag("MEI\nElder Sister", "mei", show="w4")],
     sfx=[["sparkle", "w0", 0.5]])

beat("Every time, she wishes on the moon.", YARD, {"mei": (-2.2, 2.4, 4), "tao": (2.0, 2.0, 30)},
     do=[face("mei", "relieved"), D("mei", "pose", "w0", pose={"rarm.swing": 55, "larm.swing": 55, "rarm.twist": 30, "larm.twist": 30, "head.nod": -20}),
         D("mei", "say", "w3", until="w6"), face("tao", "curious"), D("tao", "look", "w3", turn=22)],
     props=sky(0, moon=False) + [P("moon", (-4.0, -32, 14.5), scale=0.8, name="wish_moon"),
                     move("blossom", ("w2", -2.2, 3.1, 4.6, 0, 0, 0.3), ("w6", -3.2, -6.0, 9.5, 0, 0, 0.6), (4, -3.4, -12, 11.5, 0, 0, 0.6), show="w2")],
     fx=[dict(kind="motes", at="w2", on="mei", mode="rise", n=26, dur=1.8, color="#fff3c4")],
     shots=[cam((0.6, 14.0, 1.6), (-1.6, 0.0, 6.6), 46, on="mei", move="push", amount=0.14)],
     sfx=[["sparkle", "w3", 0.8]])

POT_AT = (-4.3, 0.7)


def cooking(pot_z=1.95):
    return [P("brick_stove", (POT_AT[0], POT_AT[1], 0.0), scale=0.9), P("rice_pot", (POT_AT[0], POT_AT[1], pot_z * 0.9), scale=0.9)]


beat("She always hands me this dirty pot.", YARD, {"mei": (-2.4, 0.6, 12), "tao": (0.8, 2.9, 24)},
     do=[face("mei", "happy"), D("mei", "point", "w2", xyz=[POT_AT[0], POT_AT[1], 2.6]), face("tao", "annoyed", "w3"), D("tao", "look", "w4", turn=-28, nod=14)],
     props=sky(0) + cooking() + kitchen(),
     not_shown={"hands": "Mei points at the pot she means; nobody's hands are the subject"},
     shots=[cam((-1.0, 18.0, 5.6), (-1.4, 1.8, 3.4), 42, on=["mei", "tao"], move="push", amount=0.12),
            cam((-2.4, 8.6, 5.0), (-4.3, 0.7, 2.5), 34, at="w5", move="push", amount=0.14)],
     sfx=[["thud", "w5", 0.4]])

beat("Tonight, I didn't wash it.", YARD, {"mei": (-2.4, 0.6, 12), "tao": (1.1, 2.9, -30)},
     do=[face("tao", "smirking"), D("tao", "point", "w2", xyz=[POT_AT[0], POT_AT[1], 2.4]), face("mei", "nervous", "w2"), D("mei", "look", "w3", turn=-30)],
     props=sky(0) + cooking() + broom(x=2.7, y=2.6, scale=1.75) + kitchen(),
     signs=[panel("NOT\nWASHED", (-4.2, 1.4, 6.3), show="w3", red=True, size=0.55)],
     shots=[cam((2.6, 12.5, 1.7), (0.1, 2.6, 4.3), 42, on="tao", move="push", amount=0.16, punch="w2")],
     sfx=[["thud", "w3", 0.5]])

beat("The pot was stuck to the stove.", YARD, {"mei": (-1.2, 0.8, -14), "tao": (2.0, 3.2, -40)},
     do=[face("tao", "shocked"), face("mei", "shocked"), D("tao", "pose", "w0", pose={"rarm.swing": 100, "torso.twist": -35}),
         D("mei", "shock", "w4"), D("mei", "look", "w5", turn=-20, nod=-18)],
     props=sky(1) + [move("rice_pot", (0, -4.3, 0.7, 1.75, 0, 0, 0.9), ("w1", -4.3, 0.7, 1.75, 0, 0, 0.9), ("w3", -4.2, 0.7, 4.4, 0, 14, 0.9), ("w6", -3.6, 0.7, 6.4, 20, 26, 0.9)),
                     move("brick_stove", (0, -4.3, 0.7, 0, 0, 0, 0.9), ("w3", -4.3, 0.7, 0, 0, 0, 0.9), ("w4", -4.2, 0.7, 1.0, 0, 6, 0.9), ("w6", -3.6, 0.7, 3.9, 14, 18, 0.9)),
                     move("dust_puff", ("w3", -4.3, 0.5, -0.4, 0, 0, 0.1), ("w4", -4.3, 0.5, 0.0, 0, 0, 0.6), (4, -4.3, 0.5, 0.2, 0, 0, 0.8), show="w3")]
     + broom(x=3.4, y=2.4, scale=1.75) + kitchen(),
     shots=[cam((-1.0, 17.0, 7.6), (-2.6, 0.5, 3.6), 40, on=["mei"], move="push", amount=0.1, kick="w3")],
     sfx=[["whoosh", "w1", 1.0], ["thud", "w4", 1.0]])

COOK = {"cook": (-11.0, -10.4, 0)}

beat("The stove was stuck to the kitchen.", YARD, COOK,
     do=[face("cook", "shocked"), D("cook", "hold", "w0", item="bun"), D("cook", "shock", "w4"), D("cook", "look", "w4", nod=-22)],
     props=sky(1) + [move("kitchen_hall", (0, -11.0, -12.0, 0.0, -18, 0, 1.0), ("w3", -11.0, -12.0, 0.4, -18, 0, 1.0), ("w6", -10.0, -13.0, 8.5, -6, -9, 1.0), (5, -6.0, -16.0, 16.0, 20, -16, 1.0)),
                     move("brick_stove", (0, -9.6, -8.4, 3.0, 14, 18, 0.9), ("w6", -9.0, -9.5, 9.0, 30, 26, 0.9), (5, -5.0, -13, 17.0, 60, 30, 0.9)),
                     move("rice_pot", (0, -9.6, -8.4, 5.6, 14, 24, 0.9), ("w6", -8.9, -9.5, 11.6, 30, 34, 0.9), (5, -4.9, -13, 19.6, 60, 40, 0.9)),
                     move("dust_puff", ("w3", -11.0, -14.5, -0.3, 0, 0, 0.3), ("w5", -11.0, -14.5, 0.0, 0, 0, 1.0), (5, -11.0, -14.5, 0.3, 0, 0, 1.1), show="w3")],
     not_shown={"stuck": "the stove, pot and hall rise together"},
     shots=[cam((-7.0, 9.0, 1.2), (-10.6, -11.5, 7.0), 56, move="push", amount=0.1, shout="w3"),
            cam((-9.4, -2.0, 4.2), (-11.0, -10.4, 4.4), 36, at="w5", on="cook", move="push", amount=0.14)],
     sfx=[["thud", "w3", 1.0], ["whoosh", "w4", 1.0], ["thud", "w6", 0.8]])

beat("There went everybody's dinner.", YARD, {"mei": (-1.4, 2.8, -6), "tao": (1.8, 1.8, 18)},
     do=[face("mei", "sad"), face("tao", "embarrassed"), D("mei", "point", "w1", xyz=[-1.6, 6.0, 5.4]), D("tao", "look", "w1", turn=-26, nod=-16)],
     props=sky(0) + [move("bun", (0, -5.0, 3.6, 5.6, 0, 0, 0.8), ("w2", -1.7, 4.0, 4.9, 0, 40, 0.8), (3, 3.0, 4.2, 6.2, 0, 150, 0.8)),
                     move("bun", (0, -6.0, -3.0, 8.0, 0, 20, 1.0), (3, 2.0, -3.0, 9.6, 0, 200, 1.0)),
                     move("bun", (0, -3.0, -8.0, 9.0, 0, 0, 1.2), (3, 5.0, -9.0, 11.5, 0, 120, 1.2)),
                     move("kitchen_hall", (0, -3.0, -26.0, 14.0, 24, -14, 0.9), (3, 6.0, -34.0, 20.0, 60, -20, 0.9))]
     + broom(x=3.3, y=1.2, scale=1.75),
     signs=[panel("DINNER\nLOST", (-2.2, 1.0, 7.6), show="w2", red=True, size=0.55)],
     shots=[cam((0.3, 14.5, 4.0), (-0.6, 2.4, 5.0), 40, on=["mei", "tao"], move="push", amount=0.1)],
     sfx=[["whoosh", "w0", 0.8], ["boing", "w3", 0.6]])

beat("Ding! Level one hundred.", YARD, {"tao": (-0.4, 3.0, 8), "mei": (-3.6, 0.2, -20)},
     do=[face("tao", "surprised"), D("tao", "look", "w1", nod=-30), face("mei", "suspicious", "w2"), D("mei", "look", "w2", turn=-44)],
     props=sky(1) + [move("founder_broom", (0, 1.9, 2.9, 0, 0, 0, 1.75), ("w1", 1.9, 2.9, 0, 0, 0, 1.75), ("w3", 2.1, 2.6, 0, 0, 0, 3.6), (4, 2.1, 2.6, 0, 0, 0, 3.7))],
     signs=[tag("TAO\nLevel 100", "tao", show="w1")],
     shots=[cam((-2.4, 17.0, 0.8), (0.4, 2.0, 7.6), 58, on=["tao", "mei"], move="pull", amount=0.1)],
     sfx=[["ding", "w0", 1.0], ["sparkle", "w2", 1.0], ["whoosh", "w2", 0.6]])

# ------------------------------------------------------------------ Heaven's Lip


def lip_sky(n=0):
    s = 1 if n % 2 == 0 else -1
    return [move("floating_rock", (0, -18, -50, 8.0), (4, -18, -50, 9.2), (8, -18, -50, 8.0)),
            move("floating_rock", (0, 20, -66, 16.0, 0, 0, 1.6), (4, 20, -66, 14.6, 0, 0, 1.6)),
            move("crane_flock", (0, 9 * s, -70, 22, 0, 0, 0.8), (8, 4 * s, -48, 17, 0, 0, 0.8))]


LT, LM = (1.3, 2.4, 0), (-2.0, -0.4, -22)


def lip_broom(x=3.9, y=1.8, scale=2.3):
    return [P("founder_broom", (x, y, 0.0), scale=scale)]


beat("Next, the dragon.", LIP, {"tao": LT, "mei": LM},
     do=[face("tao", "tired"), face("mei", "nervous"), D("tao", "pose", "w0", pose={"larm.swing": 120, "larm.bend": 50}),
         D("mei", "look", "w2", turn=30, nod=-16), D("mei", "shock", "w2")],
     props=lip_sky(0) + lip_broom() + [move("ink_dragon", (0, -2.0, -32.0, -24.0, 0, 0, 1.0), ("w1", -2.0, -32.0, -17.0, 0, 0, 1.0), ("w2+0.5", -2.0, -32.0, 2.0, 0, 0, 1.05), (4, -2.0, -31.0, 1.0, 0, 0, 1.05))],
     shots=[cam((2.0, 21.0, 12.0), (-0.4, -14.0, 5.0), 52, on=["tao", "mei"], move="push", amount=0.1, shout="w2")],
     sfx=[["whoosh", "w1", 1.0], ["thud", "w2", 1.0]])

beat("Right on time.", LIP, {"tao": LT},
     do=[face("tao", "tired"), D("tao", "pose", "w0", pose={"head.nod": -18, "larm.swing": 130, "larm.bend": 80})],
     props=lip_sky(0) + lip_broom() + [P("ink_dragon", (-2.0, -31.0, 1.0), scale=1.05)],
     signs=[panel("AGAIN?", (1.3, 2.4, 6.6), show="w1", size=0.55)],
     shots=[SIGNCLOSE(1.3, 2.4, on="tao", move="push", amount=0.14)],
     sfx=[["boing", "w2", 0.4]])

beat("Dirty dragon.", LIP, {"tao": (2.6, 4.0, -18)},
     do=[face("tao", "smirking"), D("tao", "point", "w1", xyz=[-2.0, -28.0, 13.0])],
     props=lip_sky(1) + [move("ink_dragon", (0, -3.0, -28.0, 1.0, 0, 0, 1.1), ("w1+0.4", -3.0, -28.0, 0.6, 0, 6, 1.1))] + lip_broom(x=5.0, y=2.8),
     shots=[cam((1.0, 17.0, 2.0), (-0.8, -18.0, 9.0), 50, on="tao", move="push", amount=0.1),
            cam((-1.0, -13.0, 11.0), (-3.0, -28.0, 13.6), 40, at="w1", move="push", amount=0.14, punch="w1")],
     sfx=[["ui_pop", "w1", 0.6]])

def eye_frame(x, y):
    """A red seal-shaped window: we are looking through the dragon's eye."""
    bars = [(0, 6.7, 4.6, 0.34), (0, 1.5, 4.6, 0.34), (-2.3, 1.5, 0.34, 5.54), (2.3, 1.5, 0.34, 5.54)]
    return [dict(pos=[x + dx, y, z], size=[w, 0.3, h], color="#E0303A") for dx, z, w, h in bars]


beat("Someone watched through his eyes.", LIP, {"gahm": (30.0, -60.0, 0)},
     do=[face("gahm", "smirking"), face("gahm", "furious", "w4"), D("gahm", "pose", "w4", pose={"rarm.swing": 120, "rarm.raise": 30, "rarm.bend": 90})],
     props=lip_sky(1) + [P("ink_dragon", (-2.0, -31.0, 1.0), scale=1.05)] + eye_frame(30.0, -58.6),
     shots=[cam((-3.2, -18.0, 16.0), (-2.95, -29.4, 15.4), 30, move="push", amount=0.4),
            cam((30.0, -42.0, 4.5), (30.0, -60.0, 4.3), 33, at="w2", on="gahm", move="push", amount=0.2)],
     sfx=[["whoosh", "w3", 0.6]])

MTN_HERE = (0.0, -40.0, 0.0)
GAHM = {"gahm": (0.0, -33.6, 0)}


def mountain_floor(dirty=False, scale=1.0):
    return [P("walking_mountain_dirty" if dirty else "walking_mountain_clean", MTN_HERE, scale=scale)]


def gahm_cam(at="w0", to_z=3.9, fov=36, **k):
    return cam((0.6, -21.6, 4.4), (0.0, -33.6, to_z), fov, at=at, on="gahm", **k)


beat("Ding! Level five hundred.", LIP, {"tao": (1.8, 2.6, -20), "mei": (-2.0, 0.0, 10)},
     do=[face("tao", "confident"), face("mei", "surprised"), D("tao", "pose", "w0", pose={"rarm.swing": 100, "torso.twist": 40}), D("mei", "shock", "w2")],
     props=lip_sky(0) + [move("calligraphy_stroke", (0, -4.0, -30.0, 12.0, 0, 0, 0.8), ("w1", -2.0, -30.0, 12.5, 0, 0, 0.9), (3.0, 44.0, -34.0, 17.0, 0, 0, 1.0)),
                         move("founder_broom", (0, 3.0, 2.0, 0, 0, 0, 2.3), ("w2", 3.0, 2.0, 0, 0, 0, 2.3), ("w3", 3.2, 1.6, 0, 0, 0, 4.4), (4, 3.2, 1.6, 0, 0, 0, 4.5))],
     not_shown={"level": "shown on the panel"},
     signs=[tag("TAO\nLevel 500", "tao", show="w1")],
     shots=[cam((-0.6, 21.0, 9.2), (2.2, -8.0, 7.0), 54, on=["tao", "mei"], move="orbit", amount=0.1)],
     sfx=[["whoosh", "w0", 1.0], ["ding", "w1", 1.0], ["sparkle", "w3", 0.9]])

beat("Then came the Demon Lord's", LIP, {"tao": LT},
     do=[face("tao", "scared"), D("tao", "look", "w1", nod=-30)],
     props=lip_sky(1) + lip_broom(scale=3.0, x=4.6, y=0.8)
     + [move("walking_mountain_clean", (0, 0, -96.0, 30.0, 0, 0, 1.3), (3.0, 0, -52.0, 19.0, 0, -5, 1.45)),
        move("moon", (0, 9.0, -98.0, 52.0, 0, 0, 1.2), (3.0, 10.0, -54.0, 39.0, 0, 0, 1.2))],
     shots=[cam((0.0, 17.0, 1.0), (0.0, -20.0, 12.5), 60, on="tao", move="pull", amount=0.08, shout="w1")],
     sfx=[["thud", "w0", 0.9], ["whoosh", "w2", 0.8]])

beat("flying mountain.", LIP, GAHM,
     do=[face("gahm", "smirking"), D("gahm", "pose", "w0", pose="arms_crossed"), D("gahm", "pose", "w1", pose={"rarm.swing": 70, "rarm.bend": 120, "head.tilt": 14})],
     props=mountain_floor(),
     signs=[panel("DEMON\nLORD", (0.0, -33.0, 7.6), show="w0", red=True, size=0.62)],
     shots=[gahm_cam(fov=40, to_z=4.7, move="push", amount=0.14)],
     sfx=[["thud", "w0", 1.0]])

beat("It squashed me last life.", LIP, {"tao": LT},
     do=[face("tao", "scared"), D("tao", "pose", "w1", pose="guard_chest"), face("tao", "sad", "w3")],
     props=lip_sky(1) + lip_broom(x=4.0, y=1.6) + [P("paper_tao", (1.3, 1.2, 5.75), scale=0.55, show="w1", hide="w3")],
     shots=[cam((1.8, 12.4, 4.4), (1.3, 2.4, 5.3), 36, on="tao", move="push", amount=0.14, roll=8),
            MED(0.4, 2.2, at="w3", on="tao", move="push", amount=0.1, roll=-8)],
     sfx=[["bodyfall", "w1", 0.8]])

beat("Same mountain. Same iron ring.", LIP, {"tao": LT},
     do=[face("tao", "nervous"), D("tao", "look", "w0", nod=-26)],
     props=lip_sky(0) + lip_broom() + [move("walking_mountain_clean", (0, 0, -46.0, 22.0, 0, 0, 1.3), (4.0, 0, -36.0, 19.0, 0, -18, 1.35))],
     shots=[cam((0.4, 19.0, 2.0), (0.0, -20.0, 11.0), 56, on="tao", move="push", amount=0.1),
            cam((0.0, -4.0, 0.8), (0.0, -34.0, 6.0), 44, at="w2", move="push", amount=0.2, punch="w4")],
     sfx=[["thud", "w4", 1.0]])

beat("Mei screamed,", LIP, {"tao": (1.0, 2.4, 0), "mei": (-2.2, 0.0, -30)},
     do=[face("tao", "scared"), face("mei", "scared"), D("mei", "point", "w0", xyz=[1.0, 2.4, 3.4]), D("mei", "say", "w1", until="w1+0.6")],
     props=lip_sky(0) + lip_broom(x=4.0) + [P("walking_mountain_clean", (0.0, -40.0, 17.0), scale=1.3)],
     shots=[cam((0.2, 16.0, 4.4), (-0.5, 1.4, 4.0), 45, on=["mei", "tao"], move="push", amount=0.14, crash="w1")],
     sfx=[["whoosh", "w0", 0.9]])

beat("\"Run!\"", LIP, {"mei": (-0.8, 3.0, 0)},
     do=[face("mei", "scared"), D("mei", "say", "w0", until="w0+1.2"), D("mei", "pose", "w0", pose="both_arms_up")],
     props=lip_sky(1) + [P("walking_mountain_clean", (0.0, -40.0, 17.0), scale=1.3)],
     not_shown={"run": "Mei shouts it; Tao has frozen, so nobody runs"},
     signs=[panel("RUN!", (-0.8, 3.0, 6.55), red=True, size=0.55)],
     shots=[cam((-0.6, 9.4, 3.6), (-0.8, 3.0, 4.9), 41, on="mei", move="push", amount=0.24, shout="w0", roll=-6)],
     sfx=[["thud", "w0", 1.0]])

beat("Then I froze.", LIP, {"tao": (1.0, 2.4, 0), "mei": (-2.8, -0.6, -26)},
     do=[face("tao", "shocked"), face("mei", "worried"), D("tao", "pose", "w1", pose={"rarm.swing": 110, "larm.swing": 30, "torso.twist": 20}),
         D("mei", "pose", "w2", pose="hold_forward")],
     props=lip_sky(0) + lip_broom(x=4.0),
     signs=[tag("TAO\nFROZEN", "tao", show="w2")],
     shots=[cam((0.0, 14.0, 7.8), (-0.9, 1.4, 3.6), 43, on=["tao", "mei"], move="hold", punch="w2")],
     sfx=[["ding", "w2", 0.7]])

beat("The Demon Lord had washed it.", LIP, GAHM,
     do=[face("gahm", "confident"), D("gahm", "hold", "w0", item="duster", arm="down"), D("gahm", "pose", "w0", pose={"rarm.swing": 48, "rarm.raise": 34}), D("gahm", "look", "w3", turn=24), D("gahm", "look", "w5", turn=-16)],
     props=mountain_floor(),
     signs=[tag("DEMON LORD\nLevel 900", "gahm", red=True, hide="w4"), panel("WASHED", (0.0, -33.0, 7.9), show="w4", size=0.62)],
     shots=[cam((10.0, -14.0, 7.0), (0.0, -38.0, 0.5), 52, on="gahm", move="orbit", amount=0.26),
            gahm_cam(at="w4", to_z=4.6, fov=40, move="push", amount=0.14)],
     sfx=[["sparkle", "w4", 1.0]])

beat("Spotless.", LIP, {},
     props=mountain_floor(),
     signs=[panel("100%\nCLEAN", (-3.0, -31.0, 4.6), size=0.62)],
     shots=[cam((-6.0, -20.0, 3.2), (-3.0, -33.0, 2.6), 40, move="push", amount=0.2, punch="w0")],
     sfx=[["sparkle", "w0", 1.0], ["ding", "w0", 0.7]])

beat("One lie,", LIP, {"tao": LT},
     do=[face("tao", "nervous"), D("tao", "pose", "w0", pose={"larm.swing": 130, "larm.bend": 110}), D("tao", "look", "w1", turn=26)],
     props=lip_sky(1) + lip_broom(),
     signs=[panel("-1", (1.3, 2.4, 6.7), show="w0", red=True, size=0.55)],
     shots=[SIGNCLOSE(1.3, 2.4, on="tao", move="push", amount=0.16, roll=-9)],
     sfx=[["thud", "w1", 0.7]])

beat("and my last lantern goes out.", YARD, {},
     props=sky(0, carp=False) + [move("life_lantern", (0, 10.3, -5.7, 5.9), ("w2", 10.3, -5.7, 5.9), ("w3", 10.3, -5.7, 5.7, 0, 16, 0.55), ("w4", 10.3, -5.7, 5.9, 0, -10, 0.95),
                                      ("w5", 10.3, -5.7, 5.8, 0, 8, 0.4), (3.5, 10.3, -5.7, 5.9, 0, 0, 0.75), name="lantern"),
                                 P("life_lantern_dead", LANTERN_B)],
     shots=[cam((9.7, 0.2, 6.2), (10.2, -5.7, 6.6), 40, move="push", amount=0.16)],
     sfx=[["ui_pop", "w3", 0.5]])

SHAKE = ({"do": "pose", "pose": {"torso.twist": 16, "head.tilt": 20}}, {"do": "pose", "pose": {"torso.twist": -16, "head.tilt": -20}})

beat("Mei yelled,", LIP, {"tao": (1.0, 2.4, 14), "mei": (-1.6, 1.6, -44)},
     do=[face("tao", "shocked"), face("mei", "angry"), D("mei", "pose", "w0", pose="hold_forward"), D("mei", "say", "w1", until="w1+0.5"),
         {"who": "tao", "at": "w0", **SHAKE[0]}, {"who": "tao", "at": "w0+0.3", **SHAKE[1]}, {"who": "tao", "at": "w1", **SHAKE[0]}],
     props=lip_sky(0) + lip_broom(x=4.0),
     shots=[cam((0.7, 13.0, 4.0), (-0.2, 2.2, 4.0), 38, on=["tao", "mei"], move="push", amount=0.12, roll=10)],
     sfx=[["whoosh", "w0", 0.6]], contacts=[["tao", "mei", "w0", "end"]])

beat("\"Call it dirty!\"", LIP, {"mei": (-0.8, 3.0, 8)},
     do=[face("mei", "angry"), D("mei", "say", "w0", until="w2+0.4"), D("mei", "point", "w2", xyz=[5.0, -20.0, 9.0])],
     props=lip_sky(0) + [P("walking_mountain_clean", (0.0, -40.0, 17.0), scale=1.3)],
     signs=[panel("CALL IT\nDIRTY!", (-0.8, 3.0, 6.75), red=True, size=0.5)],
     shots=[SIGNCLOSE(-0.8, 3.0, on="mei", move="push", amount=0.16, shout="w2")],
     sfx=[["thud", "w2", 0.6]])

beat("I couldn't. It wasn't.", LIP, {"tao": LT},
     do=[face("tao", "sad"), D("tao", "look", "w0", turn=18), D("tao", "look", "w0+0.35", turn=-18), D("tao", "look", "w1", turn=0),
         face("tao", "curious", "w2"), D("tao", "look", "w3", turn=-34, nod=-6)],
     props=lip_sky(1) + [P("blossom", (0.35, 3.2, 4.0), scale=0.55, show="w2")],
     shots=[cam((1.5, 9.4, 3.6), (1.0, 2.4, 4.5), 30, on="tao", move="hold"),
            cam((0.4, 9.0, 4.8), (1.0, 2.6, 4.4), 31, at="w2", on="tao", move="push", amount=0.12)],
     sfx=[["ding", "w3", 0.6]])

beat("So I sniffed the blossom in Mei's hair.", LIP, {"tao": (0.4, 2.6, -34), "mei": (-1.2, 2.6, 28)},
     do=[face("tao", "determined"), face("mei", "confused"), D("tao", "pose", "w2", pose={"torso.pitch": 18, "head.nod": -16}),
         face("mei", "shocked", "w5"), D("mei", "pose", "w5", pose="recoil")],
     props=lip_sky(0) + [move("blossom", (0, -0.85, 2.95, 5.0, 0, 0, 0.55), ("w5", -0.85, 2.95, 5.0, 0, 0, 0.55), ("w7", -1.15, 2.85, 5.0, 0, 0, 0.55))],
     fx=[dict(kind="motes", at="w2", on="tao", mode="inflow", n=20, dur=1.4, color="#ffd3ea")],
     shots=[cam((0.2, 15.0, 7.2), (-0.4, 2.6, 4.0), 34, on=["tao", "mei"], move="push", amount=0.16),
            cam((-0.4, 11.5, 4.6), (-0.4, 2.7, 4.5), 36, at="w4", on=["tao", "mei"], move="push", amount=0.14)],
     sfx=[["whoosh", "w2", 0.5]], contacts=[["tao", "mei", -1.0, "end"]])

beat("For one second, nothing happened.", LIP, {"tao": LT},
     do=[face("tao", "confused"), D("tao", "nod", "w4"), face("tao", "scared", "w4")],
     props=lip_sky(0),
     signs=[panel("...", (1.3, 2.4, 6.5), show="w1", size=0.55, hide="w3")],
     shots=[SIGNCLOSE(1.3, 2.4, on="tao", move="hold"),
            XCLOSE(1.3, 2.4, at="w3", on="tao", move="push", amount=0.22)],
     sfx=[["ui_pop", "w4", 0.4]])

beat("Then I sneezed on his clean mountain.", LIP, {"tao": (1.2, 3.0, 176)},
     do=[face("tao", "disgusted"), D("tao", "pose", "w0", pose={"head.nod": -28, "torso.pitch": -14}),
         D("tao", "pose", "w2", pose={"head.nod": 30, "torso.pitch": 24})],
     props=lip_sky(1) + lip_broom(x=4.4, y=2.6)
     + [P("walking_mountain_clean", (0.0, -38.0, 14.0), scale=1.2, hide="w4"), P("walking_mountain_dirty", (0.0, -38.0, 14.0), scale=1.2, show="w4"),
        move("sneeze_fan", ("w2", 1.2, 2.2, 3.9, 0, 0, 0.05), ("w2+0.3", 1.2, 1.7, 3.8, 0, 0, 0.34), ("w3", 1.1, 1.0, 3.7, 0, 0, 0.44), ("w4", 0.5, -12.0, 10.0, 0, 0, 2.2), ("w6", 0.0, -20.0, 12.0, 0, 0, 2.6), show="w2", hide="w6")],
     signs=[panel("ACHOO!", (1.2, 3.0, 7.0), show="w2", red=True, yaw=141)],
     shots=[cam((-5.2, -5.0, 4.6), (1.0, 1.4, 4.5), 42, on="tao", move="push", amount=0.1, kick="w2"),
            cam((4.0, -6.0, 8.0), (0.0, -38.0, 12.0), 48, at="w4", move="push", amount=0.16, punch="w4")],
     sfx=[["whoosh", "w2", 1.0], ["thud", "w2", 1.0], ["bodyfall", "w4", 0.8]])

beat("\"Now that's a very dirty mountain.\"", LIP, {"tao": LT},
     do=[face("tao", "confident"), D("tao", "say", "w0", until="w5+0.3"), D("tao", "pose", "w3", pose={"rarm.swing": 130, "rarm.raise": 36, "rarm.bend": 40})],
     props=lip_sky(1) + lip_broom() + [P("walking_mountain_dirty", (-3.0, -34.0, 13.0), scale=1.2)],
     shots=[cam((2.4, 11.4, 3.9), (0.8, 2.4, 4.6), 38, on="tao", move="push", amount=0.16),
            cam((0.0, 17.0, 3.0), (-1.0, -16.0, 9.0), 50, at="w4", on="tao", move="pull", amount=0.08)],
     sfx=[["sparkle", "w5", 0.6]])

beat("Ding! Level nine hundred ninety-nine.", LIP, {"tao": (1.6, 3.0, 16), "mei": (-2.2, 0.2, -10)},
     do=[face("tao", "shocked"), face("mei", "shocked"), D("tao", "pose", "w1", pose={"rarm.swing": 120, "torso.twist": -30}),
         D("tao", "pose", "w3", pose={"rarm.swing": 80, "torso.twist": 40}), D("mei", "shock", "w3")],
     props=[move("founder_broom", (0, 3.9, 2.4, 0.0, 0, 0, 2.3), ("w2-0.06", 3.9, 2.4, 0.0, 0, 0, 4.4),          # beside him, growing
                 ("w2", -19.0, -31.0, 3.0, 0, 0, 6.2), ("w2+0.45", -2.0, -31.0, 3.0, 0, 0, 6.6), ("w2+0.95", 17.0, -31.0, 3.0, 0, 0, 6.6), (5, 19.0, -31.0, 3.0, 0, 0, 6.6)),
            move("walking_mountain_dirty", (0, 0.0, -44.0, 14.0, 0, 0, 1.0), ("w2+0.4", 0.0, -44.0, 14.0, 0, 0, 1.0), ("w2+0.9", 9.0, -48.0, 17.0, 20, -18, 1.0), (3.0, 34.0, -62.0, 22.0, 60, -48, 0.95)),
            move("moon", (0, 9.0, -50.0, 31.0, 0, 0, 1.1), ("w2+0.5", 9.0, -50.0, 31.0, 0, 0, 1.1), (3.0, 34.0, -70.0, 38.0, 0, 0, 0.95)),
            move("dust_puff", ("w2+0.3", -8.0, -30.0, 6.0, 0, 0, 0.5), ("w2+0.9", 8.0, -30.0, 8.0, 0, 0, 2.0), (3.0, 16.0, -30.0, 8.0, 0, 0, 2.4), show="w2+0.3")],
     signs=[tag("TAO\nLevel 999", "tao", hide="w2"), panel("LEVEL 999", (1.6, 3.0, 8.4), show="w2", near=0.4)],
     shots=[cam((3.0, 15.0, 2.0), (1.8, 3.0, 5.6), 42, on="tao", move="push", amount=0.14, shout="w1"),
            cam((0.0, 10.0, 17.0), (0.0, -42.0, 14.0), 56, at="w2", move="pull", amount=0.08, kick="w2+0.45")],
     sfx=[["ding", "w0", 1.0], ["sparkle", "w1", 1.0], ["whoosh", "w2", 1.0], ["thud", "w2+0.45", 1.0]])

# ------------------------------------------------------------------ the Great Dustpan

PANEL_CAST = {"bo": (-3.6, 2.2, 14), "lin": (1.8, 2.6, -6), "pomp": (-1.0, -4.0, 6), "gahm": (4.8, -2.8, -24)}


def pan_stuff():
    return [P("kitchen_hall", (-7.5, -10.0, -0.6), yaw=20), P("walking_mountain_dirty", (9.0, -30.0, 9.0), scale=0.8, yaw=18),
            P("tea_table_set", (6.0, -6.0, 0.6), yaw=-30, scale=0.9), P("goose", (-4.6, 2.0, 0.4), yaw=40, scale=0.9)]


beat("All gone.", PAN, PANEL_CAST,
     do=[face("bo", "happy"), face("lin", "surprised"), face("pomp", "relieved"), face("gahm", "furious"),
         D("bo", "pop", "w0"), D("lin", "pop", "w0+0.12"), D("pomp", "pop", "w0+0.24"),
         D("gahm", "pop", "w1"), D("bo", "wave", "w1+0.3")],
     props=pan_stuff() + [move("dust_puff", ("w0", 0.0, -1.0, -0.5, 0, 0, 0.3), ("w1", 0.0, -2.0, 0.0, 0, 0, 1.6), (3.0, 0.0, -3.0, -3.0, 0, 0, 1.8))],
     shots=[cam((0.4, 19.0, 23.0), (0.0, -3.0, 2.0), 52, on=["bo", "lin", "pomp", "gahm"], move="pull", amount=0.14, kick="w0")],
     sfx=[["bodyfall", "w0", 1.0], ["thud", "w1", 0.8], ["boing", "w1", 0.5]])

beat("Also, the moon.", PAN, {"gahm": (2.2, 0.6, 0)},
     do=[face("gahm", "surprised"), D("gahm", "look", "w1", turn=20, nod=-22), D("gahm", "look", "w2+0.3", turn=-26, nod=-20)],
     props=pan_stuff()[:1] + [move("moon", (0, 12.0, -16.0, 30.0, 0, 0, 0.9), ("w1", 3.0, -18.0, 5.6, 0, 0, 0.9), ("w2", -2.0, -22.0, 11.0, 0, 0, 0.9), (3.0, -30.0, -90.0, 36.0, 0, 0, 0.55))],
     signs=[panel("BOING", (-2.6, -8.0, 7.6), show="w1")],
     shots=[cam((0.6, 16.0, 3.4), (0.0, -10.0, 8.4), 50, on="gahm", move="push", amount=0.1, punch="w1")],
     sfx=[["boing", "w1", 1.0], ["whoosh", "w2", 0.7]])

# ------------------------------------------------------------------ home, without a moon

RING = P("dust_ring", (-6.0, -62.0, 29.0), scale=1.15)

beat("Mei looked up.", DARK, {"mei": (-1.0, 3.0, 6)},
     do=[face("mei", "sad"), D("mei", "pose", "w0", pose={"rarm.swing": 46, "rarm.bend": 55}), D("mei", "look", "w1", nod=-30)],
     props=[RING, P("mooncake", (-0.25, 4.15, 2.55), scale=0.75)],
     shots=[cam((0.6, 10.0, 3.0), (-1.2, 3.0, 4.9), 34, on="mei", move="push", amount=0.1),
            cam((0.0, 14.0, 3.0), (-3.6, -40.0, 22.0), 46, at="w2", move="push", amount=0.14)],
     sfx=[["whoosh", "w0", 0.3]])

beat("\"Little brother.", DARK, {"mei": (-2.2, 0.6, -34), "tao": (1.4, 2.8, 34)},
     do=[face("mei", "annoyed"), face("tao", "nervous"), D("mei", "say", "w0", until="w1+0.4"), D("mei", "turn", "w0", yaw=-46)],
     props=[RING, P("founder_broom", (2.4, 1.0, 0.0), scale=2.0)],
     shots=[cam((0.2, 15.0, 5.0), (-0.3, 2.0, 4.1), 40, on=["mei", "tao"], move="push", amount=0.12)],
     sfx=[["thud", "w0", 0.3]])

beat("That was not dirt.\"", DARK, {"mei": (-2.2, 0.6, -40), "tao": (1.4, 2.8, 34)},
     do=[face("mei", "angry"), face("tao", "embarrassed"), D("mei", "say", "w0", until="w3+0.3"), D("mei", "point", "w1", xyz=[1.4, 2.8, 4.2]),
         D("tao", "look", "w2", turn=14, nod=6)],
     props=[RING, P("founder_broom", (2.4, 1.0, 0.0), scale=2.0)],
     shots=[CLOSE(-2.2, 0.6, on="mei", move="push", amount=0.12),
            MED(1.0, 2.8, at="w2", on="tao", move="push", amount=0.14, roll=-8)],
     sfx=[["ui_pop", "w3", 0.4]])

beat("\"I wished on that moon for you.\"", DARK, {"mei": (-0.8, 3.0, 4)},
     do=[face("mei", "sad"), D("mei", "say", "w0", until="w6+0.3"), D("mei", "look", "w4", nod=14)],
     props=[RING, P("moon", (-1.9, 3.4, 5.85), scale=0.13, name="memory_moon", show="w3", hide="w6")],
     fx=[dict(kind="motes", at="w3", on="mei", mode="rise", n=18, dur=1.6, color="#cfe0ff")],
     shots=[cam((0.3, 10.8, 6.2), (-1.1, 3.0, 4.6), 32, on="mei", move="push", amount=0.16),
            CLOSE(-0.8, 3.0, at="w4", on="mei", move="push", amount=0.14)],
     sfx=[["sparkle", "w3", 0.4]])

beat("Ding! New quest:", DARK, {"tao": (1.2, 2.8, 8), "mei": (-2.0, 0.0, -20)},
     do=[face("tao", "surprised"), face("mei", "annoyed"), D("tao", "look", "w1", nod=-22), D("mei", "pose", "w0", pose="arms_crossed")],
     props=[P("dust_ring", (-6.0, -62.0, 38.0), scale=1.15), P("founder_broom", (2.7, 2.2, 0.0), scale=2.0)],
     signs=[panel("NEW QUEST", (-1.6, -22.0, 15.0), show="w1", hud=False, size=1.9)],
     shots=[cam((1.0, 18.0, 1.4), (-0.4, -4.0, 8.0), 52, on=["tao", "mei"], move="push", amount=0.1)],
     sfx=[["ding", "w0", 1.0]])

beat("find the moon.", DARK, {"tao": (0.6, 2.8, 0), "mei": (-2.1, 0.0, -34)},
     do=[face("tao", "curious"), face("mei", "suspicious"), D("tao", "pose", "w1", pose={"head.nod": -22, "torso.pitch": -10}),
         face("tao", "scared", "w1"), face("mei", "shocked", "w2"), D("mei", "shock", "w2")],
     props=[P("dust_ring", (-6.0, -62.0, 36.0), scale=1.15), P("founder_broom", (3.6, 1.2, 0.0), scale=2.0),
            move("blossom", (0, 2.4, 4.0, 7.6, 0, 0, 0.55), ("w1", 2.3, 3.2, 7.0, 140, 30, 0.55), ("w2", 2.6, 2.8, 6.2, 0, 0, 0.55))],
     signs=[panel("FIND THE\nMOON", (-1.6, -22.0, 14.0), hud=False, size=1.5)],
     shots=[cam((0.2, 15.0, 3.4), (-0.6, 2.6, 5.0), 40, on=["tao", "mei"], move="push", amount=0.1)],
     sfx=[["whoosh", "w2", 0.6]])

# ------------------------------------------------------------------ write

for _b in BEATS:
    place_panels(_b)

PLAN = dict(cast={"tao": "s08:tao", "mei": "s08:mei", "bo": "s08:bo", "lin": "s08:lin", "pomp": "s08:pomp",
                  "gahm": "s08:gahm", "cook": "s07:momo"},          # the cook borrows a character from the anime look
            belly=False, beats=BEATS)

if __name__ == "__main__":
    words = " ".join(b["text"] for b in BEATS).split()
    script = open(os.path.join(HERE, "script.txt"), encoding="utf-8").read().split()
    assert words == script, next((i, w, s) for i, (w, s) in enumerate(zip(words + ["<end>"] * 9, script)) if w != s)
    with open(os.path.join(HERE, "plan.json"), "w", encoding="utf-8") as f:
        json.dump(PLAN, f, indent=1)
    print("plan.json: %d beats, %d camera cuts" % (len(BEATS), sum(len(b["shots"]) for b in BEATS)))
