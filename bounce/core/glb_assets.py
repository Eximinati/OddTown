"""Reusable GLB assets for the three.js renderer: which sources make each asset, its cache key, its sidecar, and checks.

Pure Python (no bpy), so the same code runs inside Blender (tools/export_glb.py writes the files) and in tests and the
three.js frame step (which reads them). Contract: docs/BAKE_V2.md section 5.

    key(asset_id, blender="3.6.23")      sha256 over the asset's declared source files, its parameters, the exporter and
                                          the Blender version. A changed input gives a new key; an unchanged one reuses
                                          the cached GLB (renderers/threejs/assets/cache/<key>.glb).
    read_glb(path) -> (gltf_json, bin)    minimal glTF 2.0 binary reader
    summarize(gltf, bin) -> dict          node names, triangles, world bounds, materials, images (embedded or not)
    check(glb, sidecar) -> [problems]     what the renderer relies on, each with a reason

Which assets exist: renderers/threejs/assets/registry.json plus every Style 02 R6 record (load_registry). Restricted legacy
assets (Roblox-origin avatars, assets/avatars*, rbx/) are never exportable: only the ids in ASSETS are.
"""
import hashlib
import json
import math
import os
import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXPORTER_VERSION = 1
SCHEMA = "oddtown.asset/1"
CACHE_DIR = "renderers/threejs/assets/cache"
PARTS = ("Torso", "Head", "Left Arm", "Right Arm", "Left Leg", "Right Leg")

REGISTRY = "renderers/threejs/assets/registry.json"
CHARACTER_RIGS = ("R6-6joint", "R6-10joint")
JOINTED = ("Left Elbow", "Right Elbow", "Left Knee", "Right Knee")      # R6-10joint: lower arm and leg segments
JOINTED_SOURCES = ["blender/style02_outfit_kit.py", "blender/style02_hair_romance.py", "bounce/core/face_lead.py"]


def load_registry(root=ROOT):
    """-> {asset id: spec}. Characters: every Style 02 record with a supported rig (assets/style02/cast/*.json); sets and
    props: the registry file. The registry names files only; which assets may be published is the commercial gate's."""
    root = Path(root)
    reg = json.loads((root / REGISTRY).read_text(encoding="utf-8"))
    out = {}
    for rec_path in sorted((root / "assets" / "style02" / "cast").glob("*.json")):
        try:
            rec = json.loads(rec_path.read_text(encoding="utf-8"))
        except ValueError:
            continue
        rig = (rec.get("body") or {}).get("rig")
        if rig in CHARACTER_RIGS and rec.get("id") == rec_path.stem:
            base = list(reg["character_sources"]) + ["assets/style02/cast/%s.json" % rec_path.stem]
            if rig == "R6-10joint":                  # Phase 3B leads: their own builders join the key (others unchanged)
                base += JOINTED_SOURCES
            out["character:s02:" + rec_path.stem] = dict(kind="character", cast_id=rec_path.stem, rig=rig,
                                                        sources=base)
            for variant, oid in sorted((rec.get("outfits") or {}).items()):   # one GLB per outfit variant
                out["character:s02:%s@%s" % (rec_path.stem, variant)] = dict(
                    kind="character", cast_id=rec_path.stem, rig=rig, outfit=variant,
                    sources=base + ["assets/style02/outfit_configs/%s.json" % oid])
    for name, spec in sorted(reg.get("sets", {}).items()):
        out["set:" + name] = dict(kind="set", set=name, sources=list(spec["sources"]))
    for name, spec in sorted(reg.get("props", {}).items()):
        out["prop:" + name] = dict(kind="prop", prop=name, sources=list(spec["sources"]))
    return out, list(reg.get("default_export", []))


ASSETS, DEFAULT_EXPORT = load_registry()
ALWAYS = ["tools/export_glb.py", "bounce/core/glb_assets.py"]
_NAME = re.compile(r"[^A-Za-z0-9_-]+")


class AssetError(ValueError):
    pass


def node_name(name):
    """GLB node / material name: three.js's GLTFLoader rewrites spaces and punctuation, so names are written already safe."""
    return _NAME.sub("_", str(name)).strip("_") or "node"


def part_node(part, prefix):
    return "%s_%s" % (prefix, part.replace(" ", "_"))


def required_nodes(kind, rig=None):
    if kind == "character":
        nodes = ["root"] + [part_node(p, "joint") for p in PARTS] + [part_node(p, "part") for p in PARTS]
        if rig == "R6-10joint":
            nodes += [part_node(p, "joint") for p in JOINTED]
        return nodes
    return []


def _files(rel, root):
    p = Path(root) / rel
    if rel.endswith("/"):
        if not p.is_dir():
            return []
        return sorted(f for f in p.rglob("*") if f.is_file() and "__pycache__" not in f.parts)
    if not p.is_file():
        raise AssetError("asset source %s is missing: the asset cannot be built" % rel)
    return [p]


def sha256_bytes(path):
    data = Path(path).read_bytes()
    if Path(path).suffix.lower() in (".py", ".json", ".md", ".txt"):
        data = data.replace(b"\r\n", b"\n")          # a Windows checkout gives the same key
    return hashlib.sha256(data).hexdigest()


def sources(asset_id, root=ROOT):
    """-> {repo-relative POSIX path: sha256} of every file the asset is built from."""
    if asset_id not in ASSETS:
        raise AssetError("%r is not an exportable asset (have: %s). Legacy Roblox-origin assets are never exported."
                         % (asset_id, ", ".join(sorted(ASSETS))))
    out = {}
    for rel in ASSETS[asset_id]["sources"] + ALWAYS:
        for f in _files(rel, root):
            out[f.relative_to(root).as_posix()] = sha256_bytes(f)
    return out


def key(asset_id, blender, params=None, root=ROOT):
    blob = json.dumps(dict(id=asset_id, params=params or {}, exporter=EXPORTER_VERSION, blender=str(blender),
                           sources=sources(asset_id, root)), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode()).hexdigest()[:20]


# ------------------------------------------------------------------ glTF reading

def read_glb(path):
    data = Path(path).read_bytes()
    if len(data) < 20 or data[:4] != b"glTF":
        raise AssetError("%s is not a GLB file" % path)
    version, length = struct.unpack_from("<II", data, 4)
    if version != 2 or length != len(data):
        raise AssetError("%s: unsupported glTF version %d or truncated file" % (path, version))
    off, gltf, binary = 12, None, b""
    while off < length:
        clen, ctype = struct.unpack_from("<II", data, off)
        chunk = data[off + 8: off + 8 + clen]
        if ctype == 0x4E4F534A:
            gltf = json.loads(chunk.decode("utf-8"))
        elif ctype == 0x004E4942:
            binary = chunk
        off += 8 + clen
    if gltf is None:
        raise AssetError("%s has no JSON chunk" % path)
    return gltf, binary


def _mat(t=(0, 0, 0), r=(0, 0, 0, 1), s=(1, 1, 1)):
    x, y, z, w = r
    return [[(1 - 2 * (y * y + z * z)) * s[0], 2 * (x * y - z * w) * s[1], 2 * (x * z + y * w) * s[2], t[0]],
            [2 * (x * y + z * w) * s[0], (1 - 2 * (x * x + z * z)) * s[1], 2 * (y * z - x * w) * s[2], t[1]],
            [2 * (x * z - y * w) * s[0], 2 * (y * z + x * w) * s[1], (1 - 2 * (x * x + y * y)) * s[2], t[2]],
            [0, 0, 0, 1]]


def _mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def summarize(gltf, binary=b""):
    nodes, meshes, acc = gltf.get("nodes", []), gltf.get("meshes", []), gltf.get("accessors", [])
    tris, lo, hi = 0, [math.inf] * 3, [-math.inf] * 3
    world = {}

    def walk(i, parent):
        n = nodes[i]
        m = n.get("matrix")
        local = [[m[c * 4 + r] for c in range(4)] for r in range(4)] if m else _mat(
            n.get("translation", (0, 0, 0)), n.get("rotation", (0, 0, 0, 1)), n.get("scale", (1, 1, 1)))
        world[i] = _mul(parent, local)
        for c in n.get("children", []):
            walk(c, world[i])

    scene = gltf.get("scenes", [{}])[gltf.get("scene", 0)] if gltf.get("scenes") else {"nodes": range(len(nodes))}
    for r in scene.get("nodes", []):
        walk(r, _mat())
    for i, n in enumerate(nodes):
        if "mesh" not in n or i not in world:
            continue
        for prim in meshes[n["mesh"]]["primitives"]:
            if prim.get("mode", 4) != 4:
                continue
            count = acc[prim["indices"]]["count"] if "indices" in prim else acc[prim["attributes"]["POSITION"]]["count"]
            tris += count // 3
            a = acc[prim["attributes"]["POSITION"]]
            for cx in (a["min"][0], a["max"][0]):
                for cy in (a["min"][1], a["max"][1]):
                    for cz in (a["min"][2], a["max"][2]):
                        w = world[i]
                        p = [w[k][0] * cx + w[k][1] * cy + w[k][2] * cz + w[k][3] for k in range(3)]
                        lo, hi = [min(u, v) for u, v in zip(lo, p)], [max(u, v) for u, v in zip(hi, p)]
    images = gltf.get("images", [])
    return dict(nodes=[n.get("name", "") for n in nodes], triangles=tris,
                bounds=[[round(v, 4) for v in lo], [round(v, 4) for v in hi]] if tris else None,
                materials=[m.get("name", "") for m in gltf.get("materials", [])],
                images=[dict(name=im.get("name", ""), embedded="bufferView" in im, uri=im.get("uri")) for im in images],
                extensions=sorted(gltf.get("extensionsUsed", [])))


def check(glb_path, sidecar):
    """Problems that would make the renderer draw the wrong thing; [] when the GLB is usable."""
    P = []
    try:
        gltf, binary = read_glb(glb_path)
    except (OSError, AssetError, ValueError) as e:
        return ["%s cannot be read: %s" % (glb_path, e)]
    s = summarize(gltf, binary)
    if sidecar.get("schema") != SCHEMA:
        P.append("sidecar schema is %r, expected %r" % (sidecar.get("schema"), SCHEMA))
    if sidecar.get("id") not in ASSETS:
        P.append("sidecar id %r is not an exportable asset" % sidecar.get("id"))
        return P
    if sha256_bytes(glb_path) != sidecar.get("glb_sha256"):
        P.append("the GLB's sha256 does not match its sidecar: export it again")
    kind = ASSETS[sidecar["id"]]["kind"]
    names = s["nodes"]
    for n in required_nodes(kind, ASSETS[sidecar["id"]].get("rig")):
        if n not in names:
            P.append("node %s is missing (docs/BAKE_V2.md section 5)" % n)
    dup = sorted({n for n in names if names.count(n) > 1})
    if dup:
        P.append("node names must be unique: %s" % ", ".join(dup[:5]))
    bad = [n for n in names if n != node_name(n)]
    if bad:
        P.append("node names three.js would rewrite: %s" % ", ".join(bad[:5]))
    if kind == "character" and "face" not in s["materials"]:
        P.append("the head has no material named face, so expressions cannot be shown")
    for im in s["images"]:
        if not im["embedded"]:
            P.append("image %s is not embedded (uri %r): portable assets carry their own textures" % (im["name"], im["uri"]))
    if "KHR_lights_punctual" in s["extensions"]:
        P.append("lights were exported: the renderer builds lights from the lighting preset (sidecar lights)")
    if s["triangles"] != sidecar.get("triangles"):
        P.append("triangle count %d differs from the sidecar's %r" % (s["triangles"], sidecar.get("triangles")))
    for g in sidecar.get("cutaways", []) + sidecar.get("occluders", []):
        missing = [n for n in g.get("nodes", []) if n not in names]
        if missing:
            P.append("cutaway/occluder node(s) not in the GLB: %s" % ", ".join(missing[:5]))
    for f in sidecar.get("sources", {}):
        if f.startswith("/") or re.match(r"^[A-Za-z]:", f) or ".." in f.split("/"):
            P.append("source %s is not a repo-relative path" % f)
    return P


def paths(asset_id, k):
    base = Path(CACHE_DIR) / ("%s-%s" % (node_name(asset_id.replace(":", "-")), k))
    return base.with_suffix(".glb").as_posix(), base.as_posix() + ".asset.json"


def find_cached(asset_id, blender, params=None, root=ROOT):
    """-> (glb, sidecar dict) when an up-to-date export exists, else None."""
    glb, side = paths(asset_id, key(asset_id, blender, params, root))
    g, s = Path(root) / glb, Path(root) / side
    if g.is_file() and s.is_file():
        return glb, json.loads(s.read_text(encoding="utf-8"))
    return None


def provenance_ids(asset_id, root=ROOT):
    """Manifest ids for the sidecar (references only; the commercial gate decides clearance live, never from here)."""
    spec = ASSETS[asset_id]
    import sys
    sys.path.insert(0, str(Path(root) / "bounce" / "core"))
    import bake_v2
    import provenance
    if spec["kind"] == "character":
        rec = json.loads((Path(root) / "assets" / "style02" / "cast" / (spec["cast_id"] + ".json")).read_text(encoding="utf-8"))
        return sorted(provenance.record_ids(rec))
    if spec["kind"] == "set":
        return bake_v2._manifest_ids("bounce/render/setlib/%s.py" % spec["set"], root)
    return []
