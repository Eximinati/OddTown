"""System windows (manhwa status boxes, game HUD), placed from the camera that is really on screen, frame by frame.

plan.json  "signs": {"text": "LV. 999", "follow": "tao"}   floats above that character's head and moves with them
           "signs": {"text": "NEW QUEST", "hud": true}     sits at the top of the screen, like a game
Both always face the camera, keep the same size on screen through cuts, pushes and orbits, and pop in with a bounce.
`resolve(S, fps)` turns them into a per-frame "track" for the renderer; `layout(S, p, t)` is the same maths for checks.

Screen units here are frame HEIGHTS from the picture's centre (x right, y up): the frame is ASPECT wide and 1 tall.
"""
import math

STYLES = ("holo", "holo_red", "jade", "jade_red")
TOP = 0.445                  # highest a window may reach (0.5 = the picture's top edge)
SIDE_MARGIN = 0.02
GAP = 0.012                  # between the top of the hair and the window
SMALLEST = 0.66              # a window shrinks this far to stay above a head before it gives up


def aspect():
    try:
        import aspect as a
        return a.ratio(a.CURRENT)
    except ImportError:
        return 9 / 16.0


def _sub(a, b):
    return [a[k] - b[k] for k in range(3)]


def _dot(a, b):
    return sum(a[k] * b[k] for k in range(3))


def _norm(a):
    n = math.sqrt(_dot(a, a)) or 1e-9
    return [v / n for v in a]


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def basis(c):
    """Camera sample -> (position, forward, right, up, tan(fov / 2)), roll applied (as blender_render.cam_quat)."""
    f = _norm(_sub(c["target"], c["pos"]))
    r = _norm(_cross(f, [0.0, 0.0, 1.0]))
    u = _cross(r, f)
    a = math.radians(c.get("roll", 0.0))
    ca, sa = math.cos(a), math.sin(a)
    r, u = [r[k] * ca + u[k] * sa for k in range(3)], [u[k] * ca - r[k] * sa for k in range(3)]
    return list(c["pos"]), f, r, u, math.tan(math.radians(c["fov"]) / 2)


def project(c, point):
    """World point -> (x, y, depth). depth <= 0 is behind the camera."""
    pos, f, r, u, th = basis(c)
    rel = _sub(point, pos)
    d = _dot(rel, f)
    k = 2 * th * max(d, 1e-6)
    return _dot(rel, r) / k - c.get("sx", 0.0), _dot(rel, u) / k - c.get("sy", 0.0), d


def unproject(c, x, y, d):
    pos, f, r, u, th = basis(c)
    k = 2 * th * d
    return [pos[i] + d * f[i] + k * ((x + c.get("sx", 0.0)) * r[i] + (y + c.get("sy", 0.0)) * u[i]) for i in range(3)]


def extents(text, style):
    """-> (width, above centre, below centre) of a window of size 1, in the units sets.py builds it with."""
    lines = str(text).split("\n")
    longest = max(len(line) for line in lines)
    if str(style).startswith("jade"):
        h = 0.95 * len(lines) + 0.9
        return max(3.0, 0.52 * longest + 1.0) + 0.45, h / 2 + 0.1, h / 2 + 1.0         # bell and tassels hang below
    h = 0.95 * len(lines) + 0.7
    return max(3.2, 0.52 * longest + 1.2) + 0.2, h / 2 + 0.1, h / 2 + 0.5              # the little pointer below


def _screen_size(p):
    """Screen height units per unit of window size: wider text gets a wider window, within limits."""
    wu = extents(p["text"], p.get("style"))[0]
    return aspect() * min(0.72, max(0.36, wu * 0.085)) / wu * float(p.get("size", 1.0))


def _pop(u):
    """The drop-in bounce: scale factor u seconds after the window appears."""
    keys = ((0.0, 0.35), (0.12, 1.12), (0.22, 0.96), (0.34, 1.0))
    if u >= keys[-1][0]:
        return 1.0
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if u <= b:
            return va + (vb - va) * max(0.0, u - a) / (b - a)
    return 1.0


def shown(p, t):
    vis = True
    for tv, on in p.get("vis") or [[0.0, True]]:
        if t >= tv - 1e-6:
            vis = on
    return vis and t >= float(p.get("show", 0.0)) - 1e-6


def head_box(a, t):
    """-> (head centre, top of hair) of actor a at time t."""
    bb = a.bounds(t)
    return bb["head"], (bb["head"][0], bb["head"][1], bb["top"])


def layout(S, p, t):
    """Where the window is at time t: dict(x, y, s, d, cam) in screen units (s = screen size of one window unit),
    or None when it follows somebody who is not in the picture."""
    cam = S.camera_at(t).sample(t)
    wu, above, below = extents(p["text"], p.get("style"))
    half = aspect() / 2 - SIDE_MARGIN
    s = min(_screen_size(p), 2 * half / wu)                  # never wider than the picture, before anything is placed
    if p.get("follow"):
        a = next(q for q in S.actors if q.name == p["follow"])
        if not a.visible_at(t):
            return None
        head, top = head_box(a, t)
        hx, hy, hd = project(cam, head)
        if hd <= 0.8 or abs(hx) > aspect() / 2 * 1.05 or not -0.55 < hy < 0.5:
            return None
        ytop = project(cam, top)[1]
        k = 1.0
        while ytop + GAP + (above + below) * s * k > TOP and k > SMALLEST:
            k *= 0.92
        # near the frame edge a smaller window can still sit over its own head
        while abs(hx) - (half - wu * s * k / 2) > 0.3 * wu * s * k and k > SMALLEST:
            k *= 0.92
        s *= k
        y = min(ytop + GAP + below * s, TOP - above * s)
        x, d = hx + float(p.get("dx", 0.0)), max(1.2, 0.6 * hd)
    else:                                                   # "hud": top of the screen
        dist = math.sqrt(sum(v * v for v in _sub(cam["target"], cam["pos"])))
        x, y, d = float(p.get("dx", 0.0)), TOP - above * s, max(1.2, 0.45 * dist)
    x = max(-half + wu * s / 2, min(half - wu * s / 2, x))
    return dict(x=x, y=y, s=s, d=d, cam=cam)


def is_screen(p):
    return p.get("kind") == "sign" and bool(p.get("follow") or p.get("hud"))


def track(S, p, fps):
    """Per frame: [t, px, py, pz, fx, fy, fz (towards the camera), ux, uy, uz, size]. size 0 = not in the picture."""
    out = []
    n = int(round(S.duration * fps))
    first = max(0, int(math.floor(float(p.get("show", 0.0)) * fps)))
    for i in range(first, n):
        t = i / fps
        if not shown(p, t):
            continue
        g = layout(S, p, t)
        if g is None:
            out.append([round(t, 5), 0, 0, -100, 0, 1, 0, 0, 0, 1, 0.0])
            continue
        _pos, f, _r, u, th = basis(g["cam"])
        at = unproject(g["cam"], g["x"], g["y"], g["d"])
        size = g["s"] * 2 * th * g["d"] * _pop(t - float(p.get("show", 0.0)))
        out.append([round(t, 5)] + [round(v, 4) for v in at] + [round(-v, 5) for v in f] + [round(v, 5) for v in u]
                   + [round(size, 5)])
    return out


def resolve(S, fps):
    """The props of a scene, screen windows given their track (the originals are left alone)."""
    return [dict(p, track=track(S, p, fps)) if is_screen(p) else p for p in S.props]
