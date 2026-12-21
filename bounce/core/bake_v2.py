"""Bake v2: the portable, versioned per-frame contract that both renderers read (pure Python, no Blender).

Bake v1 (`Scene.bake()` + face_state.apply, written by bounce/run.py) stays exactly as it is: Blender reads it and the
segment cache hashes its bytes, so nothing about existing clips changes. Bake v2 is made FROM a v1 bake and converts
back to the identical v1 dict, so a v2 file can drive Blender too (`load()` accepts either version).

    python bounce/core/bake_v2.py export <bake.json> <out.v2.json> [--clip NAME --segment N --first-frame F]
    python bounce/core/bake_v2.py check <file.json> [--files]     # validate; --files also needs every referenced file

What v2 adds over v1 (spec: docs/BAKE_V2.md):
  - schema + version, declared coordinates and units, timing block
  - no machine-specific paths: face pictures become repo-relative refs in one de-duplicated texture table,
    each with its structured state (expression, intensity, gaze, blink, mouth, accent)
  - characters with style, rig type and identity record, and an asset table with provenance (manifest) ids
  - strict validation: unknown fields, unknown sets, props, effects or lighting are refused, never dropped
"""
import ast
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import styles  # noqa: E402

SCHEMA, VERSION = "oddtown.bake", 2

# Everything below is the v1 vocabulary. A v1 key that is not listed is refused (never silently dropped).
V1_TOP = ("name", "fps", "set", "frames", "look", "lighting", "joint_order", "actors", "captions", "effects", "props",
          "events", "held", "face_states", "wardrobe")
V1_FRAME = ("t", "actors", "cam", "cut")
V1_ACTOR = ("loc", "yaw", "joints", "face", "vis", "scale", "girth", "bug")
V1_CAM = ("pos", "target", "roll", "fov", "sx", "sy")
PASSTHROUGH = ("captions", "effects", "props", "events", "held")
OPTIONAL = ("wardrobe",)      # written only when present: {actor: outfit variant} (Phase 3B), so older bakes are unchanged       # scene data both renderers read as written
JOINTS = ("Torso", "Head", "Left Arm", "Right Arm", "Left Leg", "Right Leg",
          "Left Elbow", "Right Elbow", "Left Knee", "Right Knee")            # elbows/knees: jointed-10 rigs only
EULER_MODES = ("XYZ", "XZY", "YXZ", "YZX", "ZXY", "ZYX")

COORDS = {
    "system": "blender",
    "handedness": "right",
    "up": "+Z",
    "units": "stud",
    "actor_yaw": "radians about +Z; yaw 0 faces +Y, forward = (-sin yaw, cos yaw, 0)",
    "joint_rotation": "radians, Blender euler in joint_order mode, local to the parent (torso)",
    "actor_position": "feet base; the renderer places the root at (x, y, z * scale) with uniform scale",
    "camera": "pos/target in studs; roll, fov in degrees; fov is VERTICAL; shift sx, sy as Blender shift",
    "camera_look": "camera looks along its local -Z with local +Y up (Blender and three.js agree)",
    "frame_numbers": "renderer frame = index + 1 (Blender is 1-based)",
}
THREEJS = {
    "position": "(x, y, z) blender -> (x, z, -y) three.js",
    "basis": "C = rotation of -90 degrees about X; a rotation R becomes C R C^-1",
    "euler_order": {"XYZ": "ZYX", "XZY": "YZX", "YXZ": "ZXY", "YZX": "XZY", "ZXY": "YXZ", "ZYX": "XYZ"},
    "reference": "bounce/core/bake_v2.py threejs_frame()",
}
_WIN_ABS = re.compile(r"^(?:[A-Za-z]:[\\/]|\\\\)")


class BakeError(ValueError):
    """Invalid or unsupported bake data. The message says what is wrong and what to do."""


# ------------------------------------------------------------------ registries (read without running Blender code)

def _literal(path, name):
    """Value of a top-level `NAME = <literal>` in a source file, read with ast (the file is never executed)."""
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise KeyError(name)


def lighting_names(root=ROOT):
    """Preset names and aliases of bounce/render/lighting_presets.py (which imports bpy, so it is parsed, not imported)."""
    path = os.path.join(root, "bounce", "render", "lighting_presets.py")
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    names = set()
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        for t in node.targets:
            if isinstance(t, ast.Name) and t.id in ("PRESETS", "ALIASES") and isinstance(node.value, ast.Dict):
                names.update(k.value for k in node.value.keys if isinstance(k, ast.Constant))
            if isinstance(t, ast.Subscript) and isinstance(t.value, ast.Name) and t.value.id == "PRESETS" \
                    and isinstance(t.slice, ast.Constant):
                names.add(t.slice.value)
    return names


def effect_kinds(root=ROOT):
    """Visual effect kinds the Blender renderer builds (render/sets.py build_effects + render/fx.py KINDS)."""
    return {"dust", "sparkle", "impact"} | set(_literal(os.path.join(root, "bounce", "render", "fx.py"), "KINDS"))


AUDIO_EFFECTS = {"sfx"}                                      # mixed by bounce/tools/foley.py; no picture
PROP_KINDS = {"sign", "frame", "lib", "model", "bus", "turkey"}  # render/sets.py prop()


# ------------------------------------------------------------------ portable paths

def portable_ref(path, root=ROOT):
    """A file path from a v1 bake -> repo-relative POSIX ref. Works for Windows and Linux paths on either system.
    A path outside the project, or one that climbs out of it, is refused."""
    s = str(path)
    root_s = str(root).replace("\\", "/").rstrip("/")
    norm = s.replace("\\", "/")
    windows = bool(_WIN_ABS.match(s)) or bool(_WIN_ABS.match(str(root)))
    if norm.startswith("/") or _WIN_ABS.match(s):
        a, b = (norm.lower(), root_s.lower()) if windows else (norm, root_s)
        if not a.startswith(b + "/"):
            raise BakeError("%s is outside the project %s: a bake may only reference files inside the project "
                            "(regenerate the bake on this machine)" % (s, root))
        norm = norm[len(root_s) + 1:]
    parts = [p for p in norm.split("/") if p not in ("", ".")]
    if not parts or ".." in parts:
        raise BakeError("%r is not a usable project-relative file reference" % s)
    return "/".join(parts)


def check_ref(ref):
    """None when `ref` is a clean repo-relative POSIX path, else the problem."""
    if not isinstance(ref, str) or not ref:
        return "file reference must be a non-empty string"
    if "\\" in ref or ref.startswith("/") or _WIN_ABS.match(ref) or ":" in ref.split("/")[0]:
        return "%r is machine-specific: use a project-relative path with / separators" % ref
    if any(p in ("", ".", "..") for p in ref.split("/")):
        return "%r must not contain empty, '.' or '..' parts" % ref
    return None


def resolve_ref(ref, root=ROOT):
    why = check_ref(ref)
    if why:
        raise BakeError(why)
    return os.path.join(str(root), *ref.split("/"))


# ------------------------------------------------------------------ v1 -> v2

def _rig_of(avatar, root):
    p = styles.parse(avatar)
    if not p:
        return None, None
    rec_path = styles.record_path(avatar, root)
    try:
        with open(rec_path, encoding="utf-8") as f:
            rec = json.load(f)
    except (OSError, ValueError) as e:
        raise BakeError("character %r: identity record %s could not be read (%s)" % (avatar, rec_path, e)) from None
    return rec, rec.get("body", {}).get("rig")


def _manifest_ids(rel, root, cache={}):
    """Manifest asset ids that cover a project file (provenance references; the commercial gate checks them live)."""
    key = str(root)
    if key not in cache:
        try:
            import provenance
            cache[key] = provenance.Manifest(root=root, path=os.path.join(str(root), "assets", "manifest.json"))
        except Exception:                                  # noqa: BLE001  (no manifest: references stay empty)
            cache[key] = None
    man = cache[key]
    return sorted({e["asset_id"] for e in man.find(rel, unpinned=True)}) if man else []


def _face_state(text):
    emotion, intensity, gaze, blink, mouth, accent = text.split("|")
    return dict(emotion=emotion, intensity=float(intensity), gaze=gaze, blink=blink, mouth=mouth,
                accent=None if accent == "None" else accent)


def from_v1(data, root=ROOT, clip=None, segment=None, first_frame=None):
    """v1 bake dict -> v2 dict. Raises BakeError for anything v2 cannot carry faithfully."""
    if not isinstance(data, dict):
        raise BakeError("a bake must be a JSON object")
    if data.get("schema") is not None:
        raise BakeError("this is already a v%s bake" % data.get("version"))
    unknown = sorted(set(data) - set(V1_TOP))
    if unknown:
        raise BakeError("bake v1 field(s) %s are not part of the v2 contract yet: add them to bounce/core/bake_v2.py "
                        "and docs/BAKE_V2.md before exporting" % ", ".join(unknown))
    need = [k for k in ("name", "fps", "set", "frames", "actors", "joint_order") if k not in data]
    if need:
        raise BakeError("bake v1 is missing %s: bake it again with this checkout (python make_video.py preview <clip> "
                        "--list-changes bakes without drawing)" % ", ".join(need))
    frames, fps = data["frames"], data["fps"]
    names = list(data["actors"])
    textures, tex_index, assets = [], {}, {}

    def asset(kind, aid, ref=None):
        key = kind + ":" + aid
        if key not in assets:
            entry = dict(id=key, kind=kind)
            if ref:
                entry["ref"] = ref
                entry["provenance"] = _manifest_ids(ref, root)
            assets[key] = entry
        return key

    characters = {}
    for name, avatar in data["actors"].items():
        rec, rig = _rig_of(avatar, root)
        ch = dict(asset=avatar, style=styles.style_of(avatar), rig=rig or "legacy-r6")
        if rec is not None:
            ch["record"] = portable_ref(styles.record_path(avatar, root), root)
            outfit = (data.get("wardrobe") or {}).get(name)
            if outfit:                                  # Phase 3B: one GLB per outfit variant ("s02:elio@date")
                ch["outfit"] = outfit
            ch["asset_ref"] = asset("character", avatar + ("@" + outfit if outfit else ""), ch["record"])
            import provenance                               # the manifest ids the character loader really builds
            assets[ch["asset_ref"]]["provenance"] = sorted(provenance.record_ids(rec))
        else:
            ch["asset_ref"] = asset("legacy_avatar", str(avatar))
        characters[name] = ch

    states = data.get("face_states") or {}
    for name, seq in states.items():
        if name not in characters or len(seq) != len(frames):
            raise BakeError("face_states for %r do not match the bake's characters or frame count" % name)

    out_frames = []
    for i, fr in enumerate(frames):
        extra = sorted(set(fr) - set(V1_FRAME))
        if extra:
            raise BakeError("frame %d: unsupported field(s) %s" % (i, ", ".join(extra)))
        cam_extra = sorted(set(fr["cam"]) - set(V1_CAM))
        if cam_extra:
            raise BakeError("frame %d camera: unsupported field(s) %s" % (i, ", ".join(cam_extra)))
        acts = {}
        for name, st in fr["actors"].items():
            extra = sorted(set(st) - set(V1_ACTOR))
            if extra:
                raise BakeError("frame %d, %s: unsupported field(s) %s" % (i, name, ", ".join(extra)))
            a = {k: st[k] for k in V1_ACTOR if k in st}
            face = st.get("face")
            if face is not None:
                if name in states:                          # composed Style 02 picture: a portable ref + its state
                    ref, kind, state = portable_ref(face, root), "face", _face_state(states[name][i])
                else:                                       # legacy avatar face: a name from the shared face folder
                    if not isinstance(face, str) or os.path.isabs(face) or "/" in face or "\\" in face:
                        raise BakeError("frame %d, %s: legacy face %r is not a plain face name" % (i, name, face))
                    ref, kind, state = face, "legacy_face", None
                key = (name, kind, ref, json.dumps(state, sort_keys=True))   # intensities 0.5 and 0.6 share
                if key not in tex_index:                                       # one picture: two entries, one ref
                    tex_index[key] = len(textures)
                    t = dict(character=name, kind=kind, ref=ref)
                    if state is not None:
                        t["state"] = state
                    textures.append(t)
                a["face"] = tex_index[key]
            acts[name] = a
        out_frames.append(dict(t=fr["t"], cut=fr["cut"], cam=dict(fr["cam"]), actors=acts))

    asset("set", data["set"], _set_ref(data["set"], root))
    if data.get("lighting"):
        asset("lighting", data["lighting"])
    for p in data.get("props", []):
        if p.get("kind") == "lib":
            asset("prop", p.get("prop", "?"))
    for t in textures:                                  # one asset per character's generated face pictures
        if t["kind"] == "face":
            folder = t["ref"].rsplit("/", 1)[0] + "/"
            key = "face_textures:" + t["character"]
            if key not in assets:
                assets[key] = dict(id=key, kind="face_textures", ref=folder, provenance=_manifest_ids(t["ref"], root))
            t["asset_ref"] = key

    timing = dict(fps=fps, frame_count=len(frames), duration_s=round(len(frames) / fps, 6), first_frame=1)
    source = dict(bake_version=1, name=data["name"])
    if clip is not None:
        source["clip"] = clip
    if segment is not None:
        source["segment"] = segment
    if first_frame is not None:
        timing["clip_first_frame"] = first_frame
        timing["clip_start_s"] = round(first_frame / fps, 6)
    scene = dict(set=data["set"], look=data.get("look"), lighting=data.get("lighting"))
    v2 = dict(schema=SCHEMA, version=VERSION, source=source, coords=COORDS, threejs=THREEJS, timing=timing,
              scene=scene, joint_order=data["joint_order"], characters=characters,
              assets=sorted(assets.values(), key=lambda e: e["id"]), textures=textures, frames=out_frames,
              **{k: data.get(k, [] if k != "held" else {}) for k in PASSTHROUGH},
              **{k: data[k] for k in OPTIONAL if k in data})
    problems = validate(v2, root)
    if problems:
        raise BakeError("the exported bake does not validate:\n  - " + "\n  - ".join(problems[:10]))
    return v2


def _set_ref(set_name, root):
    base = set_name[:-6] if set_name.endswith("_night") else set_name
    rel = "bounce/render/setlib/%s.py" % base
    return rel if os.path.isfile(os.path.join(str(root), *rel.split("/"))) else None


# ------------------------------------------------------------------ v2 -> v1 (Blender, backward compatible)

def to_v1(v2, root=ROOT):
    """v2 -> the v1 dict Blender reads (face refs become this machine's absolute paths). Exact inverse of from_v1."""
    problems = validate(v2, root)
    if problems:
        raise BakeError("bake v2 is not valid:\n  - " + "\n  - ".join(problems[:10]))
    tex = v2["textures"]
    frames = []
    for fr in v2["frames"]:
        acts = {}
        for name, st in fr["actors"].items():
            a = {}
            for k in V1_ACTOR:
                if k not in st:
                    continue
                if k == "face" and st[k] is not None:
                    t = tex[st[k]]
                    a[k] = os.path.normpath(resolve_ref(t["ref"], root)) if t["kind"] == "face" else t["ref"]
                else:
                    a[k] = st[k]
            acts[name] = a
        frames.append(dict(t=fr["t"], actors=acts, cam=fr["cam"], cut=fr["cut"]))
    out = dict(name=v2["source"]["name"], fps=v2["timing"]["fps"], set=v2["scene"]["set"], frames=frames)
    for k in ("look", "lighting"):
        if v2["scene"].get(k):
            out[k] = v2["scene"][k]
    out.update(joint_order=v2["joint_order"], actors={n: c["asset"] for n, c in v2["characters"].items()})
    out.update({k: v2[k] for k in PASSTHROUGH})
    out.update({k: v2[k] for k in OPTIONAL if k in v2})
    styled = [n for n, c in v2["characters"].items() if c["rig"] != "legacy-r6" and styles.parse(c["asset"])]
    face_states = {}
    for n in styled:
        seq = []
        for fr in v2["frames"]:
            idx = fr["actors"][n].get("face")
            if idx is None or "state" not in tex[idx]:
                break
            s = tex[idx]["state"]
            seq.append("|".join(str(v) for v in (s["emotion"], s["intensity"], s["gaze"], s["blink"], s["mouth"],
                                                   s["accent"])))
        else:
            face_states[n] = seq
    if face_states:
        out["face_states"] = face_states
    return out


def load(source, root=ROOT):
    """Bytes, str or dict of a v1 or v2 bake -> the v1 dict Blender reads. A v1 bake is returned untouched."""
    data = json.loads(source) if isinstance(source, (bytes, str)) else source
    if not isinstance(data, dict):
        raise BakeError("a bake must be a JSON object")
    if "schema" not in data and "version" not in data:
        return data                                      # v1: what bounce/run.py has always written
    if data.get("schema") != SCHEMA:
        raise BakeError("unknown bake schema %r (expected %r)" % (data.get("schema"), SCHEMA))
    if data.get("version") != VERSION:
        raise BakeError("bake version %r is not supported by this checkout (supports 1 and %d): update OddTown"
                        % (data.get("version"), VERSION))
    return to_v1(data, root)


def verify_against_v1(v2, v1, root=ROOT, tol=0.0):
    """Frame-by-frame check that a v2 bake carries exactly the animation of a v1 bake. -> dict of counts per category
    (frames, timing, presence, transforms, joints, faces, camera, cuts, scene) and a list of mismatches (empty = equal).
    tol=0 demands identical numbers; a small tol compares data regenerated on another machine."""
    bad, counts = [], dict(frames=0, timing=0, presence=0, transforms=0, joints=0, expressions=0, camera=0, cuts=0)

    def same(a, b):
        if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
            return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
        if _num(a) and _num(b):
            return abs(a - b) <= tol
        return a == b

    states = v1.get("face_states") or {}
    if v2["timing"]["fps"] != v1["fps"] or len(v2["frames"]) != len(v1["frames"]):
        return counts, ["fps or frame count differs: v2 %s/%d, v1 %s/%d" % (v2["timing"]["fps"], len(v2["frames"]),
                                                                           v1["fps"], len(v1["frames"]))]
    for i, (a, b) in enumerate(zip(v2["frames"], v1["frames"])):
        counts["frames"] += 1
        w = "frame %d" % (i + 1)
        counts["timing"] += 1
        if not same(a["t"], b["t"]):
            bad.append(w + ": time")
        counts["cuts"] += 1
        if a["cut"] != b["cut"]:
            bad.append(w + ": cut")
        counts["camera"] += 1
        if not all(same(a["cam"][k], b["cam"][k]) for k in V1_CAM):
            bad.append(w + ": camera")
        counts["presence"] += 1
        if set(a["actors"]) != set(b["actors"]) or any(a["actors"][n]["vis"] != b["actors"][n]["vis"] for n in b["actors"]):
            bad.append(w + ": character presence or visibility")
            continue
        for n, sb in b["actors"].items():
            sa = a["actors"][n]
            counts["transforms"] += 1
            if not (same(sa["loc"], sb["loc"]) and same(sa["yaw"], sb["yaw"])
                    and all(same(sa.get(k), sb.get(k)) for k in ("scale", "girth", "bug"))):
                bad.append("%s, %s: position, yaw or body scale" % (w, n))
            counts["joints"] += len(sb["joints"])
            if set(sa["joints"]) != set(sb["joints"]) or not all(same(sa["joints"][j], sb["joints"][j]) for j in sb["joints"]):
                bad.append("%s, %s: joint rotations" % (w, n))
            counts["expressions"] += 1
            fa, fb = sa.get("face"), sb.get("face")
            if (fa is None) != (fb is None):
                bad.append("%s, %s: face present in one bake only" % (w, n))
            elif fb is not None:
                t = v2["textures"][fa]
                ref = portable_ref(fb, root) if t["kind"] == "face" else fb
                state = _face_state(states[n][i]) if n in states else None
                if t["ref"] != ref or t.get("state") != state:
                    bad.append("%s, %s: face picture or expression state" % (w, n))
    scene_ok = (v2["scene"]["set"] == v1["set"] and v2["scene"].get("lighting") == v1.get("lighting")
                and v2["joint_order"] == v1["joint_order"] and all(v2[k] == v1.get(k, v2[k]) for k in PASSTHROUGH))
    if not scene_ok:
        bad.append("scene: set, lighting, joint order, props, effects, captions, events or held items differ")
    return counts, bad


# ------------------------------------------------------------------ validation

def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _vec(v, n=3):
    return isinstance(v, (list, tuple)) and len(v) == n and all(_num(x) for x in v)


V2_TOP = {"schema", "version", "source", "coords", "threejs", "timing", "scene", "joint_order", "characters", "assets",
          "textures", "frames"} | set(PASSTHROUGH) | set(OPTIONAL)


def validate(v2, root=ROOT, check_files=False):
    """-> list of problems (empty = valid). Each message names the place and what to do."""
    P = []
    if not isinstance(v2, dict):
        return ["a bake must be a JSON object"]
    if v2.get("schema") != SCHEMA or v2.get("version") != VERSION:
        return ["not an %s v%d bake (schema %r, version %r)" % (SCHEMA, VERSION, v2.get("schema"), v2.get("version"))]
    missing = sorted(V2_TOP - set(OPTIONAL) - set(v2))
    if missing:
        return ["missing field(s): %s" % ", ".join(missing)]
    extra = sorted(set(v2) - V2_TOP)
    if extra:
        P.append("unsupported field(s) %s: this checkout cannot render them; update OddTown" % ", ".join(extra))
    if v2["coords"].get("system") != "blender" or v2["coords"].get("up") != "+Z" or v2["coords"].get("units") != "stud":
        P.append("coords must be the Blender Z-up stud system declared in docs/BAKE_V2.md")
    tm, frames = v2["timing"], v2["frames"]
    fps = tm.get("fps")
    if not isinstance(fps, int) or isinstance(fps, bool) or not 1 <= fps <= 240:
        return P + ["timing.fps must be a whole number from 1 to 240 (got %r)" % (fps,)]
    if not isinstance(frames, list) or not frames:
        return P + ["frames must be a non-empty list"]
    if tm.get("frame_count") != len(frames):
        P.append("timing.frame_count %r does not match the %d frames" % (tm.get("frame_count"), len(frames)))
    if not _num(tm.get("duration_s")) or abs(tm["duration_s"] - len(frames) / fps) > 1e-5:
        P.append("timing.duration_s must be frame_count / fps (%.6f)" % (len(frames) / fps))
    if tm.get("first_frame") != 1:
        P.append("timing.first_frame must be 1 (renderer frames are 1-based)")
    jo = v2["joint_order"]
    if not isinstance(jo, dict) or any(k not in JOINTS or v not in EULER_MODES for k, v in jo.items()):
        P.append("joint_order must map joint names %s to Blender euler modes %s" % (", ".join(JOINTS), "/".join(EULER_MODES)))
    chars = v2["characters"]
    if not isinstance(chars, dict) or not chars and any(fr.get("actors") for fr in frames):
        P.append("characters must name every actor")
        chars = {}
    for n, c in chars.items():
        if not isinstance(c, dict) or not isinstance(c.get("asset"), str):
            P.append("character %r: asset id missing" % n)
            continue
        if ":" in c["asset"] and not styles.parse(c["asset"]):
            P.append("character %r: unknown studio style in %r (bounce/core/styles.py)" % (n, c["asset"]))
        if c.get("rig") not in ("R6-6joint", "jointed-10", "legacy-r6") and not (c.get("rig") or "").startswith(("R6", "jointed")):
            P.append("character %r: unknown rig %r" % (n, c.get("rig")))
        if "record" in c:
            why = check_ref(c["record"])
            if why:
                P.append("character %r record: %s" % (n, why))
            elif check_files and not os.path.isfile(resolve_ref(c["record"], root)):
                P.append("character %r: identity record %s is missing" % (n, c["record"]))
    tex = v2["textures"]
    if not isinstance(tex, list):
        P.append("textures must be a list")
        tex = []
    for i, t in enumerate(tex):
        if not isinstance(t, dict) or t.get("character") not in chars:
            P.append("texture %d: character missing or unknown" % i)
            continue
        if t.get("kind") == "face":
            why = check_ref(t.get("ref"))
            if why:
                P.append("texture %d: %s" % (i, why))
            elif check_files and not os.path.isfile(resolve_ref(t["ref"], root)):
                P.append("texture %d: face picture %s is missing: compose it again (bounce/core/face_state.py, or a "
                         "preview of this clip draws it)" % (i, t["ref"]))
            P.extend("texture %d: %s" % (i, w) for w in _state_problems(t.get("state")))
        elif t.get("kind") == "legacy_face":
            if not isinstance(t.get("ref"), str) or "/" in t["ref"] or "\\" in t["ref"]:
                P.append("texture %d: a legacy face is a plain face name" % i)
        else:
            P.append("texture %d: unknown kind %r (face, legacy_face)" % (i, t.get("kind")))
    prev_t, prev_cut = -1.0, 0
    for i, fr in enumerate(frames):
        where = "frame %d" % (i + 1)
        if not isinstance(fr, dict):
            P.append(where + ": not an object")
            continue
        bad = sorted(set(fr) - set(V1_FRAME))
        if bad:
            P.append(where + ": unsupported field(s) %s" % ", ".join(bad))
        t = fr.get("t")
        if not _num(t) or abs(t - i / fps) > 1e-4 or t <= prev_t:
            P.append(where + ": time %r is not %.5f s (frames must be evenly spaced at %d fps)" % (t, i / fps, fps))
        prev_t = t if _num(t) else prev_t
        cut = fr.get("cut")
        if not isinstance(cut, int) or isinstance(cut, bool) or cut < prev_cut:
            P.append(where + ": cut %r must be a whole number that never goes down" % (cut,))
        else:
            prev_cut = cut
        cam = fr.get("cam")
        if not isinstance(cam, dict) or set(cam) != set(V1_CAM):
            P.append(where + ": camera needs exactly %s" % ", ".join(V1_CAM))
        elif not (_vec(cam["pos"]) and _vec(cam["target"]) and all(_num(cam[k]) for k in ("roll", "fov", "sx", "sy"))):
            P.append(where + ": camera values must be finite numbers")
        elif not 1.0 <= cam["fov"] <= 170.0:
            P.append(where + ": camera fov %.2f must be 1-170 degrees (vertical)" % cam["fov"])
        elif math.dist(cam["pos"], cam["target"]) < 1e-6:
            P.append(where + ": camera position equals its target (no view direction)")
        acts = fr.get("actors")
        if not isinstance(acts, dict) or set(acts) != set(chars):
            P.append(where + ": characters present %s, expected %s" % (sorted(acts or {}), sorted(chars)))
            continue
        for n, st in acts.items():
            w = "%s, %s" % (where, n)
            bad = sorted(set(st) - set(V1_ACTOR))
            if bad:
                P.append(w + ": unsupported field(s) %s" % ", ".join(bad))
            if not _vec(st.get("loc")) or not _num(st.get("yaw")) or not isinstance(st.get("vis"), bool):
                P.append(w + ": loc (3 numbers), yaw (number) and vis (true/false) are required")
            joints = st.get("joints")
            if not isinstance(joints, dict) or any(j not in JOINTS or not _vec(e) for j, e in joints.items()):
                P.append(w + ": joints must map %s to 3 finite radians" % "/".join(JOINTS))
            elif any(j.endswith(("Elbow", "Knee")) for j in joints) and chars[n].get("rig") != "jointed-10":
                pass                                        # block rigs ignore elbows/knees (Blender does the same)
            face = st.get("face", "absent")
            if face is not None and face != "absent":
                if not isinstance(face, int) or isinstance(face, bool) or not 0 <= face < len(tex):
                    P.append(w + ": face %r is not an index into textures" % (face,))
                elif isinstance(tex[face], dict) and tex[face].get("character") != n:
                    P.append(w + ": face texture %d belongs to %r" % (face, tex[face].get("character")))
            if "scale" in st and (not _num(st["scale"]) or st["scale"] <= 0):
                P.append(w + ": scale must be a positive number")
            if "girth" in st and (not _num(st["girth"]) or not 0 <= st["girth"] <= 1):
                P.append(w + ": girth must be 0-1")
            if "bug" in st and (not _num(st["bug"]) or not 0 <= st["bug"] <= 3):
                P.append(w + ": bug must be 0-3")
    P.extend(_scene_problems(v2, root))
    return P


def _state_problems(s):
    try:
        import face_state
        gazes, blinks, mouths, accents = face_state.GAZES, face_state.BLINKS, face_state.MOUTHS, face_state.ACCENTS
    except ImportError:                                    # Pillow missing: check the shape only
        gazes = blinks = mouths = accents = None
    if not isinstance(s, dict) or set(s) != {"emotion", "intensity", "gaze", "blink", "mouth", "accent"}:
        return ["face state needs emotion, intensity, gaze, blink, mouth, accent"]
    P = []
    if not isinstance(s["emotion"], str) or not _num(s["intensity"]) or not 0 <= s["intensity"] <= 1:
        P.append("face state emotion must be a name and intensity 0-1")
    for key, allowed in (("gaze", gazes), ("blink", blinks), ("mouth", mouths)):
        if allowed is not None and s[key] not in allowed:
            P.append("face state %s %r is not one of %s" % (key, s[key], ", ".join(allowed)))
    if s["accent"] is not None and accents is not None and s["accent"] not in accents:
        P.append("face state accent %r is not one of %s" % (s["accent"], ", ".join(accents)))
    return P


def _scene_problems(v2, root):
    P = []
    sc = v2["scene"]
    if not isinstance(sc, dict) or set(sc) - {"set", "look", "lighting"}:
        return ["scene must hold only set, look and lighting"]
    import setinfo
    if not setinfo.known(sc.get("set")):
        P.append("scene.set %r is not a set this checkout can build (bounce/core/setinfo.py, bounce/render/setlib/)"
                 % (sc.get("set"),))
    if sc.get("lighting") is not None and sc["lighting"] not in lighting_names(root):
        P.append("scene.lighting %r is not a preset in bounce/render/lighting_presets.py" % (sc["lighting"],))
    if sc.get("look") is not None and not isinstance(sc["look"], (str, dict)):
        P.append("scene.look must be a look name or a dict of look overrides")
    import propinfo
    for i, p in enumerate(v2["props"] if isinstance(v2["props"], list) else [None]):
        if not isinstance(p, dict) or p.get("kind") not in PROP_KINDS:
            P.append("prop %d: kind %r is not one of %s" % (i, (p or {}).get("kind"), ", ".join(sorted(PROP_KINDS))))
        elif p["kind"] == "lib" and p.get("prop") not in propinfo.PROPS:
            P.append("prop %d: %r is not in the prop library (bounce/core/propinfo.py)" % (i, p.get("prop")))
        elif p["kind"] == "model" and not isinstance(p.get("id"), str):
            P.append("prop %d: a model prop needs its model id" % i)
    kinds = effect_kinds(root) | AUDIO_EFFECTS
    for i, e in enumerate(v2["effects"] if isinstance(v2["effects"], list) else [None]):
        if not isinstance(e, dict) or e.get("kind") not in kinds:
            P.append("effect %d: kind %r is not one of %s" % (i, (e or {}).get("kind"), ", ".join(sorted(kinds))))
        elif not _num(e.get("t")) or e["t"] < 0:
            P.append("effect %d: time t must be a number of seconds >= 0" % i)
    if not isinstance(v2["held"], dict) or set(v2["held"]) - set(v2["characters"]):
        P.append("held must map character names to their held items")
    for k in ("captions", "events"):
        if not isinstance(v2[k], list):
            P.append("%s must be a list" % k)
    return P


# ------------------------------------------------------------------ three.js conversion (reference, documented)

def _qmul(a, b):
    aw, ax, ay, az = a
    bw, bx, by, bz = b
    return (aw * bw - ax * bx - ay * by - az * bz, aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw)


def _qaxis(axis, angle):
    s = math.sin(angle / 2)
    return (math.cos(angle / 2),) + tuple(s if axis == k else 0.0 for k in "XYZ")


def euler_quat(e, mode="XYZ"):
    """Blender euler (radians) in rotation mode `mode` -> quaternion (w, x, y, z). Blender applies the axes in the
    order the mode names them, so "XYZ" = Rz * Ry * Rx."""
    q = (1.0, 0.0, 0.0, 0.0)
    for axis in mode:
        q = _qmul(_qaxis(axis, e["XYZ".index(axis)]), q)
    return q


_C = _qaxis("X", -math.pi / 2)                     # Blender Z-up -> three.js Y-up
_CI = (_C[0], -_C[1], -_C[2], -_C[3])


def to_threejs_vec(v):
    return (v[0], v[2], -v[1])


def to_threejs_quat(q):
    """Quaternion (w, x, y, z) in Blender axes -> the same rotation in three.js axes (C q C^-1)."""
    return _qmul(_qmul(_C, q), _CI)


def to_threejs_camera_quat(q):
    """Camera quaternion (w, x, y, z) in Blender world axes -> a three.js PerspectiveCamera quaternion (C q).
    Unlike a GLB node, the camera's own local axes are the same in both programs (look along local -Z, local +Y is
    the picture's up), so only the world basis changes: C q, not C q C^-1."""
    return _qmul(_C, q)


def camera_quat(pos, target, roll_deg):
    """Blender's camera orientation (renderer: track -Z toward the target, +Y up, then roll about the view axis)."""
    d = [t - p for p, t in zip(pos, target)]
    n = math.sqrt(sum(x * x for x in d))
    z = [-x / n for x in d]                               # camera +Z points away from the target
    x = [-z[1], z[0], 0.0]                                # world up (0, 0, 1) x z
    xn = math.sqrt(x[0] ** 2 + x[1] ** 2)
    if xn < 1e-9:                                          # looking straight up or down: Blender's own fallback differs
        x = [1.0, 0.0, 0.0]
    else:
        x = [x[0] / xn, x[1] / xn, 0.0]
    y = [z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0]]
    q = _mat_quat(((x[0], y[0], z[0]), (x[1], y[1], z[1]), (x[2], y[2], z[2])))
    return _qmul(q, _qaxis("Z", math.radians(roll_deg)))


def _mat_quat(m):
    tr = m[0][0] + m[1][1] + m[2][2]
    if tr > 0:
        s = math.sqrt(tr + 1.0) * 2
        return (0.25 * s, (m[2][1] - m[1][2]) / s, (m[0][2] - m[2][0]) / s, (m[1][0] - m[0][1]) / s)
    if m[0][0] > m[1][1] and m[0][0] > m[2][2]:
        s = math.sqrt(1.0 + m[0][0] - m[1][1] - m[2][2]) * 2
        return ((m[2][1] - m[1][2]) / s, 0.25 * s, (m[0][1] + m[1][0]) / s, (m[0][2] + m[2][0]) / s)
    if m[1][1] > m[2][2]:
        s = math.sqrt(1.0 + m[1][1] - m[0][0] - m[2][2]) * 2
        return ((m[0][2] - m[2][0]) / s, (m[0][1] + m[1][0]) / s, 0.25 * s, (m[1][2] + m[2][1]) / s)
    s = math.sqrt(1.0 + m[2][2] - m[0][0] - m[1][1]) * 2
    return ((m[1][0] - m[0][1]) / s, (m[0][2] + m[2][0]) / s, (m[1][2] + m[2][1]) / s, 0.25 * s)


def threejs_view_offset(shift, width, height):
    """Blender lens shift -> three.js PerspectiveCamera.setViewOffset(width, height, x, y, width, height), in pixels.
    With sensor_fit VERTICAL Blender moves the view window by shift * (image height) on both axes
    (BKE_camera_params_compute_viewplane: viewfac = winy); three.js moves the window down by +y pixels, so
    x = sx * height, y = -sy * height. Checked against both projection formulas in tests/test_bake_v2.py."""
    sx, sy = shift
    return [sx * height, -sy * height]


def threejs_frames(v2):
    """Every frame converted for the three.js player, plus what the player needs once (textures, characters, timing).
    Written by the `threejs` command for the renderer; nothing asks an agent to read it."""
    return dict(schema="oddtown.threejs_frames", version=1, fps=v2["timing"]["fps"],
                frame_count=len(v2["frames"]), characters={n: dict(asset=c["asset"], rig=c["rig"])
                                                           for n, c in v2["characters"].items()},
                textures=v2["textures"], scene=v2["scene"],
                frames=[threejs_frame(v2, i) for i in range(len(v2["frames"]))])


def _xyzw(q):
    return [round(q[1], 7), round(q[2], 7), round(q[3], 7), round(q[0], 7)]


def threejs_frame(v2, index):
    """One frame converted for three.js (Y-up): node positions, quaternions as [x, y, z, w], camera fov and shift.
    Joint names use the GLB node names of docs/BAKE_V2.md (spaces -> _). Frames are converted one at a time on
    purpose: a renderer asks for the frame it draws; nothing loads thousands of records at once."""
    fr, jo = v2["frames"][index], v2["joint_order"]
    actors = {}
    for n, st in fr["actors"].items():
        sc = st.get("scale", 1.0)
        x, y, z = st["loc"]
        joints = {}
        for part, e in st["joints"].items():
            if part.endswith(("Elbow", "Knee")) and v2["characters"][n]["rig"] not in ("jointed-10", "R6-10joint"):
                continue
            joints["joint_" + part.replace(" ", "_")] = _xyzw(to_threejs_quat(euler_quat(e, jo.get(part, "XYZ"))))
        actors[n] = dict(position=[round(c, 7) for c in to_threejs_vec((x, y, z * sc))],
                         quaternion=_xyzw(to_threejs_quat(_qaxis("Z", st["yaw"]))), scale=sc, visible=st["vis"],
                         joints=joints, face=st.get("face"))
    c = fr["cam"]
    cam = dict(position=[round(v, 7) for v in to_threejs_vec(c["pos"])],
               quaternion=_xyzw(to_threejs_camera_quat(camera_quat(c["pos"], c["target"], c["roll"]))),
               fov=c["fov"], shift=[c["sx"], c["sy"]])
    return dict(frame=index + 1, t=fr["t"], cut=fr["cut"], camera=cam, actors=actors)


# ------------------------------------------------------------------ command line

def _dump(obj):
    return json.dumps(obj, indent=None, separators=(",", ":"), sort_keys=False)


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("export")
    e.add_argument("bake")
    e.add_argument("out")
    e.add_argument("--clip")
    e.add_argument("--segment", type=int)
    e.add_argument("--first-frame", type=int)
    t = sub.add_parser("threejs", help="write every frame converted for the three.js player")
    t.add_argument("bake")
    t.add_argument("out")
    c = sub.add_parser("check")
    c.add_argument("bake")
    c.add_argument("--files", action="store_true", help="also require every referenced file to exist")
    a = ap.parse_args(argv)
    with open(a.bake, encoding="utf-8") as f:
        data = json.load(f)
    try:
        if a.cmd == "export":
            v2 = from_v1(data, ROOT, a.clip, a.segment, a.first_frame)
            with open(a.out, "w", encoding="utf-8", newline="\n") as f:
                f.write(_dump(v2))
            print("bake v2: %d frames, %d characters, %d textures -> %s" % (
                len(v2["frames"]), len(v2["characters"]), len(v2["textures"]), a.out))
            return 0
        if a.cmd == "threejs":
            v2 = data if "schema" in data else from_v1(data)
            problems = validate(v2, ROOT)
            if problems:
                raise BakeError("the bake is not valid: " + "; ".join(problems[:5]))
            out = threejs_frames(v2)
            with open(a.out, "w", encoding="utf-8", newline="\n") as f:
                f.write(_dump(out))
            print("three.js frames: %d -> %s" % (out["frame_count"], a.out))
            return 0
        problems = validate(data, ROOT, check_files=a.files) if "schema" in data else validate(from_v1(data), ROOT, a.files)
    except BakeError as exc:
        print("bake refused: %s" % exc, file=sys.stderr)
        return 1
    for p in problems[:40]:
        print("-", p)
    print("valid" if not problems else "%d problem(s)" % len(problems))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
