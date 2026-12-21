"""The alive layer (Phase 3B): characters never stand like statues between lines.

    attach(a, t0=0.0, t1=1e9, amount=1.0, listen_to=None)

Adds, per actor and with its own random phases (no two characters breathe or shift in step):
    breathing        a slow chest rise (torso pitch, shoulders) at the identity record's idle period
    weight shifts    every few seconds the weight moves to one leg (hip roll, a slight knee on the free leg) and back
    gaze             small glances and returns; with listen_to, the eyes and head stay on the speaker and nod when
                     that actor speaks (anim Actor.speech intervals)
    head tilts       occasional small tilts
    hands            a tiny finger-tap / wrist turn now and then
Builds on persona.attach (stance, lag, the record's idle bob): use either or both.

Never fights a contact: on a limb held by a contact constraint the solver owns the angles, and the layer's small
offsets only move the animated pose the solver starts from; feet stay planted because weight shifts keep the
standing leg straight and the ground contact (root.ground) holds the lowest point on the floor.
"""
import math
import random

F = 1 / 24.0


def attach(a, t0=0.0, t1=1e9, amount=1.0, listen_to=None, seed=None, period=None):
    rec_seed = seed if seed is not None else sum(map(ord, a.name)) * 31
    rng = random.Random(rec_seed)
    breath = period or rng.uniform(3.1, 4.2)
    ph = rng.uniform(0, 6.283)
    shifts, t = [], t0 + rng.uniform(0.8, 2.5)
    while t < min(t1, t0 + 600):
        shifts.append((t, rng.uniform(0.9, 1.4), rng.choice((-1, 1)) * rng.uniform(0.6, 1.0)))
        t += rng.uniform(3.5, 7.0)
    glances, t = [], t0 + rng.uniform(0.5, 1.8)
    while t < min(t1, t0 + 600):
        glances.append((t, rng.uniform(0.5, 1.1), rng.uniform(-9, 9), rng.uniform(-4, 3)))
        t += rng.uniform(1.6, 3.8)
    tilts, t = [], t0 + rng.uniform(1.0, 3.0)
    while t < min(t1, t0 + 600):
        tilts.append((t, rng.uniform(1.2, 2.0), rng.uniform(-6, 6)))
        t += rng.uniform(4.0, 8.0)
    taps, t = [], t0 + rng.uniform(1.0, 4.0)
    while t < min(t1, t0 + 600):
        taps.append((t, rng.choice(("larm", "rarm"))))
        t += rng.uniform(3.0, 6.0)

    def bump(u):
        return math.sin(math.pi * max(0.0, min(1.0, u))) ** 2

    @a.layer
    def _alive(actor, t):
        if t < t0 or t > t1:
            return {}
        w = amount * min(1.0, (t - t0) / 0.5, (t1 - t) / 0.5)
        if w <= 0:
            return {}
        s = math.sin(2 * math.pi * t / breath + ph)
        out = {"torso.pitch": -0.9 * w * s, "head.nod": 0.5 * w * s, "arms.raise": 0.9 * w * (0.5 + 0.5 * s),
               # relaxed arms: soft elbows and hands a little forward, never the stiff straight-down block stance
               "larm.bend": 14.0 * w, "rarm.bend": 12.0 * w, "arms.swing": 4.0 * w}
        for g0, dur, side in shifts:                   # weight onto one leg, the other knee softens
            u = (t - g0) / dur
            if -0.2 < u < 3.2:
                k = min(1.0, max(0.0, u)) if u < 2.0 else max(0.0, 1 - (u - 2.0) / 1.2)
                k = k * k * (3 - 2 * k) * w
                out["torso.roll"] = out.get("torso.roll", 0.0) + 2.6 * side * k
                out["lleg.raise" if side > 0 else "rleg.raise"] = 1.5 * k
                out["rleg.bend" if side > 0 else "lleg.bend"] = 9.0 * k
                out["head.tilt"] = out.get("head.tilt", 0.0) - 1.2 * side * k
        if listen_to is not None and _speaking(listen_to, t):
            out["head.nod"] = out.get("head.nod", 0.0) + 2.5 * w * max(0.0, math.sin(2 * math.pi * t / 1.7))
        else:
            for g0, dur, turn, nod in glances:
                u = (t - g0) / dur
                if 0 < u < 2.2:
                    k = bump(u / 2.2) * w
                    out["head.turn"] = out.get("head.turn", 0.0) + turn * k
                    out["head.nod"] = out.get("head.nod", 0.0) + nod * k
        for g0, dur, deg in tilts:
            u = (t - g0) / dur
            if 0 < u < 1:
                out["head.tilt"] = out.get("head.tilt", 0.0) + deg * bump(u) * w
        for g0, g in taps:
            u = (t - g0) / 0.5
            if 0 < u < 1:
                out[g + ".twist"] = out.get(g + ".twist", 0.0) + 7.0 * math.sin(2 * math.pi * u) * w
        return out
    return a


def _speaking(other, t):
    return any(t0 <= t <= t1 for t0, t1 in getattr(other, "speech", []))
