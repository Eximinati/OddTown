"""Eye contact for Style 02 faces (Phase 3B): the painted pupils look toward another actor as the camera sees it.

A face texture can only look left, right, up, down or ahead on the picture, so the direction depends on the shot:
for every camera interval (S.cam and each S.cut) the partner's head is projected onto the camera's right and up
axes and the pupils take the nearest of the five directions. Keys are added only where the direction changes, so
blinks and feelings stay untouched.

    gaze.eye_contact(S, a, b, t0, t1)            a looks at b from t0 to t1 (both ways: call it again for b)
    gaze.look(a, t, "down")                      a single glance (any of the five directions)
"""
import math

DIRS = ("center", "left", "right", "up", "down")


def camera_at(S, t):
    cam = S.cam
    for tc, c in S.cuts:
        if tc <= t:
            cam = c
    return cam


def _boundaries(S, t0, t1, step):
    ts = {t0}
    for tc, _ in S.cuts:
        if t0 < tc < t1:
            ts.add(tc)
    t = t0
    while t < t1:
        ts.add(round(t, 3))
        t += step
    return sorted(ts)


def direction(S, a, b, t, dead=0.18):
    """Picture direction from a's head toward b's head at time t, in the camera that is live at t."""
    cam = camera_at(S, t).sample(t)
    pos, tgt = cam["pos"], cam["target"]
    fx, fy, fz = (tgt[i] - pos[i] for i in range(3))
    n = math.sqrt(fx * fx + fy * fy) or 1.0
    rx, ry = fy / n, -fx / n                         # camera right on the ground plane
    ax, ay = a.value("root.x", t), a.value("root.y", t)
    bx, by = b.value("root.x", t), b.value("root.y", t)
    dz = (b.value("root.z", t) + 4.5 * getattr(b, "body_scale", 1.0)) - (a.value("root.z", t) + 4.5 *
                                                                          getattr(a, "body_scale", 1.0))
    dx, dy = bx - ax, by - ay
    d = math.hypot(dx, dy) or 1.0
    side = (dx * rx + dy * ry) / d
    if abs(dz) > 0.6 * d and abs(dz) > 1.0:
        return "up" if dz > 0 else "down"
    if abs(side) < dead:
        return "center"
    return "right" if side > 0 else "left"


def eye_contact(S, a, b, t0, t1, step=0.25):
    last = None
    for t in _boundaries(S, t0, t1, step):
        d = direction(S, a, b, t)
        if d != last:
            a.gaze_keys.append((t, d))
            last = d
    a.gaze_keys.append((t1, "center"))
    a.gaze_keys.sort(key=lambda k: k[0])


def look(a, t, d, dur=None):
    assert d in DIRS, d
    a.gaze_keys.append((t, d))
    if dur:
        a.gaze_keys.append((t + dur, "center"))
    a.gaze_keys.sort(key=lambda k: k[0])
