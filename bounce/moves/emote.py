"""Emotional performances (Phase 3B): face, posture, head, gaze, breathing, hands and timing as one reusable unit.

    perform(a, t, "shy", dur=2.0, intensity=1.0, toward=None)   -> end time
    sequence(a, t, [("surprise", 0.8), ("happy", 1.6)])           transitions inside one shot

Each performance keys channels through the actor's springs (so arrivals overshoot and settle), swaps the face at the
right beat (the face leads the body by a few frames, as people do), adds a breathing/tremble layer when the feeling
has one, and uses contact constraints for self-touch on R6-10joint bodies (a hand to the chest, to the face, to the
back of the neck). On block bodies without elbows the same feelings play without the self-touch.

Feelings: shy, happy, surprise, nervous, sad, cry, jealous, confused, fear, heartbreak, relief, affection.
Works in any genre: nothing here is romance-specific except the names a script uses.
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "core"))
import contact as C  # noqa: E402

# posture: channel offsets at full intensity; face: (expression, intensity); onset s; breath (period s, depth deg);
# tremble (deg at ~9 Hz); gaze: head turn/nod drift; touch: (limb, part, local point) self-contact
FEELINGS = {
    "shy": dict(face=("shy", 0.6), onset=0.45, posture={"head.nod": 12, "head.tilt": 8, "head.turn": -10,
                "torso.pitch": 3, "arms.raise": -4, "arms.swing": 14, "arms.twist": 20},
                touch=("Right Arm", "Torso", (0.12, 0.62, 0.62)), breath=(2.4, 1.0)),      # a hand drawn up to the collar
    "happy": dict(face=("happy", 0.8), onset=0.25, posture={"torso.pitch": -3, "head.nod": -5, "head.tilt": 4,
                  "arms.raise": 8}, bounce=0.06, breath=(2.0, 1.2)),
    "surprise": dict(face=("surprised", 0.9), onset=0.12, posture={"torso.pitch": -8, "head.nod": -8,
                     "arms.swing": 28, "arms.raise": 10, "larm.bend": 40, "rarm.bend": 40}, step_back=0.35,
                     ease="pop"),
    "nervous": dict(face=("nervous", 0.6), onset=0.3, posture={"torso.pitch": 4, "head.nod": 6, "arms.swing": 30,
                    "arms.twist": 30, "larm.bend": 55, "rarm.bend": 55}, fidget=(0.45, 6.0), breath=(1.3, 1.6),
                    gaze_dart=10.0),
    "sad": dict(face=("sad", 0.6), onset=0.8, posture={"torso.pitch": 9, "head.nod": 18, "torso.roll": 2,
                "arms.raise": -3}, breath=(3.2, 1.4), ease="heavy"),
    "cry": dict(face=("sad", 1.0), onset=0.6, posture={"torso.pitch": 12, "head.nod": 20, "arms.swing": 40,
                "larm.bend": 85, "rarm.bend": 85, "arms.raise": -6}, touch=("Right Arm", "Head", (0.25, 0.75, -0.05)),
                touch2=("Left Arm", "Head", (-0.25, 0.75, -0.05)), sob=(0.55, 3.5), ease="heavy"),
    "jealous": dict(face=("jealous", 0.7), onset=0.35, posture={"head.turn": 18, "head.nod": 4, "torso.twist": -8,
                    "larm.fold": 70, "rarm.fold": 70, "larm.bend": 80, "rarm.bend": 80}, look_away=True),
    "confused": dict(face=("confused", 0.7), onset=0.3, posture={"head.tilt": 14, "head.nod": 3, "torso.roll": 3},
                     touch=("Right Arm", "Head", (0.18, 0.62, -0.55))),
    "fear": dict(face=("scared", 0.8), onset=0.15, posture={"torso.pitch": 8, "head.nod": 8, "arms.swing": 35,
                 "arms.twist": 25, "larm.bend": 70, "rarm.bend": 70, "legs.bend": 12}, tremble=1.3, step_back=0.5,
                 breath=(0.9, 1.8), ease="pop"),
    "heartbreak": dict(face=("heartbroken", 0.8), onset=0.9, posture={"torso.pitch": 10, "head.nod": 16,
                       "head.tilt": -5}, touch=("Right Arm", "Torso", (0.25, 0.62, 0.45)), breath=(3.6, 1.6),
                       sob=(0.9, 1.2), ease="heavy"),
    "relief": dict(face=("relieved", 0.8), onset=0.6, posture={"torso.pitch": -2, "head.nod": -10,
                   "arms.raise": -5}, exhale=True, breath=(3.0, 2.2)),
    "affection": dict(face=("affectionate", 0.7), onset=0.5, posture={"head.tilt": 10, "head.nod": 4,
                      "torso.pitch": 3}, lean_in=0.15, breath=(2.8, 1.0)),
}
ALIASES = {"shyness": "shy", "happiness": "happy", "joy": "happy", "surprised": "surprise", "nervousness": "nervous",
           "sadness": "sad", "crying": "cry", "jealousy": "jealous", "confusion": "confused", "scared": "fear",
           "heartbroken": "heartbreak", "relieved": "relief", "affectionate": "affection", "love": "affection"}


def feeling(name):
    name = ALIASES.get(name, name)
    if name not in FEELINGS:
        raise ValueError("unknown feeling %r (have: %s)" % (name, ", ".join(sorted(FEELINGS))))
    return name, FEELINGS[name]


def _scaled(pose, k):
    return {c: v * k for c, v in pose.items()}


def _neutral(pose):
    return {c: 0.0 for c in pose}


def perform(a, t, name, dur=2.0, intensity=1.0, toward=None, release=True, profile=None):
    """Play feeling `name` from t for `dur` seconds (onset included). toward: another actor, for affection's lean
    and jealousy's look away. release=False leaves the posture for the next feeling to take over (sequence)."""
    name, f = feeling(name)
    k = max(0.0, min(1.5, intensity))
    tempo = getattr(profile, "tempo", None) or getattr(a, "tempo", 1.0)
    onset = f["onset"] * tempo
    expr, ei = f["face"]
    a.face(max(0.0, t - 0.06), "%s@%.2f" % (expr, min(1.0, ei * (0.6 + 0.4 * k))))   # the face leads the body
    a.move(t, onset, _scaled(f["posture"], k), ease=f.get("ease", "smooth"))
    end = t + dur
    if f.get("step_back"):
        yaw = math.radians(a.value("root.yaw", t))
        x, y = a.value("root.x", t), a.value("root.y", t)
        d = f["step_back"] * k
        a.move(t, onset * 1.6, {"root.x": x + math.sin(yaw) * d, "root.y": y - math.cos(yaw) * d}, ease="out")
    if f.get("lean_in") and toward is not None:
        ax, ay = a.value("root.x", t), a.value("root.y", t)
        bx, by = toward.value("root.x", t), toward.value("root.y", t)
        dd = max(1e-6, math.hypot(bx - ax, by - ay))
        s = f["lean_in"] * k
        a.move(t, onset * 2, {"root.x": ax + (bx - ax) / dd * s, "root.y": ay + (by - ay) / dd * s}, ease="smooth")
    if a.jointed:
        for key in ("touch", "touch2"):
            if f.get(key):
                limb, part, local = f[key]
                a.contacts.append(C.Contact(limb, C.body_point(a, part, local), t + onset * 0.3, end, onset * 0.8,
                                            0.4, reg=0.03, name="%s %s" % (name, limb)))
    _layers(a, t, end, f, k)
    if release:
        a.move(end, 0.5 * tempo, _neutral(f["posture"]), ease="smooth")
    a.event(t, "feeling", feeling=name)
    return end


def _layers(a, t0, t1, f, k):
    breath, sob, tremble = f.get("breath"), f.get("sob"), f.get("tremble")
    bounce, fidget, dart = f.get("bounce"), f.get("fidget"), f.get("gaze_dart")
    exhale = f.get("exhale")
    seed = (sum(map(ord, a.name)) % 97) / 97.0 * 6.283

    def env(t):
        return C.smoothstep((t - t0) / 0.3) * C.smoothstep((t1 - t) / 0.3)

    @a.layer
    def _feel(actor, t):
        w = env(t) * k
        if w <= 0:
            return {}
        out = {}
        if breath:
            per, depth = breath
            s = math.sin(2 * math.pi * (t - t0) / per + seed)
            out["torso.pitch"] = -0.6 * depth * w * s
            out["arms.raise"] = 0.5 * depth * w * (0.5 + 0.5 * s)
            out["head.nod"] = 0.3 * depth * w * s
        if exhale and t - t0 < 1.4:
            u = (t - t0) / 1.4
            out["torso.pitch"] = out.get("torso.pitch", 0.0) + w * 4.0 * math.sin(math.pi * u) * (1 if u > .35 else -1)
        if sob:
            per, deg = sob
            s = max(0.0, math.sin(2 * math.pi * (t - t0) / per + seed)) ** 3
            out["torso.pitch"] = out.get("torso.pitch", 0.0) + deg * w * s
            out["head.nod"] = out.get("head.nod", 0.0) + deg * 0.8 * w * s
        if tremble:
            out["torso.roll"] = tremble * w * math.sin(2 * math.pi * 9.0 * t + seed)
            out["head.tilt"] = tremble * 0.7 * w * math.sin(2 * math.pi * 7.3 * t)
        if bounce:
            out["root.z"] = bounce * w * abs(math.sin(2 * math.pi * (t - t0) / 0.8))
        if fidget:
            per, deg = fidget
            out["larm.twist"] = deg * w * math.sin(2 * math.pi * (t - t0) / per)
            out["rarm.twist"] = -deg * w * math.sin(2 * math.pi * (t - t0) / per + 0.7)
        if dart:
            step = int((t - t0) / 0.7)
            r = math.sin(step * 12.9898 + seed) * 43758.5453
            out["head.turn"] = dart * w * (2 * (r - math.floor(r)) - 1)
        return out


def sequence(a, t, beats, intensity=1.0, toward=None):
    """[(feeling, seconds), ...] played back to back inside one shot; each hands over to the next without a
    return to neutral in between. -> end time"""
    for i, (name, dur) in enumerate(beats):
        last = i == len(beats) - 1
        prev = FEELINGS[feeling(beats[i - 1][0])[0]] if i else None
        if prev:                                       # what the last feeling posed and this one does not: let go
            gone = {c: 0.0 for c in prev["posture"] if c not in FEELINGS[feeling(name)[0]]["posture"]}
            if gone:
                a.move(t, 0.5, gone, ease="smooth")
        t = perform(a, t, name, dur, intensity, toward=toward, release=last)
    return t
