"""Magic effects for the three.js renderer (Phase 3A): glow, motes and glyph_burst, frame by frame, from the bake.

The values are the ones bounce/render/fx.py keys into Blender on every frame (same timing, curves, random sequence and
sizes), evaluated here in Python so the player only applies them. Positions are converted to three.js axes.

    glow(e, fps, count)        a soft radial disc facing the camera (or, in a glyph burst, lying flat on the board)
    motes(e, fps, count)       small four-point stars that rise, burst out and fall, or gather in
    glyph_burst(e, fps, count) the board glow + four bright frame bars + a burst of motes

Each returns a list of drawable parts. A part is visible on frame N only when its per-frame entry is not None.
Emission strengths are Blender's (GLOW_STRENGTH, 6.0 for motes, the bars' keyed strength); the player draws them unlit and
lets bloom spread them, like EEVEE.
"""
import math
import random

import bake_v2

GLOW_STRENGTH = 1.1                  # fx.GLOW_STRENGTH
MOTE_STRENGTH = 6.0                  # fx.motes: _emit(color, 6.0 * intensity)


def _ease(u, curve="out"):
    u = max(0.0, min(1.0, u))
    if curve == "in":
        return u * u
    if curve == "inout":
        return u * u * (3 - 2 * u)
    return 1 - (1 - u) ** 3


def _timeline(e, fps, default):
    f0 = int(round(e["t"] * fps)) + 1
    return f0, max(2, int(round(e.get("dur", default) * fps)))


def _rng(e):
    return random.Random(str(e.get("id") or "%s@%s" % (e["kind"], e["t"])))


def _v(p):
    return [round(c, 5) for c in bake_v2.to_threejs_vec(p)]


def _blank(count):
    return [None] * count


def glow(e, fps, count, color=None, radius=None, dur=None):
    color = color or e.get("color", "#ffe9a8")
    r = radius or 1.8 * e.get("scale", 1.0)
    f0, n = _timeline(dict(e, dur=dur or e.get("dur", 1.0)), fps, 1.0)
    peak = 0.9 * e.get("intensity", 1.0) * e.get("glow", 1.0)
    pulse = e.get("pulse", 0.0)
    pos = list(e.get("pos", (0, 0, 2)))
    frames = _blank(count)
    for k in range(n + 1):
        f = f0 + k
        if not 1 <= f <= count:
            continue
        u = k / n
        a = min(1.0, u / 0.18) if u < 0.18 else (1 - _ease((u - 0.18) / 0.82, "inout"))
        a *= 1.0 + pulse * 0.25 * math.sin(u * math.tau * 3)
        frames[f - 1] = dict(fade=round(peak * max(0.0, a), 5), scale=round(r * (0.55 + 0.45 * _ease(u * 3, "out")), 5))
    return dict(kind="glow", mode="billboard", color=color, strength=GLOW_STRENGTH, position=_v(pos), frames=frames,
                f0=f0, n=n)


def motes(e, fps, count):
    rng = _rng(e)
    f0, n = _timeline(e, fps, 1.2)
    cnt = e.get("n", 18)
    if e.get("tier") == "low":
        cnt = max(6, cnt // 2)
    mode = e.get("mode", "rise")
    cx, cy, cz = e.get("pos", (0, 0, 2))
    spread = e.get("spread", 1.6) * e.get("scale", 1.0)
    out = []
    for i in range(cnt):
        a = rng.uniform(0, math.tau)
        rr = rng.uniform(0.2, 1.0) * spread
        off = (math.cos(a) * rr, math.sin(a) * rr, rng.uniform(-0.6, 0.9))
        delay = int(rng.uniform(0, 0.35) * n)
        life = max(4, n - delay)
        size = rng.uniform(0.08, 0.2) * e.get("scale", 1.0)
        if mode == "burst":
            dz = rng.uniform(0.2, 1.1)
            norm = math.sqrt(math.cos(a) ** 2 + math.sin(a) ** 2 + dz * dz)
            k2 = spread * rng.uniform(1.2, 2.6)
            d = (math.cos(a) / norm * k2, math.sin(a) / norm * k2, dz / norm * k2)
            p0, p1, grav = (cx, cy, cz), (cx + d[0], cy + d[1], cz + d[2]), 0.9
        elif mode == "inflow":
            p0, p1, grav = (cx + off[0] * 2.2, cy + off[1] * 2.2, cz + off[2] * 2.2 + 0.6), (cx, cy, cz), 0.0
        else:
            d = (rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(1.4, 2.8))
            p0 = (cx + off[0], cy + off[1], cz + off[2])
            p1 = (p0[0] + d[0], p0[1] + d[1], p0[2] + d[2])
            grav = 0.0
        frames = _blank(count)
        for k in range(life + 1):
            f = f0 + delay + k
            if not 1 <= f <= count:
                continue
            u = k / life
            ou = _ease(u, "in" if mode == "inflow" else "out")
            p = [p0[j] + (p1[j] - p0[j]) * ou for j in range(3)]
            p[2] -= grav * (u * u) * 1.2
            sc = (size * (min(1.0, u / 0.15) * (1 - max(0.0, (u - 0.6) / 0.4))) if mode != "inflow"
                  else size * (0.4 + u) * (1.0 if u < 0.85 else (1 - u) / 0.15))
            sc *= 1.0 + 0.3 * math.sin((u * 6 + i) * 2)
            frames[f - 1] = _v(p) + [round(max(sc, 0.001), 5)]
        out.append(frames)
    return dict(kind="motes", color=e.get("color", "#ffe9a8"), strength=MOTE_STRENGTH * e.get("intensity", 1.0),
                motes=out)


def _matrix_flat(loc, sx, sy):
    """Blender object matrix (rotation X 90 deg, scale (sx, sy, any), location) of a disc lying in its local XY plane,
    in three.js axes, column-major. The local Z scale has no effect on a flat disc."""
    # Blender: world = T * Rx(90) * S ; Rx(90): x->x, y->z, z->-y
    bx = (sx, 0.0, 0.0)
    by = (0.0, 0.0, sy)
    bz = (0.0, -1.0, 0.0)
    cols = [bake_v2.to_threejs_vec(c) for c in (bx, by, bz)] + [bake_v2.to_threejs_vec(loc)]
    m = []
    for j, c in enumerate(cols):
        m += [round(v, 6) for v in c] + [1.0 if j == 3 else 0.0]
    return m


def glyph_burst(e, fps, count):
    cx, y, zb, w, h = e["region"]
    f0, n = _timeline(e, fps, 1.1)
    col = e.get("color", "#ffd36e")
    g = dict(e, pos=(cx, y + 0.5, zb + h / 2), scale=max(w, h) * 0.5 * e.get("scale", 1.0), dur=n / fps, glow=0.38)
    disc = glow(g, fps, count, color=col, radius=max(w, h) * 0.75 * e.get("scale", 1.0))
    parts = []
    if e.get("billboard", False) is False:       # fx.glyph_burst: lies flat against the board, scale keyed per frame
        sx, sz = w * 0.62, h * 1.15
        loc = (cx, y + 0.06, zb + h / 2)
        for k in range(n + 1):
            f = f0 + k
            if 1 <= f <= count and disc["frames"][f - 1] is not None:
                grow = 0.7 + 0.3 * _ease(k / n * 3)
                disc["frames"][f - 1]["matrix"] = _matrix_flat(loc, sx * grow, 1.0)
        disc["mode"] = "matrix"
    parts.append(disc)
    t = 0.07
    bars = []
    for loc, size in (((cx, y + 0.08, zb + h), (w, 0.03, t)), ((cx, y + 0.08, zb), (w, 0.03, t)),
                      ((cx - w / 2, y + 0.08, zb + h / 2), (t, 0.03, h)), ((cx + w / 2, y + 0.08, zb + h / 2), (t, 0.03, h))):
        bars.append(dict(position=_v(loc), size=[size[0], size[2], size[1]]))
    strength = _blank(count)
    for k in range(n + 1):
        f = f0 + k
        if 1 <= f <= count:
            u = k / n
            strength[f - 1] = round(8.0 * e.get("intensity", 1.0) * (1 - _ease(max(0.0, (u - 0.2) / 0.8), "inout")), 5)
    parts.append(dict(kind="bars", color=col, bars=bars, strength=strength))
    parts.append(motes(dict(e, kind="motes", pos=(cx, y + 0.5, zb + h * 0.5), mode="burst", n=e.get("n", 20),
                            spread=w * 0.35, dur=n / fps, id=str(e.get("id", "gb")) + "m"), fps, count))
    return parts


def tracks(e, fps, count):
    k = e["kind"]
    if k == "glow":
        return [glow(e, fps, count)]
    if k == "motes":
        return [motes(e, fps, count)]
    if k == "glyph_burst":
        return glyph_burst(e, fps, count)
    raise ValueError("no three.js drawing for effect %s" % k)


KINDS = ("glow", "motes", "glyph_burst")
