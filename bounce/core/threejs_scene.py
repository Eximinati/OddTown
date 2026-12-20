"""Everything the three.js player draws for one bake, decided in Python (no animation or story logic in JavaScript).

    python bounce/core/threejs_scene.py <bake.json> <out.json> --res 540x960 [--allow-missing] [--assets <cache dir>]

Input: a Bake v2 file (a v1 bake is converted) and the GLB sidecars in renderers/threejs/assets/cache. Output: one JSON
file the player reads once; frame N is drawn by setting the values stored for N (deterministic: same input, same bytes).

Per frame: actors (bake_v2.threejs_frame: positions, Y-up quaternions, visibility, face picture), the camera (quaternion,
vertical fov, lens shift as a setViewOffset in pixels), which wall groups are cut away and which occluding props are hidden
(the same rules as bounce/render/sets.py, reimplemented here because sets.py needs Blender; tests compare the two), the
pizza-box path (Blender keys, linear between them), and how many chalk letters are written.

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
import glb_assets  # noqa: E402

SCHEMA = "oddtown.threejs_scene"
SUPPORTED_RIGS = {"R6-6joint"}
SUPPORTED_SETS = {"classroom"}
SUPPORTED_PROPS = {"pizza_box"}
SUPPORTED_EFFECTS = {"sfx"}                 # sound only: handled by the existing post step, nothing to draw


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


def shadow_boxes(frames, sun_dir, width, height, map_size=SHADOW_MAP):
    """Per frame, the sun's shadow box in three.js axes: a centre on the camera's target and a half-size that covers what the
    shot sees. The half-size is fixed for a whole shot and the centre snapped to whole shadow texels in the light's own
    axes (the axes three.js gives the shadow camera when it looks along the sun), so shadow edges do not crawl or change
    size inside a shot. One 2048 map over a fixed 36x36-stud room gave jagged floor shadows in close shots (PC run, frame 80)."""
    if sun_dir is None:
        return [None] * len(frames)
    f = _norm(sun_dir)
    up_hint = [0.0, 1.0, 0.0] if abs(f[1]) < 0.99 else [1.0, 0.0, 0.0]
    right = _norm(_cross(f, up_hint))
    up = _cross(right, f)
    aspect = width / height
    reach = {}
    for fr in frames:
        c = fr["cam"]
        d = math.sqrt(sum((t - p) ** 2 for p, t in zip(c["pos"], c["target"])))
        half_h = d * math.tan(math.radians(c["fov"]) / 2)
        need = 1.25 * max(half_h, half_h * aspect) + 2.0       # the framed area plus feet and the shadows they throw
        reach[fr["cut"]] = max(reach.get(fr["cut"], 0.0), need)
    out = []
    for fr in frames:
        half = min(18.0, max(5.0, math.ceil(reach[fr["cut"]] * 2) / 2))
        texel = 2 * half / map_size
        t = bake_v2.to_threejs_vec(fr["cam"]["target"])
        x, y, z = (sum(a * b for a, b in zip(t, axis)) for axis in (right, up, f))
        x, y = round(x / texel) * texel, round(y / texel) * texel
        center = [round(right[i] * x + up[i] * y + f[i] * z, 6) for i in range(3)]
        out.append(dict(center=center, half=half))
    return out


# ------------------------------------------------------------------ the scene

def missing_features(v2):
    """What this bake asks for that the three.js renderer cannot draw yet (docs/RENDERER_MATRIX.md)."""
    m = []
    for n, c in v2["characters"].items():
        if c["rig"] not in SUPPORTED_RIGS:
            m.append("character %s: rig %s (elbows, knees, foot lift) is drawn only by Blender" % (n, c["rig"]))
        if c.get("style") != "style_02":
            m.append("character %s: style %s has no GLB export yet" % (n, c.get("style")))
    if v2["scene"]["set"] not in SUPPORTED_SETS:
        m.append("set %s has no GLB export yet" % v2["scene"]["set"])
    for e in v2["effects"]:
        if e["kind"] not in SUPPORTED_EFFECTS:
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
    for fr in v2["frames"][:1]:
        for n, st in fr["actors"].items():
            for k in ("bug", "girth", "hole"):
                if st.get(k):
                    m.append("actor %s: %s is not drawn" % (n, k))
    m.append("depth of field and motion blur are not drawn (Blender preview uses blur 0 and auto depth of field)")
    return m


def build(v2, res, root=ROOT, allow_missing=False, assets=None):
    if "schema" not in v2:
        v2 = bake_v2.from_v1(v2, root)
    problems = bake_v2.validate(v2, root)
    if problems:
        raise SceneError("the bake is not valid: " + "; ".join(problems[:5]))
    w, h = (int(v) for v in str(res).lower().split("x"))
    missing = missing_features(v2)
    hard = [m for m in missing if m.startswith(("character", "set "))]
    if hard:
        raise SceneError("the three.js renderer cannot draw this bake: " + "; ".join(hard))
    if missing and not allow_missing:
        raise SceneError("the three.js renderer does not draw: " + "; ".join(missing) + ". A diagnostic preview with "
                         "these listed as missing needs --allow-missing (only when the user accepted it).")
    assets = assets or {}

    def need(asset_id):
        found = assets.get(asset_id) or glb_assets.latest(asset_id, root)
        if not found:
            raise SceneError("no GLB export of %s in %s: run the Blender export first (tools/export_glb.py)"
                             % (asset_id, glb_assets.CACHE_DIR))
        glb, side = found
        g = Path(root) / glb if not Path(glb).is_absolute() else Path(glb)
        why = glb_assets.check(g, side)
        if why:
            raise SceneError("%s is not usable: %s" % (asset_id, "; ".join(why)))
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
    boxes = shadow_boxes(v2["frames"], sun["direction"] if sun else None, w, h)
    frames = []
    for i in range(count):
        f = bake_v2.threejs_frame(v2, i)
        f["camera"]["view_offset"] = [round(v, 4) for v in bake_v2.threejs_view_offset(f["camera"]["shift"], w, h)]
        f["hide"] = hides[i]
        f["shadow"] = boxes[i]
        frames.append(f)
    return dict(schema=SCHEMA, version=2, width=w, height=h, fps=fps, frame_count=count, shadow_map=SHADOW_MAP,
                source=v2.get("source", {}), characters=chars, textures=[t["ref"] for t in v2["textures"]],
                set=dict(name=v2["scene"]["set"], glb=set_glb, key=set_side["key"], lighting=v2["scene"]["lighting"],
                         lights=set_side.get("lights", []), world=set_side.get("world", {}), groups=groups),
                props=props, chalk=chalk, missing=missing, frames=frames)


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
