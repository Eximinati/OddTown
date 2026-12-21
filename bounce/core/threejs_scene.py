"""Everything the three.js player draws for one bake, decided in Python (no animation or story logic in JavaScript).

    python bounce/core/threejs_scene.py <bake.json> <out.json> --res 540x960 [--allow-missing] [--assets <cache dir>]

Input: a Bake v2 file (a v1 bake is converted) and the GLB sidecars in renderers/threejs/assets/cache. Output: one JSON
file the player reads once; frame N is drawn by setting the values stored for N (deterministic: same input, same bytes).

Per frame: actors (bake_v2.threejs_frame: positions, Y-up quaternions, visibility, face picture), the camera (quaternion,
vertical fov, lens shift as a setViewOffset in pixels), which wall groups are cut away and which occluding props are hidden
(the same rules as bounce/render/sets.py, reimplemented here because sets.py needs Blender; tests compare the two), the
pizza-box path (Blender keys, linear between them), how many chalk letters are written, and the per-frame values of the
two drawn effects (light_pulse: the flash light's power; shockwave: the floor ring's size and glow), computed with the same
timing and curves as bounce/render/fx.py.

Features the three.js renderer does not draw yet are listed under "missing". Without --allow-missing the build stops
and names them: a preview never silently loses something the story asked for.
"""
import json
import math
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import bake_v2  # noqa: E402
import blender_look  # noqa: E402
import glb_assets  # noqa: E402
import glb_select  # noqa: E402
import threejs_fx  # noqa: E402
import threejs_profiles  # noqa: E402

SCHEMA = "oddtown.threejs_scene"
SUPPORTED_RIGS = {"R6-6joint", "R6-10joint"}   # R6-10joint: elbows and knees baked (Phase 3B)
SUPPORTED_SETS = {a["set"] for a in glb_assets.ASSETS.values() if a["kind"] == "set"}       # registry.json
SUPPORTED_PROPS = {a["prop"] for a in glb_assets.ASSETS.values() if a["kind"] == "prop"}
SUPPORTED_EFFECTS = {"sfx", "light_pulse", "shockwave"} | set(threejs_fx.KINDS)   # sfx is sound only (post step)
DYNAMIC_ACTOR_FEATURES = ("bug", "girth")    # per-frame actor values the player has no drawing for (bake_v2.V1_ACTOR)
# Default durations (s) of the picture effects in bounce/render/fx.py, for the frames each one touches.
FX_DEFAULT_DUR = {"glow": 1.0, "shockwave": 0.7, "motes": 1.2, "glyph_burst": 1.1, "light_pulse": 0.9, "clock": 0.6}
RING_PEAK = 2.5                            # fx.RING_PEAK
RING_INNER = 0.86                          # fx.shockwave ring, inner/outer radius before scaling


class SceneError(ValueError):
    pass


# ------------------------------------------------------------------ visibility rules (copied from bounce/render/sets.py)

def seg_hits_box(a, b, lo, hi):
    t0, t1 = 0.0, 1.0
    for i in range(3):
        d = b[i] - a[i]
        if abs(d) < 1e-9:
            if a[i] < lo[i] or a[i] > hi[i]:
                return False
            continue
        u0, u1 = (lo[i] - a[i]) / d, (hi[i] - a[i]) / d
        if u0 > u1:
            u0, u1 = u1, u0
        t0, t1 = max(t0, u0), min(t1, u1)
        if t0 > t1:
            return False
    return True


def occluder_blocks(g, cam_pos, target):
    d = [target[i] - cam_pos[i] for i in range(3)]
    n = max(1e-6, sum(v * v for v in d) ** 0.5)
    flat = max(1e-6, (d[0] * d[0] + d[1] * d[1]) ** 0.5)
    side = (-d[1] / flat, d[0] / flat)
    offsets = [(s, z) for s in (0.0, -1.5, 1.5) for z in (0.0, 1.5, 3.0)] if g.get("body") else [(0.0, 0.0)]
    for s, drop in offsets:
        z = max(0.3, target[2] - drop) if drop else target[2]
        aim = (target[0] + side[0] * s, target[1] + side[1] * s, z)
        end = [aim[i] - d[i] / n * 1.2 for i in range(3)]
        if seg_hits_box(cam_pos, end, g["lo"], g["hi"]):
            return True
    return False


def cutaway_hidden(g, cam_pos):
    return sum((cam_pos[i] - g["p"][i]) * g["n"][i] for i in range(3)) < g["margin"]


def hidden_groups(frames, fps, cutaways, occluders):
    """Per frame, the indices of node groups to hide: cutaways first, then occluders (sets.py precompute_shot_hides:
    an occluder that blocks the subject on any frame of a shot stays hidden for that whole shot)."""
    per_cut = set()
    for fr in frames:
        tg = fr["cam"].get("target")
        if tg is None:
            continue
        for gi, g in enumerate(occluders):
            if (gi, fr["cut"]) not in per_cut and occluder_blocks(g, fr["cam"]["pos"], tg):
                per_cut.add((gi, fr["cut"]))
    out = []
    for fr in frames:
        hide = [i for i, g in enumerate(cutaways) if cutaway_hidden(g, fr["cam"]["pos"])]
        hide += [len(cutaways) + gi for gi in range(len(occluders)) if (gi, fr["cut"]) in per_cut]
        out.append(hide)
    return out


# ------------------------------------------------------------------ props and chalk (Blender keyframes, evaluated here)

def _keys_value(keys, f):
    """Blender LINEAR f-curve: constant before the first and after the last key."""
    if f <= keys[0][0]:
        return keys[0][1]
    for (f0, v0), (f1, v1) in zip(keys, keys[1:]):
        if f0 <= f <= f1:
            u = (f - f0) / max(1e-9, f1 - f0)
            return [a + (b - a) * u for a, b in zip(v0, v1)]
    return keys[-1][1]


def prop_track(p, fps, count):
    """-> per frame dict(position, quaternion, scale) in three.js axes for a library prop (sets.prop kind "lib")."""
    x, y, z = p.get("pos", (0, 0, 0))
    sc = p.get("scale", 1.0)
    loc_keys, rot_keys, sc_keys = [], [], []
    for key in p.get("path", []):
        t, px, py, pyaw = key[:4]
        pz = key[4] if len(key) > 4 else z
        pitch = key[5] if len(key) > 5 else 0.0
        f = int(round(t * fps)) + 1
        loc_keys.append((f, [px, py, pz]))
        rot_keys.append((f, [math.radians(pitch), 0.0, math.radians(pyaw)]))
        if len(key) > 6:
            sc_keys.append((f, [key[6]] * 3))
    out = []
    for i in range(count):
        f = i + 1
        loc = _keys_value(loc_keys, f) if loc_keys else [x, y, z]
        rot = _keys_value(rot_keys, f) if rot_keys else [0.0, 0.0, math.radians(p.get("yaw", 0))]
        s = _keys_value(sc_keys, f)[0] if sc_keys else sc
        q = bake_v2.to_threejs_quat(bake_v2.euler_quat(rot, "XYZ"))
        out.append(dict(position=[round(v, 6) for v in bake_v2.to_threejs_vec(loc)], quaternion=bake_v2._xyzw(q),
                        scale=round(s, 6), visible=_visible(p.get("vis"), i / fps)))
    return out


def _visible(vis, t):
    if not vis:
        return True
    v = vis[0][1]
    for tv, val in vis:
        if t + 1e-6 >= tv:
            v = val
    return bool(v)


def chalk_letters(p, fps, count):
    """-> per frame, how many characters of the text are written (sets._chalk: one object per revealed letter count)."""
    txt = str(p["text"])
    shown = [i for i in range(1, len(txt) + 1) if not txt[i - 1].isspace()]
    s0, write = p.get("show", 0.0), p.get("write", 0.5)
    first = max(0, int(round(s0 * fps))) + 1
    vis = [(0 if t <= 0 else int(round(t * fps)) + 1, v) for t, v in p.get("vis") or [(0.0, True)]]
    out = []
    for i in range(count):
        frame, n = i + 1, 0
        showing = ([v for f, v in vis if f <= frame] or [vis[0][1]])[-1]
        for k, letters in enumerate(shown):
            last = k == len(shown) - 1
            keys = [(0, last)]
            if s0 > 0.05:
                on = first + int(round(write * fps * k / len(shown)))
                off = first + int(round(write * fps * (k + 1) / len(shown)))
                keys = [(0, False), (on, True), (off, last)]
            written = [v for f, v in keys if f <= frame][-1]
            if written and showing:
                n = letters
        out.append(n)
    return out


# ------------------------------------------------------------------ sun shadow box per frame

SHADOW_MAP = 2048                  # texels; the player's "preview" quality (fast uses 1024 on the same grid, half-texel snap)


def _norm(v):
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / n for x in v]


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def view_corners(cam, width, height, far_scale=1.5):
    """The camera's view volume as 8 points in three.js axes: near plane and a far plane past the target (Blender axes in,
    lens shift and roll included with a margin), so the shadow box covers the floor between the camera and the subject."""
    pos, tgt = cam["pos"], cam["target"]
    fwd = _norm([t - p for p, t in zip(pos, tgt)])
    upw = [0.0, 0.0, 1.0] if abs(fwd[2]) < 0.99 else [0.0, 1.0, 0.0]
    right = _norm(_cross(fwd, upw))
    up = _cross(right, fwd)
    d = math.sqrt(sum((t - p) ** 2 for p, t in zip(pos, tgt)))
    th = math.tan(math.radians(cam["fov"]) / 2) * 1.15                       # 15 % margin for roll and lens shift
    tw = th * width / height
    out = []
    for dist in (0.1, d * far_scale + 2.0):
        for sx in (-1, 1):
            for sy in (-1, 1):
                p = [pos[i] + fwd[i] * dist + right[i] * sx * tw * dist + up[i] * (sy * th + 2 * cam.get("sy", 0.0)) * dist
                     for i in range(3)]
                p[2] = max(p[2], -0.5)                                       # nothing to shadow below the floor
                out.append(bake_v2.to_threejs_vec(p))
    return out


def shadow_boxes(frames, sun, width, height, map_size=SHADOW_MAP):
    """Per frame, the sun's shadow box in three.js axes and its soft-edge radius in shadow texels.

    The box covers the camera's whole view volume (camera to a little past the subject), measured in the light's own axes
    (the axes three.js gives the shadow camera when it looks along the sun). Its half-size is fixed for a whole shot (the
    largest any frame of the shot needs, 5-18 studs) and its centre is snapped to whole texels, so edges neither crawl nor
    change size inside a shot. Fix1 centred the box on the subject only, so the floor near the camera fell outside it and
    showed no shadow there (the ragged bottom-right edge of frame 80 on the PC). The radius turns Blender's sun disc
    (angle, default 0.06 rad) times a typical occluder height of 3 studs into texels of this box."""
    if sun is None:
        return [None] * len(frames)
    f = _norm(sun["direction"])
    up_hint = [0.0, 1.0, 0.0] if abs(f[1]) < 0.99 else [1.0, 0.0, 0.0]
    right = _norm(_cross(f, up_hint))
    up = _cross(right, f)
    spans, need = [], {}
    for fr in frames:
        pts = view_corners(fr["cam"], width, height)
        xs = [sum(a * b for a, b in zip(p, right)) for p in pts]
        ys = [sum(a * b for a, b in zip(p, up)) for p in pts]
        span = (min(xs), max(xs), min(ys), max(ys))
        spans.append(span)
        half = max(span[1] - span[0], span[3] - span[2]) / 2 + 1.0
        need[fr["cut"]] = max(need.get(fr["cut"], 0.0), half)
    penumbra = max(0.12, float(sun.get("angle") or 0.06) * 3.0)
    out = []
    for fr, (x0, x1, y0, y1) in zip(frames, spans):
        half = min(18.0, max(5.0, math.ceil(need[fr["cut"]] * 2) / 2))
        texel = 2 * half / map_size
        x, y = round((x0 + x1) / 2 / texel) * texel, round((y0 + y1) / 2 / texel) * texel
        t = bake_v2.to_threejs_vec(fr["cam"]["target"])
        z = sum(a * b for a, b in zip(t, f))
        center = [round(right[i] * x + up[i] * y + f[i] * z, 6) for i in range(3)]
        out.append(dict(center=center, half=half, radius=round(min(24.0, max(1.0, penumbra / texel)), 2)))
    return out


# ------------------------------------------------------------------ effects (copied from bounce/render/fx.py)


def _ease(u, curve="out"):
    u = max(0.0, min(1.0, u))
    if curve == "in":
        return u * u
    if curve == "inout":
        return u * u * (3 - 2 * u)
    return 1 - (1 - u) ** 3


def _fx_timeline(e, fps, default):
    f0 = int(round(e["t"] * fps)) + 1
    return f0, max(2, int(round(e.get("dur", default) * fps)))


def effect_frames(v2, pad=2):
    """1-based frames where any picture effect (drawn or not) changes the image, padded by `pad` frames each side.
    Brightness calibration leaves these out: an effect's light is the effect, not the room's exposure."""
    fps, count = v2["timing"]["fps"], len(v2["frames"])
    out = set()
    for e in v2["effects"]:
        if e["kind"] == "sfx":
            continue
        f0, n = _fx_timeline(e, fps, FX_DEFAULT_DUR.get(e["kind"], 1.5))
        out.update(f for f in range(f0 - 1 - pad, f0 + n + 1 + pad) if 1 <= f <= count)
    return sorted(out)


def _floor_ring(e):
    return e.get("plane") != "billboard"


def effect_tracks(v2):
    """-> drawn effects with one value per frame. light_pulse: power in Blender watts (fx.light_pulse's keys at every
    frame); shockwave: [ring scale, emission strength] or None while hidden (fx.shockwave and sets._key_life)."""
    fps, count = v2["timing"]["fps"], len(v2["frames"])
    out = []
    for e in v2["effects"]:
        k = e["kind"]
        x, y, z = e.get("pos", (0, 0, 2))
        if k == "light_pulse":
            f0, n = _fx_timeline(e, fps, 0.9)
            peak = e.get("peak", 600.0) * e.get("intensity", 1.0)
            rise = max(1, int(round(e.get("rise", 0.12) * fps)))
            vals = []
            for f in range(1, count + 1):
                i = f - f0
                if i < -1 or i > n + 1:
                    v = 0.0
                elif i <= n:
                    v = min(1.0, max(0, i) / rise) if i < rise else 1 - _ease((i - rise) / max(1, n - rise), "inout")
                else:
                    v = 0.0
                vals.append(round(peak * max(0.0, v), 4))
            out.append(dict(kind=k, id=e.get("id", ""), color=e.get("color", "#ffd9a0"),
                            position=[round(c, 6) for c in bake_v2.to_threejs_vec((x, y, z))], shadow=bool(e.get("shadow")),
                            energy=vals))
        elif k == "shockwave" and _floor_ring(e):
            f0, n = _fx_timeline(e, fps, 0.7)
            rad = e.get("radius", 4.0) * e.get("scale", 1.0)
            vals = []
            for f in range(1, count + 1):
                i = f - f0
                if 0 <= i <= n:
                    u = i / n
                    vals.append([round(max(0.05, rad * _ease(u, "out")), 5),
                                 round((1 - u) ** 1.6 * RING_PEAK * e.get("intensity", 1.0), 5)])
                else:
                    vals.append(None)
            out.append(dict(kind=k, id=e.get("id", ""), color=e.get("color", "#fff1c8"), inner=RING_INNER,
                            position=[round(c, 6) for c in bake_v2.to_threejs_vec((x, y, e.get("floor", 0.07)))],
                            ring=vals))
    return out


CALIBRATION_DIR = "renderers/threejs/calibration"


def pipeline(profile):
    """Which picture path a calibration was measured on: "plain" (Phase 2, no post effects) or "post" (bloom/grade)."""
    return "post" if profile.get("bloom") or profile.get("grade") or profile.get("dof") else "plain"


def calibration_for(lighting, root=ROOT, pipe="plain"):
    """-> (exposure scale, source) for a lighting preset: a measured match of overall brightness to Blender's frames
    (tools/phase2_benchmark.py calibrate), or (1.0, None) when the preset has never been measured. Never guessed.
    A file measured on another picture path (its "pipeline", default "plain") is still the best scale there is, but the
    source says pipeline_match false: a commercial final needs a calibration measured on its own path."""
    p = Path(root) / CALIBRATION_DIR / ("%s.json" % lighting)
    if not p.is_file():
        return 1.0, None
    data = json.loads(p.read_text(encoding="utf-8"))
    by = data.get("by_pipeline") or {}
    scale = by.get(pipe, data.get("exposure_scale"))
    if not isinstance(scale, (int, float)) or not 0.5 <= scale <= 2.0:
        raise SceneError("%s: exposure_scale %r is outside 0.5-2.0; measure it again" % (p.name, scale))
    measured_on = pipe if pipe in by else data.get("pipeline", "plain")
    models = data.get("lighting_model_by_pipeline") or {}
    model = models.get(pipe) if pipe in by else data.get("lighting_model", 1)
    measured = (data.get("measured_by_pipeline") or {}).get(pipe) if pipe in by else data.get("measured")
    return float(scale), dict(file=Path(CALIBRATION_DIR, p.name).as_posix(), measured=measured,
                              pipeline=measured_on, pipeline_match=measured_on == pipe, lighting_model=model or 1,
                              model_match=(model or 1) == blender_look.LIGHTING_MODEL)


# ------------------------------------------------------------------ the scene

def missing_features(v2, profile=None, look=None, blur=0.0):
    """What this bake asks for that the three.js renderer cannot draw yet (docs/RENDERER_MATRIX.md)."""
    m = []
    for n, c in v2["characters"].items():
        if c["rig"] not in SUPPORTED_RIGS:
            m.append("character %s: rig %s (elbows, knees, foot lift) is drawn only by Blender" % (n, c["rig"]))
        if c.get("style") != "style_02":
            m.append("character %s: style %s has no GLB export yet" % (n, c.get("style")))
        elif c.get("asset_ref") not in glb_assets.ASSETS:
            m.append("character %s: %s is not in the three.js asset registry" % (n, c.get("asset_ref")))
    if v2["scene"]["set"] not in SUPPORTED_SETS:
        m.append("set %s has no GLB export yet" % v2["scene"]["set"])
    for e in v2["effects"]:
        if e["kind"] == "shockwave" and not _floor_ring(e):
            m.append("effect shockwave at %.2f s (%s): the camera-facing ring is not drawn" % (e["t"], e.get("id", "")))
        elif e["kind"] not in SUPPORTED_EFFECTS:
            m.append("effect %s at %.2f s (%s) is not drawn" % (e["kind"], e["t"], e.get("id", "")))
    for p in v2["props"]:
        if p.get("kind") == "lib" and p.get("prop") not in SUPPORTED_PROPS:
            m.append("prop %s has no GLB export yet" % p.get("prop"))
        elif p.get("kind") == "sign" and p.get("style") != "chalk":
            m.append("floating sign %r is not drawn" % p.get("text"))
        elif p.get("kind") not in ("lib", "sign", "frame"):
            m.append("prop kind %s is not drawn" % p.get("kind"))
    for name, items in v2["held"].items():
        for kind, t0, t1 in items:
            m.append("held item %s in %s's hand (%.2f-%.2f s) is not drawn" % (kind, name, t0, t1))
    seen = {}                                     # every frame, not only the first: a belly can grow mid-shot
    for i, fr in enumerate(v2["frames"]):
        for n, st in fr["actors"].items():
            for k in DYNAMIC_ACTOR_FEATURES:
                if st.get(k):
                    first, count = seen.get((n, k), (i + 1, 0))
                    seen[(n, k)] = (first, count + 1)
    for (n, k), (first, count) in sorted(seen.items(), key=lambda kv: (kv[1][0], kv[0])):
        m.append("actor %s: %s is not drawn (frame %d first, %d frame(s))" % (n, k, first, count))
    look = look or {}
    profile = profile or threejs_profiles.resolve("preview")
    if any(px > 0 for _, px in look.get("dof") or []) and not profile["dof"]:
        m.append("depth of field (Blender's automatic focus blur) is not drawn by the %s profile" % profile["name"])
    if blur > 0:
        m.append("motion blur (asked for: %.2f) is not drawn" % blur)
    if look.get("bloom") and not profile["bloom"]:
        m.append("bloom (the soft halo Blender adds around very bright pixels) is not drawn by the %s profile"
                 % profile["name"])
    if (abs(look.get("sat", 1.0) - 1) > 1e-3 or abs(look.get("contrast", 0.0)) > 1e-3
            or any(abs(v) > 1e-4 for v in look.get("lift") or [])) and not profile["grade"]:
        m.append("the colour grade (saturation, contrast, lift) is not drawn by the %s profile" % profile["name"])
    return m


CHALK_FONT_DEFAULT = "assets/fonts/Montserrat-800.ttf"
CHALK_FONT_DIR = "renderers/threejs/out/fonts"          # a copy of a system font Blender would use (never committed)


def text_font_candidates(root=ROOT):
    """The fonts bounce/render/sets_school.text tries, in order (read from its source: it imports bpy)."""
    import ast
    src = (Path(root) / "bounce" / "render" / "sets_school.py").read_text(encoding="utf-8")
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.Call) and getattr(node.func, "attr", None) == "font_paths" and node.args:
            out = []
            for el in node.args[0].elts:
                if isinstance(el, ast.Constant):
                    out.append(el.value)
                elif isinstance(el, ast.Call) and getattr(el.func, "attr", None) == "join":
                    out.append(str(Path(root, *[a.value for a in el.args if isinstance(a, ast.Constant)])))
            return out
    raise SceneError("bounce/render/sets_school.py: the text font list was not found")


def chalk_font(root=ROOT, mode=None):
    """The font Blender writes chalk with on this machine (sets_school.text: the first that exists of its list, which in
    commercial mode is only assets/fonts), as a path the player can load. A system font is copied under the player's
    out/ folder for this machine's renders only; it is never committed or published."""
    import provenance
    import shutil
    mode = mode or provenance.mode_from_env()
    for c in provenance.font_paths(text_font_candidates(root), mode):
        path = Path(c)
        if not path.is_file():
            continue
        try:
            return path.resolve().relative_to(Path(root).resolve()).as_posix()
        except ValueError:
            dest = Path(root) / CHALK_FONT_DIR / path.name
            dest.parent.mkdir(parents=True, exist_ok=True)
            if not dest.is_file() or dest.stat().st_size != path.stat().st_size:
                shutil.copyfile(path, dest)
            return dest.relative_to(Path(root)).as_posix()
    return CHALK_FONT_DEFAULT


def blender_text_scale(font_path):
    """Blender lays text out in units of the font's global bounding-box height (head.yMax - head.yMin), not its em:
    a FONT curve of size 1 has glyphs units_per_em / (yMax - yMin) times an em tall. Measured in Blender 3.6.23:
    Montserrat 800 0.762 (formula 0.7622), Fredoka 0.832 (0.8319). A canvas font size is the em, so the chalk's size is
    multiplied by this. Section 13 on the PC: three.js letters 10-13% wider than Blender's in Arial Bold (0.895)."""
    import struct
    b = Path(font_path).read_bytes()
    for i in range(struct.unpack(">H", b[4:6])[0]):
        tag, _, off, _ = struct.unpack(">4sIII", b[12 + 16 * i:28 + 16 * i])
        if tag == b"head":
            upem = struct.unpack(">H", b[off + 18:off + 20])[0]
            _, ymin, _, ymax = struct.unpack(">hhhh", b[off + 36:off + 44])          # xMin, yMin, xMax, yMax
            return round(upem / float(ymax - ymin), 6)
    raise SceneError("%s has no head table" % font_path)


def scene_look(v2, root=ROOT, look_override=None):
    try:
        return blender_look.look(v2["scene"]["set"], look_override or v2["scene"].get("look"), v2["scene"].get("lighting"), root)
    except blender_look.LookError as e:
        raise SceneError(str(e)) from None


def look_grade(v2, root=ROOT, look_override=None):
    """The Blender look this bake is drawn with (set + bake look + lighting preset): bloom, grade and focus-blur table."""
    return blender_look.grade(scene_look(v2, root, look_override))


def _interp(table, h):
    """blender_render._interp: ((framed height, px), ...) in descending heights."""
    if h >= table[0][0]:
        return table[0][1]
    for (h0, p0), (h1, p1) in zip(table, table[1:]):
        if h >= h1:
            return p0 + (p1 - p0) * (h0 - h) / (h0 - h1)
    return table[-1][1]


def focus_blur(cam, table, width, height, behind=12.0):
    """-> [focus distance, blur scale] for one frame: Blender's automatic f-stop (blender_render.auto_fstop) as a circle of
    confusion in pixels, coc(z) = scale * |1 - focus / z| (thin lens; z = view depth in studs). None = no blur."""
    D = math.dist(cam["pos"], cam["target"])
    hgt = 2 * D * math.tan(math.radians(cam["fov"]) / 2)
    px = _interp(table, hgt)
    if px <= 0.05:
        return None
    f = 12.0 / math.tan(math.radians(cam["fov"]) / 2)
    Dm, Db = D * 1000.0, (D + behind) * 1000.0
    coc_mm = px * (width / 540.0) / height * 24.0
    N = max(0.02, min(64.0, f * f * (Db - Dm) / (coc_mm * Db * max(Dm - f, 1.0))))
    scale = f * f / (N * max(Dm - f, 1.0)) / 24.0 * height
    return [round(D, 5), round(scale, 5)]


def build(v2, res, root=ROOT, allow_missing=False, assets=None, profile=None, look_override=None, blur=0.0):
    if "schema" not in v2:
        v2 = bake_v2.from_v1(v2, root)
    problems = bake_v2.validate(v2, root)
    if problems:
        raise SceneError("the bake is not valid: " + "; ".join(problems[:5]))
    w, h = (int(v) for v in str(res).lower().split("x"))
    profile = profile or threejs_profiles.resolve("preview")
    grade = look_grade(v2, root, look_override)
    missing = missing_features(v2, profile, grade, blur)
    hard = [m for m in missing if m.startswith(("character", "set "))]
    if hard:
        raise SceneError("the three.js renderer cannot draw this bake: " + "; ".join(hard))
    if missing and not allow_missing:
        raise SceneError("the three.js renderer does not draw: " + "; ".join(missing) + ". A diagnostic preview with "
                         "these listed as missing needs --allow-missing (only when the user accepted it).")
    assets = assets or {}
    lighting = v2["scene"].get("lighting")
    if not lighting:
        raise SceneError("the bake names no lighting preset: the three.js renderer draws only a named preset whose lights "
                         "were exported with the set (plan.json \"lighting\")")
    lighting_canon = glb_select.canonical_lighting(lighting, root)
    digests, files = {}, {}

    def need(asset_id):
        kind = glb_assets.ASSETS.get(asset_id, {}).get("kind")
        params = glb_select.expected_params(kind, lighting)
        try:
            found = assets.get(asset_id) or glb_select.select(asset_id, params, root)
        except glb_assets.AssetError as e:
            raise SceneError(str(e)) from None
        glb, side = found
        g = Path(root) / glb if not Path(glb).is_absolute() else Path(glb)
        why = glb_assets.check(g, side)
        if side.get("id") != asset_id:
            why.append("its sidecar is for %r" % side.get("id"))
        if kind == "set" and side.get("lighting") != lighting_canon:      # never another preset's lights
            why.append("its lights were exported for preset %r, this bake asks for %r" % (side.get("lighting"), lighting))
        if why:
            raise SceneError("%s is not usable: %s" % (asset_id, "; ".join(why)))
        digests[asset_id] = glb_select.sidecar_digest(glb, side)
        files[asset_id] = glb
        try:
            return Path(g).resolve().relative_to(Path(root).resolve()).as_posix(), side
        except ValueError:
            raise SceneError("%s must be inside the repository (the player reads files from there)" % g) from None

    fps, count = v2["timing"]["fps"], len(v2["frames"])
    chars = {}
    for n, c in v2["characters"].items():
        glb, side = need(c["asset_ref"])
        chars[n] = dict(glb=glb, skin=side.get("skin"), key=side["key"])
    set_glb, set_side = need("set:%s" % v2["scene"]["set"])
    groups = [g["nodes"] for g in set_side.get("cutaways", [])] + [g["nodes"] for g in set_side.get("occluders", [])]
    hides = hidden_groups(v2["frames"], fps, set_side.get("cutaways", []), set_side.get("occluders", []))
    props, chalk = [], []
    for p in v2["props"]:
        if p.get("kind") == "lib" and p.get("prop") in SUPPORTED_PROPS:
            glb, side = need("prop:%s" % p["prop"])
            props.append(dict(name=p.get("name") or p["prop"], glb=glb, key=side["key"], track=prop_track(p, fps, count)))
        elif p.get("kind") == "sign" and p.get("style") == "chalk":
            x, y, z = p["pos"]
            chalk.append(dict(text=str(p["text"]), position=list(bake_v2.to_threejs_vec((x, y, z))),
                              size=1.15 * p.get("size", 1.0), max_width=p.get("max_width", 7.6),
                              color=p.get("color", "#facc15"), letters=chalk_letters(p, fps, count)))
    sun = next((L for L in set_side.get("lights", []) if L.get("type") == "sun"), None)
    if sun is not None and len(sun.get("direction") or []) != 3:
        raise SceneError("the set's sun light has no direction in its sidecar: export the set again")
    boxes = shadow_boxes(v2["frames"], sun, w, h, map_size=profile["shadow"])
    exposure_scale, calibration = calibration_for(lighting_canon, root, pipeline(profile))
    world = dict(set_side.get("world", {}))
    light = blender_look.world_light(scene_look(v2, root, look_override), world)
    world.update(ambient=light["ambient"], exposure=light["exposure"], lighting_model=light["model"],
                 sources=dict(ambient=light["ambient_source"], exposure=light["exposure_source"]))
    use_dof = profile["dof"] and any(px > 0 for _, px in grade["dof"])
    frames = []
    for i in range(count):
        f = bake_v2.threejs_frame(v2, i)
        f["camera"]["view_offset"] = [round(v, 4) for v in bake_v2.threejs_view_offset(f["camera"]["shift"], w, h)]
        f["hide"] = hides[i]
        f["shadow"] = boxes[i]
        if use_dof:
            f["dof"] = focus_blur(v2["frames"][i]["cam"], grade["dof"], w, h)
        frames.append(f)
    magic = []
    for e in v2["effects"]:
        if e["kind"] in threejs_fx.KINDS:
            for part in threejs_fx.tracks(e, fps, count):
                part["id"] = e.get("id", "")
                magic.append(part)
    render = dict(profile)
    render["shadow_map"] = profile["shadow"]
    font = chalk_font(root) if chalk else None
    if font:
        k = blender_text_scale(Path(root) / font)
        for c in chalk:
            c["size"], c["em_scale"] = round(c["size"] * k, 6), k
    return dict(schema=SCHEMA, version=5, width=w, height=h, fps=fps, frame_count=count, shadow_map=profile["shadow"],
                render=render, grade=dict(grade, bloom=grade["bloom"] if profile["bloom"] else None,
                                          enabled=bool(profile["grade"])), magic=magic,
                source=v2.get("source", {}), characters=chars, textures=[t["ref"] for t in v2["textures"]],
                set=dict(name=v2["scene"]["set"], glb=set_glb, key=set_side["key"], lighting=v2["scene"]["lighting"],
                         lights=set_side.get("lights", []), world=world, groups=groups,
                         exposure_scale=exposure_scale, calibration=calibration),
                props=props, chalk=chalk, chalk_font=font, effects=effect_tracks(v2), effect_frames=effect_frames(v2), missing=missing,
                assets=dict(sorted(digests.items())), asset_files=dict(sorted(files.items())), frames=frames)


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("bake")
    ap.add_argument("out")
    ap.add_argument("--res", default="540x960")
    ap.add_argument("--allow-missing", action="store_true")
    a = ap.parse_args(argv)
    with open(a.bake, encoding="utf-8") as f:
        data = json.load(f)
    try:
        scene = build(data, a.res, allow_missing=a.allow_missing)
    except (SceneError, bake_v2.BakeError, glb_assets.AssetError) as e:
        print("three.js scene refused: %s" % e, file=sys.stderr)
        return 1
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(scene, separators=(",", ":")))
    print("three.js scene: %d frames, %d missing feature(s) -> %s" % (scene["frame_count"], len(scene["missing"]), a.out))
    for m in scene["missing"]:
        print("  missing:", m)
    return 0


if __name__ == "__main__":
    sys.exit(main())
