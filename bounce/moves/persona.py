"""Character-specific performance for Style 02 cast (identity record "performance" block).

Profiles: "eager" (Kai: forward weight, quick, asymmetric, big), "watchful" (Nora: late, guarded, head first),
"strict" (Vance: upright, slow, small and precise). The rig is rigid R6: shoulders, hips, torso and head only.

    attach(actor, record, duration)   lag, stance and idle rhythm (call once per actor)
    walk_gait(actor, gait)            the gait this character uses for a plan "walk"/"run"
    react(actor, t, scene)            their own version of a shock
    freeze(actor, t, scene)           held fear pose
    cheer(actor, t, scene)            their own version of a win
    write(actor, t, t_end, scene)     chalk strokes at the board (caller turns the actor to face it)
"""
import math
import random

import act as A
import walk as W

F = 1 / 30.0

# gaits derived from the measured "walk"/"run"; only the values that carry personality change
W.P["gaits"].update(
    s02_eager=dict(W.P["gaits"]["run"], lean=17.0, bob=0.12, arm=40.0),
    s02_eager_walk=dict(W.P["gaits"]["walk"], step=4 / 24.0, amp=34.0, lean=11.0, bob=0.06, arm=38.0),
    s02_watchful=dict(W.P["gaits"]["walk"], step=6 * 1 / 24.0, amp=22.0, lean=3.0, bob=0.015, arm=12.0, arm_raise=2.0,
                      head_nod=3.0, head_bob=1.0, roll=-1.5, stop_extra=3.0),
    s02_strict=dict(W.P["gaits"]["walk"], step=7 * 1 / 24.0, amp=27.0, lean=-1.0, bob=0.012, pitch_bob=0.3, arm=9.0,
                    arm_raise=3.0, head_nod=-6.0, head_bob=0.4, roll=-1.0, accel=2 * F, decel=3 * F, stop_extra=1.0),
)
GAIT = {"eager": {"walk": "s02_eager_walk", "run": "s02_eager"},
        "watchful": {"walk": "s02_watchful"},
        "strict": {"walk": "s02_strict"}}


STERN = {"arms.swing": (-20, -20), "arms.twist": (-14, -14), "arms.raise": (3, 3), "head.nod": -9,
         "torso.pitch": -4, "lleg.swing": -4, "rleg.swing": -4}


def profile(actor):
    return getattr(actor, "persona", None)


def walk_gait(actor, gait):
    return GAIT.get(profile(actor), {}).get(gait, gait)


def attach(actor, record, duration):
    perf = record["performance"]
    actor.persona = perf["profile"]
    actor.reaction_delay = perf["reaction_delay_s"]
    actor.lag.update(perf["lag"])
    stance = dict(perf["stance"])
    idle = perf["idle"]
    rng = random.Random(perf["blink_seed"] * 7 + int(duration * 10))
    glances, t = [], rng.uniform(0.6, 1.4)
    while t < duration:
        glances.append((t, rng.uniform(0.7, 1.3), rng.choice((-1, 1)) * idle["glance_deg"] * rng.uniform(0.6, 1.0)))
        t += rng.uniform(1.8, 3.4)
    phase = rng.uniform(0, 6.28)

    def layer(_, tt):
        s = math.sin(tt * 2 * math.pi / idle["period_s"] + phase)
        out = dict(stance)
        lean = stance.get("torso.pitch", 0.0)
        if lean:                                   # keep the soles down under the constant lean
            out["lleg.swing"] = out["rleg.swing"] = lean
        out["head.nod"] = out.get("head.nod", 0.0) + 0.5 * idle["bob_deg"] * s
        out["larm.raise"] = idle["bob_deg"] * (0.6 + 0.4 * s)
        out["rarm.raise"] = idle["bob_deg"] * (0.6 - 0.4 * s)
        for g0, length, deg in glances:
            u = (tt - g0) / length
            if 0 < u < 1:
                out["head.turn"] = deg * min(1.0, 4 * u, 4 * (1 - u))
        return out

    actor.layer(layer)


def _step_back(actor, t, dist, dur):
    yaw = math.radians(actor.value("root.yaw", t))
    x, y = actor.value("root.x", t), actor.value("root.y", t)
    actor.move(t, dur, {"root.x": x + math.sin(yaw) * dist, "root.y": y - math.cos(yaw) * dist}, ease="out")


def react(actor, t, scene=None, face=None):
    """The same surprise, three different people."""
    p = profile(actor)
    t0 = t + getattr(actor, "reaction_delay", 0.0)
    if p == "watchful":
        actor.face(t, face or "surprised")                       # the face moves first, the body follows
        actor.move(t + 2 * F, 4 * F, {"head.turn": 14, "head.tilt": 6}, ease="out")
        A.pose(actor, t0, {"arms.swing": (46, 58), "arms.twist": (34, 28), "head.tilt": 14, "head.nod": -4,
                           "torso.pitch": -7, "torso.roll": 5, "lleg.swing": -7, "rleg.swing": -7}, dur=5 * F)
        _step_back(actor, t0, 0.55, 7 * F)
    elif p == "strict":
        actor.face(t0, face or "suspicious")
        actor.move(t0, 10 * F, {"head.nod": -12, "torso.pitch": -6, "lleg.swing": -6, "rleg.swing": -6,
                                "larm.raise": 6, "rarm.raise": 6, "head.turn": -8}, ease="smooth")
    else:
        actor.face(t0, face or "shocked")
        actor.move(t0 - 2 * F, 2 * F, {"torso.pitch": 11, "head.nod": 14, "root.z": -0.22,
                                       "lleg.swing": 11, "rleg.swing": 11}, ease="out")
        A.pose(actor, t0, {"rarm.swing": 158, "rarm.raise": -34, "larm.swing": 46, "larm.raise": 62,
                           "torso.pitch": -13, "torso.twist": 9, "head.nod": -9, "lleg.swing": 3, "rleg.swing": -28})
        actor.move(t0, 3 * F, {"root.z": 0.0}, ease="out")
        _step_back(actor, t0, 0.8, 5 * F)
    return t0 + 10 * F


def freeze(actor, t, scene=None, face=None):
    p = profile(actor)
    if face:
        actor.face(t, face)
    if p == "watchful":                         # small and closed: hands by the chin, knees together
        A.pose(actor, t, {"arms.swing": (70, 62), "arms.twist": (48, 44), "head.nod": 12, "head.tilt": 11,
                          "torso.pitch": 9, "torso.twist": 8, "lleg.swing": 9, "rleg.swing": 9,
                          "lleg.raise": -2, "rleg.raise": -2}, dur=6 * F)
    elif p == "strict":                         # hands behind the back, chin up (crossed rigid arms read as blocks)
        A.pose(actor, t, STERN, dur=9 * F)
    else:                                       # big and open: grabbing the head, leaning away
        A.pose(actor, t, {"larm.swing": 172, "larm.raise": 12, "rarm.swing": 160, "rarm.raise": 4,
                          "torso.pitch": -9, "torso.roll": -5, "head.tilt": -9, "head.nod": -6,
                          "lleg.swing": -9, "rleg.swing": -9, "lleg.raise": 6, "rleg.raise": 6})


def cheer(actor, t, scene=None, face=None):
    p = profile(actor)
    if face:
        actor.face(t, face)
    if p == "watchful":                         # contained: two small fists, a tilt, a little bounce
        A.pose(actor, t, {"arms.swing": (96, 96), "arms.twist": (-12, -12), "arms.raise": (22, 22),
                          "head.tilt": -10, "head.nod": -6, "torso.roll": -4}, dur=4 * F)
        hops, height = (0.0, 0.34), 0.22
    elif p == "strict":
        A.nod(actor, t)
        return
    else:                                       # whole body: V arms, big hops
        A.pose(actor, t, "both_arms_up")
        hops, height = (0.0, 0.42, 0.84), 0.75
    for h in hops:
        t0 = t + 2 * F + h
        actor.move(t0, 4 * F, {"root.z": height}, ease="out")
        actor.move(t0 + 5 * F, 4 * F, {"root.z": 0.0}, ease="in")


def point_once(actor, t, at_xy=None, scene=None, face=None, *, at_xyz=None, target_height=None, side=None):
    """Compact precise point (strict) or a long eager one."""
    strict = profile(actor) == "strict"
    return A.point(actor, t, at_xy=at_xy, at_xyz=at_xyz, target_height=target_height, side=side,
                   controlled=strict, hold=12 * F if strict else 1., face=face, scene=scene)


def write(actor, t, t_end, scene=None):
    """Right arm up to the board with short chalk strokes and the body leaning into the work."""
    actor.move(t, 5 * F, {"rarm.swing": 126, "rarm.twist": 10, "rarm.raise": -4, "larm.swing": -8, "larm.raise": 9,
                          "torso.pitch": 6, "lleg.swing": 6, "rleg.swing": -2, "head.nod": -6, "head.turn": 6},
               ease="out")
    tt, k = t + 5 * F, 0
    while tt + 4 * F < t_end:                   # uneven strokes drifting along the line
        actor.move(tt, 3 * F, {"rarm.swing": 134 if k % 2 == 0 else 119, "rarm.twist": 20 - (k % 5) * 5,
                               "head.turn": 8 - (k % 5) * 2}, ease="smooth")
        tt += (3 if k % 3 else 5) * F
        k += 1
    actor.move(t_end, 4 * F, {"rarm.swing": 70, "rarm.twist": 0, "larm.swing": 0, "torso.pitch": 0,
                              "lleg.swing": 0, "rleg.swing": 0, "head.nod": 0, "head.turn": 0}, ease="smooth")
