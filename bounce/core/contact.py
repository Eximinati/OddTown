"""Contact constraints for R6-10joint bodies (Phase 3B): hands and feet that reach a point and stay on it.

Solved once in Python, per frame, after the springs and layers and before the bake, so Blender and Three.js draw the
same arms and legs (the bake carries the resolved shoulder, hip, elbow and knee angles). No physics engine: each limb
is a two-segment chain (anim.SEGMENTS) and a small damped least-squares solve finds the four limb angles (swing, raise,
twist, bend) that put its end point on the target, staying close to the animated pose, inside joint limits and out
of the boxes it must not pass through (a partner's torso, its own torso).

    a.contacts.append(Contact("Right Arm", target, t0, t1, blend_in=0.3, blend_out=0.3, avoid=[...]))

target: a world point (x, y, z) or a callable t -> world point (see body_point / hand_point for points on another
actor). Contacts only change limb joints; they never move a root, torso or head, so another actor can aim at this one
without a loop (it reads Actor.world(t, ik=False)).
Each solve is recorded in Actor.contact_log as (t, limb, distance to target, penetration) for the checks in
tools/contact_report.py.
"""
import math

import anim

LIMITS = {   # radians: swing, raise, twist, bend (elbows bend +, knees bend - in the bake)
    "Arm": ((-1.2, 3.0), (-0.6, 2.4), (-1.6, 1.6), (0.0, 2.6)),
    "Leg": ((-1.2, 2.0), (-0.5, 0.8), (-0.8, 0.8), (0.0, 2.5)),
}
REG = 0.06            # pull towards the animated pose (keeps elbows where the animator had them)
AVOID_W = 6.0         # weight of the penetration penalty
SAMPLES = (0.15, 0.5, 0.85)


def smoothstep(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


class Contact:
    def __init__(self, limb, target, t0, t1, blend_in=0.25, blend_out=0.25, avoid=(), reg=REG, name=None):
        if limb not in anim.SEGMENTS:
            raise ValueError("contact limb must be one of %s" % ", ".join(anim.SEGMENTS))
        self.limb, self.target, self.t0, self.t1 = limb, target, float(t0), float(t1)
        self.blend_in, self.blend_out = max(1e-3, blend_in), max(1e-3, blend_out)
        self.avoid = list(avoid)
        self.reg = reg
        self.name = name or limb
        self._warm = {}

    def weight(self, t):
        if t < self.t0 or t > self.t1:
            return 0.0
        return smoothstep((t - self.t0) / self.blend_in) * smoothstep((self.t1 - t) / self.blend_out)

    def point(self, t):
        return tuple(self.target(t)) if callable(self.target) else tuple(self.target)


# ------------------------------------------------------------------ world <-> root space

def scale_of(actor):
    return getattr(actor, "body_scale", None) or anim.record_scale(actor.avatar)


def to_world(w, p, scale=1.0):
    """Root-space point of a posed body -> world (the renderer's placement: root at (x, y, z * scale), uniform scale)."""
    lx, ly, lz = w["loc"]
    c, s = math.cos(w["yaw"]), math.sin(w["yaw"])
    x, y, z = p[0] * scale, p[1] * scale, p[2] * scale
    return (lx + x * c - y * s, ly + x * s + y * c, lz * scale + z)


def to_root(w, q, scale=1.0):
    lx, ly, lz = w["loc"]
    c, s = math.cos(w["yaw"]), math.sin(w["yaw"])
    dx, dy, dz = q[0] - lx, q[1] - ly, q[2] - lz * scale
    return ((dx * c + dy * s) / scale, (-dx * s + dy * c) / scale, dz / scale)


def part_point(w, part, local):
    """Root-space point on the Torso (local to its centre) or the Head (local to its centre)."""
    T = anim._euler(w["eul"]["Torso"])
    if part == "Torso":
        v = anim._mv(T, local)
        return (v[0], v[1], v[2] + anim.TORSO_H)
    piv, _, cen = anim.PARTS["Head"]
    M = anim._mm(T, anim.joint_matrix("Head", w["eul"]["Head"]))
    pw = anim._mv(T, piv)
    v = anim._mv(M, (local[0] + cen[0], local[1] + cen[1], local[2] + cen[2]))
    return (v[0] + pw[0], v[1] + pw[1], v[2] + pw[2] + anim.TORSO_H)


def body_point(actor, part, local, dt=0.0):
    """Target on another actor's torso or head, in world space, following that body as it moves."""
    def f(t):
        w = actor.world(t + dt, ik=False)
        return to_world(w, part_point(w, part, local), scale_of(actor))
    return f


def hand_point(actor, limb, t_fixed=None):
    """Where another actor's hand is in its own animation (before contacts)."""
    def f(t):
        w = actor.world(t if t_fixed is None else t_fixed, ik=False)
        return to_world(w, anim.limb_frames(w["eul"], limb)[4], scale_of(actor))
    return f


def midpoint(f, g, k=0.5, lift=(0.0, 0.0, 0.0)):
    def m(t):
        a, b = f(t), g(t)
        return tuple(a[i] + (b[i] - a[i]) * k + lift[i] for i in range(3))
    return m


def torso_box(actor, margin=0.05):
    """An avoid-box: another actor's torso as (centre, axes, half sizes) in world space."""
    def f(t):
        w = actor.world(t, ik=False)
        sc = scale_of(actor)
        T = anim._euler(w["eul"]["Torso"])
        c, s = math.cos(w["yaw"]), math.sin(w["yaw"])
        axes = []
        for i in range(3):
            a = (T[0][i], T[1][i], T[2][i])
            axes.append((a[0] * c - a[1] * s, a[0] * s + a[1] * c, a[2]))
        return to_world(w, (0.0, 0.0, anim.TORSO_H), sc), axes, (1.0 * sc + margin, 0.5 * sc + margin,
                                                                  1.0 * sc + margin)
    return f


# ------------------------------------------------------------------ solve

def _penetration(p, box):
    centre, axes, half = box
    d = [p[i] - centre[i] for i in range(3)]
    depth = None
    for a, h in zip(axes, half):
        u = d[0] * a[0] + d[1] * a[1] + d[2] * a[2]
        inside = h - abs(u)
        if inside <= 0:
            return 0.0
        depth = inside if depth is None else min(depth, inside)
    return depth or 0.0


def _limb_eul(eul, limb, q):
    child = anim.SEGMENTS[limb][0]
    out = dict(eul)
    out[limb] = (q[0], q[1], q[2])
    out[child] = (q[3], 0.0, eul.get(child, (0.0, 0.0, 0.0))[2]) if limb.endswith("Arm") else (-q[3], 0.0, 0.0)
    return out


def _segment_points(eul, limb):
    Mu, Pu, Ml, Pl, end = anim.limb_frames(eul, limb)
    pts = []
    for k in SAMPLES:                                  # along the upper segment (pivot -> child pivot) and the lower one
        pts.append(tuple(Pu[i] + (Pl[i] - Pu[i]) * k for i in range(3)))
        pts.append(tuple(Pl[i] + (end[i] - Pl[i]) * k for i in range(3)))
    return end, pts


def solve(eul, limb, target_root, avoid_root=(), q0=None, reg=REG, iters=14):
    """-> (eul with the limb solved, distance to target, penetration). target and boxes in root space."""
    kind = "Arm" if limb.endswith("Arm") else "Leg"
    child = anim.SEGMENTS[limb][0]
    base = list(eul[limb]) + [eul.get(child, (0.0,))[0] * (1 if kind == "Arm" else -1)]
    q = list(q0) if q0 else list(base)
    lim = LIMITS[kind]

    def residual(q):
        e = _limb_eul(eul, limb, q)
        end, pts = _segment_points(e, limb)
        r = [end[i] - target_root[i] for i in range(3)]
        r += [math.sqrt(reg) * (q[i] - base[i]) for i in range(4)]
        for i, (lo, hi) in enumerate(lim):
            r.append(3.0 * (max(0.0, lo - q[i]) + max(0.0, q[i] - hi)))
        for box in avoid_root:
            r.append(math.sqrt(AVOID_W) * sum(_penetration(p, box) for p in pts + [end]))
        return r

    lam = 1e-2
    r = residual(q)
    cost = sum(x * x for x in r)
    for _ in range(iters):
        J = []
        for j in range(4):
            dq = list(q)
            dq[j] += 1e-4
            rj = residual(dq)
            J.append([(rj[i] - r[i]) / 1e-4 for i in range(len(r))])
        # normal equations (4x4): (J^T J + lam I) dx = -J^T r
        A = [[sum(J[a][i] * J[b][i] for i in range(len(r))) + (lam if a == b else 0.0) for b in range(4)] for a in range(4)]
        g = [-sum(J[a][i] * r[i] for i in range(len(r))) for a in range(4)]
        dx = _solve4(A, g)
        if dx is None:
            break
        qn = [q[i] + dx[i] for i in range(4)]
        rn = residual(qn)
        cn = sum(x * x for x in rn)
        if cn < cost:
            q, r, cost, lam = qn, rn, cn, max(1e-6, lam * 0.3)
            if sum(d * d for d in dx) < 1e-10:
                break
        else:
            lam *= 8.0
    q = [min(max(q[i], lim[i][0]), lim[i][1]) for i in range(4)]
    e = _limb_eul(eul, limb, q)
    end, pts = _segment_points(e, limb)
    dist = math.dist(end, target_root)
    pen = max([0.0] + [_penetration(p, b) for b in avoid_root for p in pts + [end]])
    return e, q, dist, pen


def _solve4(A, b):
    n = 4
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        if abs(M[p][c]) < 1e-12:
            return None
        M[c], M[p] = M[p], M[c]
        for r in range(n):
            if r != c:
                f = M[r][c] / M[c][c]
                for k in range(c, n + 1):
                    M[r][k] -= f * M[c][k]
    return [M[i][n] / M[i][i] for i in range(n)]


def apply(actor, t, w):
    """Solve every active contact of `actor` at time t into w["eul"] (called by anim.Actor.world)."""
    sc = scale_of(actor)
    log = actor.__dict__.setdefault("contact_log", {})
    for c in actor.contacts:
        k = c.weight(t)
        if k <= 0.0:
            continue
        natural = to_world(w, anim.limb_frames(w["eul"], c.limb)[4], sc)
        goal = c.point(t)
        aim = tuple(natural[i] + (goal[i] - natural[i]) * k for i in range(3))
        boxes = []
        for b in c.avoid:
            centre, axes, half = b(t)
            rc = to_root(w, centre, sc)
            cy, sy = math.cos(-w["yaw"]), math.sin(-w["yaw"])
            raxes = [(a[0] * cy - a[1] * sy, a[0] * sy + a[1] * cy, a[2]) for a in axes]
            boxes.append((rc, raxes, tuple(h / sc for h in half)))
        key = round(t, 4)
        q0 = c._warm.get(round(t - 1 / 24.0, 4)) or c._warm.get(round(t - 1 / 30.0, 4))
        target = to_root(w, aim, sc)
        eul, q, dist, pen = solve(w["eul"], c.limb, target, boxes, q0=q0, reg=c.reg)
        if q0 is not None and dist + pen > 0.12 / sc:  # the warm start can sit in a local minimum: try a cold start
            alt = solve(w["eul"], c.limb, target, boxes, q0=None, reg=c.reg)
            if alt[2] + alt[3] < dist + pen - 0.05 / sc:
                eul, q, dist, pen = alt
        c._warm[key] = q
        w["eul"] = eul
        log[(key, c.name)] = (round(math.dist(to_world(w, anim.limb_frames(eul, c.limb)[4], sc), goal), 4) if k >= 0.999
                              else None, round(pen * sc, 4), round(k, 3))
    return w
