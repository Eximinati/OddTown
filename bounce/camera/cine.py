"""Cinematic shot library and composition analysis (Phase 1B). Sits on top of shots.py; adds no second camera engine.

Plan.json shots can say what the shot is FOR instead of giving numbers:

    {"at": "w4", "type": "medium_close", "on": "nora", "look": "kai"}             # reaction-like framing
    {"at": 0,    "type": "establishing", "on": ["kai", "nora", "prop:word"]}
    {"at": "w9", "type": "insert", "on": "prop:pizza"}
    {"at": "w9", "type": "medium", "on": "kai", "az": -25, "world_az": true, "fov": 30}   # any number overrides

TYPES (purpose in `TYPES[name]["purpose"]`): establishing, wide, medium, medium_close, close, extreme_close, two_shot,
reaction, insert, reveal, low_angle, high_angle, tracking, push_in, pull_back, object. `ots` and `pov` are built by
`build()` (over-the-shoulder via shots.ots; point of view from the eyes of `on`... `look`).

`expand(shot_dict)` -> the keyword arguments for shots.shot. `choose(...)` tries camera angles around the asked one and keeps
the best by `analyse()`, which looks at SEVERAL moments of the shot (start, middle, end), not just the first frame:
  CEILING   too much ceiling (> 22 % of the frame) or EMPTY floor / bare wall (camera inside the room only)
  OCCLUDED  furniture, props or another actor hides the head/chest of a subject (unless the shot says "occlusion": true)
  TEXT      a focus target (board words, named prop) is cut by the frame edge or covered by an actor
  EDGE      the subject's head or body is cut by the frame edge, or the subject is tiny
  CAPTION   a face or focus target sits where BOTH caption bands (low and high) would cover it
Numbers are measured from the actual cameras and posed bodies, so they assist judgement; they do not replace looking.
Caption band positions come from the design tokens (docs/subphase_1_1b/tokens.json studio.caption.portrait_insets).
"""
import json
import math
import os
import sys

_B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(_B, "core"), os.path.dirname(os.path.abspath(__file__))]
import shots as C  # noqa: E402
import setinfo  # noqa: E402

ASPECT = 9 / 16.0
# Framing is by projected body span (head top -> lowest point) / frame height; heads sit higher than the old 34 %.
TYPES = {
    "establishing": dict(purpose="where are we, who is in the room", size=0.22, group=True, el=13, fov=50, move="pull",
                         amount=0.10, drift=0.15),
    "wide": dict(purpose="everyone and the space between them", size=0.32, group=True, el=5, fov=54, move="push",
                 amount=0.08, drift=0.2),
    "medium": dict(purpose="one body, action readable", size=0.62, top_y=0.17, el=3, fov=36, move="push", amount=0.12),
    "medium_close": dict(purpose="waist-up: face + gesture", size=1.0, top_y=0.17, el=2, fov=34, move="push", amount=0.10),
    "close": dict(purpose="chest-up: emotion", size=1.55, top_y=0.17, el=1, fov=32, move="push", amount=0.10),
    "extreme_close": dict(purpose="eyes/face: a single beat of feeling", size=2.7, top_y=0.10, el=0, fov=28, move="hold",
                          amount=0.0, drift=0.1),
    "two_shot": dict(purpose="a relationship in one frame", size="group", group=True, el=3, fov=54, move="push",
                     amount=0.08, width=0.86),
    "reaction": dict(purpose="what the listener feels", size=1.0, top_y=0.18, el=2, fov=34, move="push", amount=0.06,
                     drift=0.15),
    "insert": dict(purpose="an object that matters", size=0.8, face_y=0.45, el=18, fov=30, move="push", amount=0.15,
                   prop=True),
    "object": dict(purpose="an object in its place", size=0.5, face_y=0.50, el=10, fov=34, move="hold", amount=0.0,
                   prop=True),
    "reveal": dict(purpose="withhold, then show", size=0.9, top_y=0.17, el=2, fov=32, move="pull", amount=0.45, drift=0.2),
    "low_angle": dict(purpose="power, threat, wonder", size=0.7, top_y=0.14, el=-9, fov=40, move="push", amount=0.10),
    "high_angle": dict(purpose="smallness, overview of staging", size=0.5, top_y=0.2, el=26, fov=36, move="push",
                       amount=0.08),
    "top_down": dict(purpose="overhead surveillance / drop-in view", size=0.44, top_y=0.22, el=62, fov=40, move="push",
                     amount=0.08),
    "tracking": dict(purpose="move with a walker", size=0.55, top_y=0.17, el=3, fov=36, move="push", amount=0.05,
                     follow=True),
    "push_in": dict(purpose="rising attention", size=0.9, top_y=0.17, el=2, fov=34, move="push", amount=0.3, drift=0.4),
    "pull_back": dict(purpose="consequence, isolation", size=0.5, top_y=0.17, el=3, fov=36, move="pull", amount=0.3,
                      drift=0.3),
}
SHOT_KEYS = ("size", "el", "fov", "move", "amount", "drift", "top_y", "face_y", "side", "follow", "width", "dolly",
             "orbit", "pan", "tilt", "roll", "decay", "height")
ROOM = dict(x=(-11.0, 11.0), y=(-10.2, 10.2), z=(0.0, 10.2))
TOK = os.path.join(os.path.dirname(os.path.dirname(_B)), "docs", "subphase_1_1b", "tokens.json")


def caption_bands():
    """(low, high) baseline fractions of frame height inside the token caption insets (left, top, right, bottom)."""
    try:
        ins = json.load(open(TOK, encoding="utf8"))["studio"]["caption"]["portrait_insets"]
    except Exception:
        ins = [0.08, 0.10, 0.20, 0.22]
    low = 1.0 - ins[3] - 0.02          # baseline just above the bottom inset (platform buttons live below it)
    high = ins[1] + 0.07
    return low, high


def expand(sh):
    """Plan shot dict -> (shots.shot kwargs, type name, type spec). Explicit numbers in `sh` win over the type."""
    name = sh.get("type")
    spec = dict(TYPES[name]) if name else {}
    if name and name not in TYPES:
        raise ValueError("unknown shot type %r (have: %s)" % (name, ", ".join(sorted(TYPES))))
    kw = {k: spec[k] for k in SHOT_KEYS if k in spec}
    for k in SHOT_KEYS:
        if k in sh:
            kw[k] = sh[k]
    if "size" in sh and isinstance(sh["size"], str) and sh["size"] in ("wide", "medium", "close", "xclose", "group"):
        kw["size"] = sh["size"]
    return kw, name, spec


# ================================================================================ analysis

def _surface(pos, d):
    """What does a ray from inside the room hit first: ceiling | floor | wall."""
    best, kind = 1e9, None
    for ax, lim_lo, lim_hi, lo_name, hi_name in ((2, ROOM["z"][0], ROOM["z"][1], "floor", "ceiling"),
                                                  (0, ROOM["x"][0], ROOM["x"][1], "wall", "wall"),
                                                  (1, ROOM["y"][0], ROOM["y"][1], "wall", "wall")):
        if abs(d[ax]) < 1e-9:
            continue
        for lim, nm in ((lim_lo, lo_name), (lim_hi, hi_name)):
            t = (lim - pos[ax]) / d[ax]
            if 1e-6 < t < best:
                best, kind = t, nm
    return kind


APRON = 40.0        # the ground carries on this far past the room on every side (setlib classroom aprons)


def _hits_room_box(pos, d):
    """Does the ray pos + t d (t > 0) pass through the room's box?"""
    t0, t1 = 1e-6, 1e9
    for k, a in enumerate("xyz"):
        lo, hi = ROOM[a]
        if abs(d[k]) < 1e-9:
            if pos[k] < lo or pos[k] > hi:
                return False
            continue
        ta, tb = (lo - pos[k]) / d[k], (hi - pos[k]) / d[k]
        if ta > tb:
            ta, tb = tb, ta
        t0, t1 = max(t0, ta), min(t1, tb)
        if t0 > t1:
            return False
    return True


def _ray_is_sky(pos, d):
    """For a camera OUTSIDE the cut-away room: the ray ends in sky/void (misses the room and the ground apron)."""
    if _hits_room_box(pos, d):
        return False
    if d[2] < -1e-9:                                   # heading down: lands on the ground apron?
        t = -pos[2] / d[2] if pos[2] > 0 else 0.0
        if t >= 0 and abs(pos[0] + t * d[0]) <= APRON and abs(pos[1] + t * d[1]) <= APRON:
            return False
    return True


def sky_fraction(c, nx=10, ny=20):
    """Share of the frame (0..1) that shows sky or void for a camera that is outside the cut-away classroom
    (cut-away walls are invisible, so being outside is fine; seeing past the room is the defect). 0 for cameras inside."""
    pos = c["pos"]
    if _inside_room(pos, 0.0):
        return 0.0
    f, r, up = C._basis(c["pos"], c["target"], c["roll"])
    th = math.tan(math.radians(c["fov"]) / 2)
    n = hit = 0
    for iy in range(ny):
        for ix in range(nx):
            u, v = (ix + 0.5) / nx, (iy + 0.5) / ny
            xh, yh = (u - 0.5) * ASPECT + c["sx"], (0.5 - v) + c["sy"]
            d = [f[k] + 2 * th * (xh * r[k] + yh * up[k]) for k in range(3)]
            n += 1
            hit += _ray_is_sky(pos, d)
    return hit / n


def _inside_room(p, m=0.3):
    return all(ROOM[a][0] + m < p[i] < ROOM[a][1] - m for i, a in enumerate("xyz"))


def _actor_rect(a, t, cam):
    """Screen rectangle (u0, v0, u1, v1) of an actor's posed body (v: 0 = top), or None when behind the lens."""
    b = a.bounds(t)
    (x0, y0, z0), (x1, y1, z1) = b["min"], b["max"]
    pts = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (max(z0, 0.0), b["top"])]
    pr = [C.project(cam, p) for p in pts]
    if any(p[2] <= 0.1 for p in pr):
        return None
    us, vs = [p[0] for p in pr], [p[1] for p in pr]
    return (min(us), min(vs), max(us), max(vs))


def _head_uv(a, t, cam):
    h = a.bounds(t)["head"]
    u, v, d = C.project(cam, h)
    return u, v, d


def _blockers(S, set_name):
    """Axis boxes that can hide things: set obstacles (furniture), visible box/lib props."""
    out = []
    info = setinfo.get(set_name or "baseplate")
    for o in info.get("obstacles", []):
        out.append((o["id"], (o["x"][0], o["y"][0], 0.0), (o["x"][1], o["y"][1], o["h"])))
    return out


def _seg_box(p, q, lo, hi):
    t0, t1 = 0.0, 1.0
    for k in range(3):
        d = q[k] - p[k]
        if abs(d) < 1e-9:
            if p[k] < lo[k] or p[k] > hi[k]:
                return None
            continue
        a, b = (lo[k] - p[k]) / d, (hi[k] - p[k]) / d
        if a > b:
            a, b = b, a
        t0, t1 = max(t0, a), min(t1, b)
        if t0 > t1:
            return None
    return t0


def _target_pts(tg):
    """World corner/centre points of a focus target: actor -> head; prop dict -> box faces facing -Y/+Y."""
    if hasattr(tg, "bounds"):
        return None
    (x, y, z), (sx, sy, sz) = tg["pos"], tg["size"]
    return [(x + i * sx / 2, y, z + k * sz) for i in (-1, 0, 1) for k in (0, 0.5, 1)]


def text_regions(S, t):
    """World boxes (pos = bottom centre, size) of chalk/board words visible at t: the `frame` prop that backs a visible sign.
    Only words that are this beat's subject count: written/revealed during the beat (`show` > 0 or a list) or marked
    `"focus": true`. Words left over from an earlier beat behind an actor are background (Phase 2 stabilization, see
    docs/phase_2/validation_classification.md)."""
    out = []
    frames = [p for p in S.props if p.get("kind") == "frame"]
    for p in S.props:
        if p.get("kind") != "sign":
            continue
        if float(p.get("show") or 0.0) <= 0.05 and not p.get("focus"):
            continue        # words already on the board when the beat starts are set dressing, not this beat's subject;
            #               plan "focus": true on the sign makes them count (checked like words written in the beat)
        vis = True
        for tv, on in (p.get("vis") or [[0.0, True]]):
            if t >= tv:
                vis = on
        shown = t >= float(p.get("show") or 0.0) if not isinstance(p.get("show"), (list, tuple)) else True
        if not (vis and shown):
            continue
        near = [f for f in frames if abs(f["pos"][0] - p["pos"][0]) < 3 and abs(f["pos"][1] - p["pos"][1]) < 1.5]
        if near:
            f = near[0]
            out.append(dict(pos=(f["pos"][0], f["pos"][1], f["pos"][2] - f["size"][2] / 2), size=tuple(f["size"])))
    return out


def _frac_in_frame(us, vs):
    w = max(1e-6, max(us) - min(us))
    h = max(1e-6, max(vs) - min(vs))
    iw = max(0.0, min(1.0, max(us)) - max(0.0, min(us)))
    ih = max(0.0, min(1.0, max(vs)) - max(0.0, min(vs)))
    return iw * ih / (w * h)


def analyse(S, cam, t0, t1, subs, targets=(), allow_occlusion=False, set_name=None, samples=(0.12, 0.5, 0.92), sh_back_ok=False):
    """-> (score, [issue strings]) for a camera over [t0, t1]. Lower score = better composition."""
    issues, score = [], 0.0
    set_name = set_name or getattr(S, "set", None)
    boxes = _blockers(S, set_name)
    cast = [a for a in S.actors if not getattr(a, "extra", False)]
    tmax = max(t0 + 0.05, t1 - 0.02)
    for fr in samples:
        t = min(tmax, t0 + (t1 - t0) * fr)
        c = cam.sample(t)
        # ---- surfaces: ceiling / empty floor / bare wall
        pos = c["pos"]
        if not _inside_room(pos, 0.0) and pos[1] > -100 and ((set_name or "").startswith("classroom") or set_name in ("school_library", "school_hallway")):
            sky = sky_fraction(c)                     # was: any camera outside the room (flagged shots that showed no sky)
            if sky > 0.03:
                score += 6.0 * sky
                issues.append("EXTERIOR: %d%% of the frame shows sky or void past the cut-away room at %.1fs" % (
                    round(sky * 100), t))
        rects = [r for r in (_actor_rect(a, t, c) for a in cast if a.visible_at(t)) if r]
        for tg in targets:                          # the shot's own focus prop/board is not "empty" floor or wall
            pts_ = _target_pts(tg)
            if pts_:
                pr_ = [C.project(c, q) for q in pts_]
                if all(q[2] > 0.1 for q in pr_) and (max(q[0] for q in pr_) - min(q[0] for q in pr_)) * (
                        max(q[1] for q in pr_) - min(q[1] for q in pr_)) >= 0.03:     # a speck does not count
                    rects.append((min(q[0] for q in pr_), min(q[1] for q in pr_), max(q[0] for q in pr_), max(q[1] for q in pr_)))
        import setinfo
        if _inside_room(pos) and not setinfo.get(set_name or "").get("open_air"):     # open sky: no walls
            f, r, up = C._basis(c["pos"], c["target"], c["roll"])
            th = math.tan(math.radians(c["fov"]) / 2)
            n_c = n_f = n_w = n = 0
            for iy in range(20):
                for ix in range(10):
                    u, v = (ix + 0.5) / 10, (iy + 0.5) / 20
                    xh, yh = (u - 0.5) * ASPECT + c["sx"], (0.5 - v) + c["sy"]
                    d = [f[k] + 2 * th * (xh * r[k] + yh * up[k]) for k in range(3)]
                    kind = _surface(pos, d)
                    covered = any(r0[0] <= u <= r0[2] and r0[1] <= v <= r0[3] for r0 in rects)
                    n += 1
                    if kind == "ceiling":
                        n_c += 1
                    elif kind == "floor" and not covered:
                        n_f += 1
                    elif kind == "wall" and not covered:
                        n_w += 1
            ceil, floor, wall = n_c / n, n_f / n, n_w / n
            score += 3.0 * max(0.0, ceil - 0.12) + 1.5 * max(0.0, floor - 0.30) + 1.0 * max(0.0, wall - 0.40)
            if ceil > 0.22:
                issues.append("CEILING: %d%% of the frame is ceiling at %.1fs" % (round(ceil * 100), t))
            if floor > 0.45:
                issues.append("CEILING: %d%% of the frame is empty floor at %.1fs" % (round(floor * 100), t))
            if wall > 0.55 and not targets:
                issues.append("CEILING: %d%% of the frame is bare wall at %.1fs" % (round(wall * 100), t))
        # ---- subjects: edges, size, occlusion, caption bands
        for a in subs:
            if not a.visible_at(t):
                continue
            u, v, d = _head_uv(a, t, c)
            if d <= 0.3:
                score += 5
                issues.append("EDGE: %s is behind the lens at %.1fs" % (a.name, t))
                continue
            yaw = a.world(t)["yaw"]
            hd0 = a.bounds(t)["head"]
            vx, vy = pos[0] - hd0[0], pos[1] - hd0[1]
            vl = math.hypot(vx, vy) or 1e-6
            ang = math.degrees(math.acos(max(-1.0, min(1.0, (-math.sin(yaw) * vx + math.cos(yaw) * vy) / vl))))
            if ang > 75 and not sh_back_ok:
                score += 1.5 + (ang - 75) / 60
                issues.append("BACK: %s faces %d deg away from the lens at %.1fs" % (a.name, ang, t))
            R = _actor_rect(a, t, c)
            if not (0.10 < u < 0.90 and 0.05 < v < 0.95):
                score += 2.0
                issues.append("EDGE: %s's head is at the frame edge/out at %.1fs (u %.2f v %.2f)" % (a.name, t, u, v))
            if R and (R[3] - R[1]) < 0.18 and len(subs) == 1:
                score += 1.0
                issues.append("EDGE: %s is tiny (%d%% of frame height) at %.1fs" % (a.name, round((R[3] - R[1]) * 100), t))
            if not allow_occlusion:
                b = a.bounds(t)
                hd, lo_, hi_ = b["head"], b["min"], b["max"]
                chest = (hd[0], hd[1], hd[2] - 1.8)
                hit = None
                for pt in (hd, chest):
                    for nm, lo, hi in boxes:
                        w = _seg_box(pos, pt, lo, hi)
                        if w is not None and 0.02 < w < 0.97 and hi[2] > pos[2] - 0.2 and hi[2] > pt[2] - 0.6:
                            hit = nm
                    for o in cast:
                        if o is a or not o.visible_at(t):
                            continue
                        ob = o.bounds(t, hair=0.0)
                        w = _seg_box(pos, pt, [q + 0.15 for q in ob["min"]], [q - 0.15 for q in ob["max"]])
                        if w is not None and 0.02 < w < 0.97 and not any(
                                c0 <= t <= c1 and {o.name, a.name} == set(pr)
                                for (pr, c0, c1) in getattr(S, "contacts", [])):
                            hit = o.name
                if hit:
                    score += 2.5
                    issues.append("OCCLUDED: %s hides %s at %.1fs" % (hit, a.name, t))
        # ---- focus targets (named in the shot) and any visible board words
        regions = [(tg, True) for tg in targets] + [(r, False) for r in text_regions(S, t)
                                                    if not any(r["pos"] == tg.get("pos") for tg in targets)]
        for tg, explicit in regions:
            pts = _target_pts(tg)
            if pts is None:
                continue
            pr = [C.project(c, p) for p in pts]
            if any(p[2] <= 0.1 for p in pr):
                if explicit:
                    score += 3
                    issues.append("TEXT: a focus target is behind the lens at %.1fs" % t)
                continue
            us, vs = [p[0] for p in pr], [p[1] for p in pr]
            vis = _frac_in_frame(us, vs)
            if explicit and tg.get("name") and not allow_occlusion:       # a named prop: is a body or furniture in the way?
                cx, cy, cz = tg["pos"][0], tg["pos"][1], tg["pos"][2] + tg["size"][2] / 2
                hit = None
                for nm, lo, hi in boxes:
                    w = _seg_box(pos, (cx, cy, cz), lo, hi)
                    if w is not None and 0.02 < w < 0.97 and hi[2] > cz + 0.2:
                        hit = nm
                for o in cast:
                    if not o.visible_at(t):
                        continue
                    ob = o.bounds(t, hair=0.0)
                    w = _seg_box(pos, (cx, cy, cz), [q + 0.1 for q in ob["min"]], [q - 0.1 for q in ob["max"]])
                    if w is not None and w < 0.97:               # w ~ 0: the lens is inside the body's box
                        hit = o.name
                if hit:
                    score += 3.0
                    issues.append("OCCLUDED: %s hides the %s at %.1fs" % (hit, tg["name"], t))
            if explicit and vis < 0.9:
                score += 4.0 * (1 - vis) + 0.5
                issues.append("TEXT: a focus target is cut by the frame edge (%d%% visible) at %.1fs" % (round(vis * 100), t))
            elif not explicit and 0.12 < vis < 0.8:
                score += 2.0 * (1 - vis)
                issues.append("TEXT: board words are half in frame (%d%% visible) at %.1fs" % (round(vis * 100), t))
            if vis < 0.3 and not explicit:
                continue
            rect = (max(0, min(us)), max(0, min(vs)), min(1, max(us)), min(1, max(vs)))
            area = max(1e-6, (rect[2] - rect[0]) * (rect[3] - rect[1]))
            cov = 0.0
            for a in cast:
                if not a.visible_at(t):
                    continue
                r0 = _actor_rect(a, t, c)
                if r0:
                    w_ = max(0.0, min(rect[2], r0[2]) - max(rect[0], r0[0]))
                    h_ = max(0.0, min(rect[3], r0[3]) - max(rect[1], r0[1]))
                    cov = max(cov, w_ * h_ / area)
            if cov > (0.15 if explicit else 0.25) and not allow_occlusion:   # "occlusion": true = checked by eye
                score += 3.0 * cov
                issues.append("TEXT: actors cover %d%% of %s at %.1fs" % (round(cov * 100), "a focus target" if explicit else "the board words", t))
        # ---- caption: both bands blocked by a face / target?
        lo_b, hi_b = caption_bands()
        pts_uv = [(_head_uv(a, t, c)[:2]) for a in subs if a.visible_at(t)]
        low_hit = any(lo_b - 0.07 < v < lo_b + 0.02 for _, v in pts_uv)
        high_hit = any(hi_b - 0.07 < v < hi_b + 0.02 for _, v in pts_uv)
        if low_hit and high_hit:
            score += 1.0
            issues.append("CAPTION: faces sit in both caption bands at %.1fs" % t)
    seen, uniq = set(), []
    for m in issues:                                   # one line per kind and subject
        k = m.split(" at ")[0]
        if k not in seen:
            seen.add(k)
            uniq.append(m)
    return score, uniq


def caption_baseline(S, t0, t1, subs=None, step=0.25):
    """Per segment time window: pick the caption baseline (fraction of height) that stays clear of faces and bodies of the
    cast. Returns [(t, baseline)] sampled every `step` s; the poster picks the nearest earlier value."""
    low, high = caption_bands()
    cast = [a for a in S.actors if not getattr(a, "extra", False)]
    out = []
    t = t0
    while t < t1:
        cam = S.camera_at(t)
        c = cam.sample(t)
        heads = []
        for a in cast:
            if a.visible_at(t):
                u, v, d = _head_uv(a, t, c)
                if d > 0.3:
                    heads.append(v)
        penal = {}
        for name, base in (("low", low), ("high", high)):
            penal[name] = sum(1 for v in heads if base - 0.07 < v < base + 0.02)
        out.append((round(t, 3), low if penal["low"] <= penal["high"] else high))
        t += step
    return out


# ================================================================================ choosing + special shots

def pov(S, t, who, target, fov=46.0, **kw):
    """Point of view: the camera sits at `who`'s eyes and looks at `target` (actor or (x,y,z)); returns the Camera."""
    prepare = getattr(C, "prepare")
    prepare(S)
    hd = who.bounds(t)["head"]
    tg = target.bounds(t)["head"] if hasattr(target, "bounds") else target
    d = [hd[i] - tg[i] for i in range(3)]
    L = math.sqrt(sum(x * x for x in d)) or 1e-6
    el = math.degrees(math.asin(d[2] / L))
    az = math.degrees(math.atan2(-d[0], d[1]))
    v = dict(tx=tg[0], ty=tg[1], tz=tg[2], dist=L, az=az, el=el, fov=fov, roll=0.0, sx=0.0, sy=0.0)
    return C._cut(S, t, v, [who], "pov", kw.get("move", "hold"), kw.get("amount", 0.0), kw.get("drift", 0.1), 0.0,
                  None, None, 0.0, 0.0, None, None)


def build(S, t, t_end, subj, sh, resolve_target=None, az_span=(0, 20, -20, 40, -40, 65, -65), set_name=None):
    """Create the shot described by plan dict `sh` on `subj` (actor, prop dict or list) at t and return (camera, report).
    Tries the asked azimuth, then others; keeps the lowest-scoring composition, ties go to the asked angle."""
    kw, name, spec = expand(sh)
    subs = subj if isinstance(subj, list) else [subj]
    actors = [x for x in subs if hasattr(x, "bounds")]
    targets = [x for x in subs if not hasattr(x, "bounds")]
    group = spec.get("group")
    if spec.get("prop"):                       # props are fitted by width (a board is far wider than a portrait frame)
        kw["size"] = "group"
        kw.setdefault("width", 0.9)
    if spec.get("prop") and not targets:
        raise ValueError("shot type %r needs a prop in `on` (e.g. \"prop:pizza\")" % name)
    base_az = sh.get("az", 0.0)
    world_az = sh.get("world_az", False)
    sub_arg = subs if (group or len(subs) > 1) else subs[0]
    allow = bool(sh.get("occlusion", False))
    best = None
    for k, daz in enumerate(az_span if sh.get("auto_az", True) else (0,)):
        shot_kw = dict(kw)
        shot_kw.setdefault("height", "chest")
        cam = C.shot(S, t, sub_arg, az=base_az + daz, world_az=world_az,
                     pose_t=None, **{k2: v2 for k2, v2 in shot_kw.items() if k2 != "prop"})
        sc, issues = analyse(S, cam, t, t_end, actors or subs[:0], [x for x in targets] + list(sh.get("_targets", [])),
                             allow, set_name, sh_back_ok=bool(sh.get("back_ok")))
        sc += 0.006 * abs(daz)
        S.cuts.remove(next(c for c in S.cuts if c[1] is cam))
        if best is None or sc < best[0]:
            best = (sc, daz, issues)
        if sc < 0.02 and daz == 0:
            break
    sc, daz, issues = best
    shot_kw = dict(kw)
    shot_kw.setdefault("height", "chest")
    cam = C.shot(S, t, sub_arg, az=base_az + daz, world_az=world_az, **{k2: v2 for k2, v2 in shot_kw.items() if k2 != "prop"})
    cam.cine = dict(type=name, score=round(sc, 3), az_shift=daz, issues=issues, purpose=spec.get("purpose"),
                    targets=targets, occlusion=allow)
    return cam, cam.cine


def check(S):
    """Messages for shot_check: composition issues of every cut in a built segment (see module doc)."""
    S.prepare()
    msgs = []
    cuts = sorted(S.cuts, key=lambda c: c[0])
    cast = [a for a in S.actors if not getattr(a, "extra", False)]
    for k, (t0, cam) in enumerate(cuts):
        t1 = cuts[k + 1][0] if k + 1 < len(cuts) else S.duration
        info = getattr(cam, "info", None) or {}
        subs = [a for a in info.get("subjects", []) if a.visible_at(t0 + 0.05)]
        cn = getattr(cam, "cine", None) or {}
        tg = cn.get("targets", [])
        allow = bool(cn.get("occlusion"))
        _, issues = analyse(S, cam, t0, t1, subs, tg, allow)
        for m in issues:
            if m.startswith(("CEILING", "OCCLUDED", "TEXT", "CAPTION", "EXTERIOR")):
                msgs.append("shot %.1f-%.1fs %s" % (t0, t1, m))
    return msgs
