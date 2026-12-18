"""Body acting for story actions a feeling pose cannot show: stuck shoes, being dragged, pulling, trimming, counting.

plan.json "do" verbs (plan_story.py): struggle, dragged, pull, trim, push_lamp {"until"}; count {"points": [[x,y],..], "until"}.
dragged and pull take "to": [x, y] and "dur": the whole body slides there with the heels dug in.
"""
import act as A

ZERO = {"lleg.swing": 0, "rleg.swing": 0, "larm.swing": 0, "rarm.swing": 0, "torso.pitch": 0, "torso.twist": 0, "head.nod": 0}

CYCLES = {   # (seconds per pose, poses)
    "struggle": (0.34, [{"lleg.swing": 26, "torso.pitch": -22, "larm.swing": 140, "rarm.swing": 130, "head.nod": -12},
                        {"lleg.swing": 0, "torso.pitch": 30, "larm.swing": 55, "rarm.swing": 55, "head.nod": 26},
                        {"rleg.swing": 26, "torso.twist": 30, "torso.pitch": -10, "larm.swing": -40, "rarm.swing": 110},
                        {"rleg.swing": 0, "torso.twist": -30, "torso.pitch": 20, "larm.swing": 110, "rarm.swing": -40}]),
    "dragged": (0.26, [{"lleg.swing": 42, "rleg.swing": 8, "torso.pitch": -24, "larm.swing": 100, "rarm.swing": 78, "head.nod": 10},
                       {"lleg.swing": 8, "rleg.swing": 42, "torso.pitch": -16, "larm.swing": 76, "rarm.swing": 102, "head.nod": -8}]),
    "pull": (0.42, [{"lleg.swing": 34, "rleg.swing": -18, "torso.pitch": -28, "larm.swing": 94, "rarm.swing": 94, "head.nod": 14},
                    {"lleg.swing": 24, "rleg.swing": -28, "torso.pitch": -12, "larm.swing": 72, "rarm.swing": 72, "head.nod": 4}]),
    "trim": (0.32, [{"rarm.swing": 172, "larm.swing": 120, "head.nod": -24, "torso.pitch": -8},
                    {"rarm.swing": 146, "larm.swing": 138, "head.nod": -16, "torso.pitch": 0}]),
    "push_lamp": (0.55, [{"rarm.swing": 162, "larm.swing": 150, "torso.pitch": -14, "head.nod": -18},
                         {"rarm.swing": 70, "larm.swing": 60, "torso.pitch": 18, "head.nod": -6}]),
}


def cycle(a, t, end, name):
    period, poses = CYCLES[name]
    i = 0
    while t < end - 0.1:
        a.move(t, period * 0.7, dict(ZERO, **poses[i % len(poses)]))
        t += period
        i += 1
    a.move(t, 0.2, ZERO)


def travel(a, t, to, dur, name, scene):
    x, y = a.value("root.x", t), a.value("root.y", t)
    a.move(t, dur, {"root.x": to[0], "root.y": to[1]}, ease="linear")
    cycle(a, t, t + dur, name)
    for i in range(int(dur / 0.3)):                      # dust at the heels
        k = (i * 0.3) / dur
        scene.effect(t + i * 0.3, "dust", pos=(x + (to[0] - x) * k, y + (to[1] - y) * k, 0.0), n=5, spread=1.3, size=0.45)


def count(a, t, end, points, scene):
    """One jab of the arm and a turn of the head at each thing counted, without turning the back to the lens."""
    step = (end - t) / max(1, len(points))
    x = a.value("root.x", t)
    for i, p in enumerate(points):
        side = max(-1.0, min(1.0, (p[0] - x) / 4.0))            # +1 = picture left
        a.move(t + i * step, step * 0.45, dict(ZERO, **{"rarm.swing": 130, "torso.twist": 14 * side, "head.nod": -10}))
        a.move(t + i * step + step * 0.6, step * 0.35, dict(ZERO, **{"rarm.swing": 95, "head.nod": 6}))
    a.move(end, 0.2, ZERO)
