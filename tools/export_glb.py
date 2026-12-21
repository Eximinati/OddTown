"""Export OddTown's reusable assets as GLB for the three.js renderer, using the existing Blender builders.

Run inside Blender (one session exports every asset asked for; no frames are rendered):

    blender -b --factory-startup --python tools/export_glb.py -- [--assets ID ...] [--lighting bright_everyday ...]
                                                                [--for-bake bake.json] [--force] [--report out.json]

IDs (bounce/core/glb_assets.ASSETS): every Style 02 R6 record (character:s02:<id>) and the sets and props of
renderers/threejs/assets/registry.json. Default: the registry's default_export (Kai, Nora, the classroom, the pizza box).
--for-bake exports exactly what one bake draws, with its lighting preset. Several --lighting values export the set once per
preset (each preset's lights live in its own export).
Each asset is built in an empty scene with the same builder the Blender renderer uses (style02_cast.import_cast,
sets.build, proplib.build), so geometry, proportions, UVs, hair, clothing and accessories are the renderer's own.
Output: renderers/threejs/assets/cache/<id>-<key>.glb and .asset.json; an unchanged key is reused, not rebuilt.

What changes on the way out (written in the sidecar, never silent):
  * nodes are renamed to the docs/BAKE_V2.md section 5 names (root, joint_<Part>, part_<Part>, hair_*, acc_*)
  * the head's face material becomes "face" with the skin colour in its extras; the face picture is NOT embedded
    (the renderer swaps the per-frame face texture from the shared face cache)
  * Base Color / Roughness / Metallic driven by procedural nodes (noise, ramps, object-space tiling) are flattened to a
    representative value, listed per material under "flattened"; UV image textures are embedded as they are
  * lights are not exported: they are recorded in the set sidecar for the renderer to rebuild
  * text and curves are converted to meshes
Legacy Roblox-origin avatars are never exported (glb_assets refuses any id it does not list).
"""
import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
for sub in ("blender", "bounce/core", "bounce/render"):
    sys.path.insert(0, str(ROOT / sub))
import builtins  # noqa: E402

_OLD_BLENDER = bpy.app.version < (4, 0, 0)
_OLD_NAMES = {"Emission Color": "Emission", "Specular IOR Level": "Specular", "Subsurface Weight": "Subsurface"}
builtins.BC_IN = lambda name: _OLD_NAMES.get(name, name) if _OLD_BLENDER else name
import glb_assets as G  # noqa: E402

BLENDER = bpy.app.version_string.split(" ")[0]


# ------------------------------------------------------------------ helpers

def fresh_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    try:
        import sets as bsets
        bsets.CUTAWAYS.clear()
        bsets.OCCLUDERS.clear()
        bsets.MOVERS.clear()
    except Exception:          # noqa: BLE001
        pass
    return bpy.context.scene


def to_three(v):
    return [round(v[0], 6), round(v[2], 6), round(-v[1], 6)]


def _srgb_to_lin(c):
    return ((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92


def image_mean(img):
    """Mean colour of an image in linear RGB (the representative colour of a tiled texture)."""
    try:
        n = len(img.pixels)
        if not n:
            return (0.8, 0.8, 0.8)
        px = img.pixels[:]
        ch = img.channels
        step = max(1, (n // ch) // 4096) * ch          # sample about 4096 pixels
        s = [0.0, 0.0, 0.0]
        k = 0
        for i in range(0, n - ch + 1, step):
            for j in range(3):
                s[j] += px[i + j]
            k += 1
        m = [v / max(1, k) for v in s]
        if img.colorspace_settings.name.lower().startswith("srgb") and not img.is_float:
            m = [_srgb_to_lin(v) for v in m]
        return tuple(m)
    except Exception:          # noqa: BLE001
        return (0.8, 0.8, 0.8)


def rep(sock, depth=0):
    """Representative constant of a shader socket: colour (3-tuple) or scalar, following the common node types."""
    if depth > 12:
        return (0.8, 0.8, 0.8)
    if not sock.is_linked:
        v = sock.default_value
        return tuple(v[:3]) if hasattr(v, "__len__") else (float(v),) * 3
    link = sock.links[0]
    node, out = link.from_node, link.from_socket
    t = node.type
    if t == "TEX_IMAGE" and node.image:
        if out.name == "Alpha":
            return (1.0,) * 3
        return image_mean(node.image)
    if t == "RGB":
        return tuple(out.default_value[:3])
    if t == "VALUE":
        return (out.default_value,) * 3
    if t in ("TEX_NOISE", "TEX_VORONOI", "TEX_MUSGRAVE", "TEX_WAVE", "TEX_GRADIENT", "TEX_MAGIC", "TEX_BRICK", "TEX_CHECKER"):
        if t in ("TEX_BRICK", "TEX_CHECKER"):
            cols = [rep(i, depth + 1) for i in node.inputs if i.type == "RGBA"]
            if cols:
                return tuple(sum(c[j] for c in cols) / len(cols) for j in range(3))
        return (0.5,) * 3
    if t == "VALTORGB":                      # colour ramp: colour at the representative input value
        x = sum(rep(node.inputs[0], depth + 1)) / 3
        cr = node.color_ramp
        return tuple(cr.evaluate(min(1.0, max(0.0, x)))[:3])
    if t in ("MIX", "MIX_RGB"):
        if t == "MIX":
            f, a, b = node.inputs[0], node.inputs[6], node.inputs[7]
        else:
            f, a, b = node.inputs["Fac"], node.inputs[1], node.inputs[2]
        fv = sum(rep(f, depth + 1)) / 3
        av, bv = rep(a, depth + 1), rep(b, depth + 1)
        mode = getattr(node, "blend_type", "MIX")
        if mode == "MULTIPLY":
            return tuple(x * (1 - fv) + x * y * fv for x, y in zip(av, bv))
        if mode == "ADD":
            return tuple(x + y * fv for x, y in zip(av, bv))
        if mode == "SCREEN":
            return tuple(1 - (1 - x) * (1 - fv * y) for x, y in zip(av, bv))
        return tuple(x * (1 - fv) + y * fv for x, y in zip(av, bv))
    if t == "BRIGHTCONTRAST":
        c = rep(node.inputs["Color"], depth + 1)
        b = node.inputs["Bright"].default_value
        k = node.inputs["Contrast"].default_value
        return tuple(max(0.0, (x - 0.5) * (1 + k) + 0.5 + b) for x in c)
    if t == "MATH":
        a = sum(rep(node.inputs[0], depth + 1)) / 3
        b = sum(rep(node.inputs[1], depth + 1)) / 3
        op = node.operation
        v = {"ADD": a + b, "SUBTRACT": a - b, "MULTIPLY": a * b, "POWER": a ** b if a > 0 else 0.0,
             "MINIMUM": min(a, b), "MAXIMUM": max(a, b)}.get(op, a)
        return (v,) * 3
    for name in ("Color", "Color1", "Image", "Fac", "Value"):
        if name in node.inputs:
            return rep(node.inputs[name], depth + 1)
    return (0.8, 0.8, 0.8)


def _uv_driven(img_node):
    """True when an image node samples the mesh's UVs (glTF can carry it); False for object / generated / world space."""
    v = img_node.inputs.get("Vector")
    if v is None or not v.is_linked:
        return True
    n = v.links[0].from_node
    while n.type == "MAPPING":
        vi = n.inputs.get("Vector")
        if not vi or not vi.is_linked:
            return True
        n = vi.links[0].from_node
    if n.type == "UVMAP":
        return True
    return n.type == "TEX_COORD" and v.links[0].from_socket.name == "UV" or (
        n.type == "TEX_COORD" and any(l.from_socket.name == "UV" for l in n.outputs["UV"].links))


def flatten_material(mat):
    """Make a material glTF-exportable without changing what the exporter can carry. Returns the flattened inputs."""
    if not mat or not mat.use_nodes:
        return []
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return []
    done = []
    for name in ("Base Color", "Roughness", "Metallic", BC_IN("Emission Color"), "Alpha", BC_IN("Specular IOR Level")):
        sock = bsdf.inputs.get(name)
        if sock is None or not sock.is_linked:
            continue
        src = sock.links[0].from_node
        if src.type == "TEX_IMAGE" and src.image and _uv_driven(src) and name in ("Base Color", BC_IN("Emission Color")):
            continue                                # an image on the UVs: the exporter embeds it
        value = rep(sock)
        for l in list(sock.links):
            nt.links.remove(l)
        if sock.type == "RGBA":
            sock.default_value = (*value, 1.0)
        else:
            sock.default_value = sum(value) / 3
        done.append(name)
    for name in ("Normal",):                         # procedural bump / object-space normal maps: not carried
        sock = bsdf.inputs.get(name)
        if sock is not None and sock.is_linked:
            for l in list(sock.links):
                nt.links.remove(l)
            done.append(name)
    return done


def to_meshes():
    for ob in list(bpy.context.scene.objects):
        if ob.type in ("FONT", "CURVE", "SURFACE", "META"):
            bpy.ops.object.select_all(action="DESELECT")
            ob.select_set(True)
            bpy.context.view_layer.objects.active = ob
            try:
                bpy.ops.object.convert(target="MESH")
            except RuntimeError:
                pass


def all_children(ob):
    out = [ob]
    for c in ob.children:
        out += all_children(c)
    return out


def unique_names(objs, reserved):
    seen = set(reserved)
    for ob in objs:
        if ob.name in reserved:
            continue
        base = G.node_name(ob.name)
        name, i = base, 1
        while name in seen:
            i += 1
            name = "%s_%d" % (base, i)
        ob.name = name
        seen.add(name)


def export(objs, path):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objs:
        ob.hide_set(False)
        ob.select_set(True)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    kw = dict(filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_apply=True,
              export_extras=True, export_animations=False, export_cameras=False, export_lights=False,
              export_materials="EXPORT", export_texcoords=True, export_normals=True, export_image_format="AUTO")
    try:
        bpy.ops.export_scene.gltf(**kw)
    except TypeError:                                 # an option this Blender does not have
        for k in ("export_lights", "export_image_format"):
            kw.pop(k, None)
        bpy.ops.export_scene.gltf(**kw)


def loaded_files():
    out = []
    for im in bpy.data.images:
        if im.filepath and im.users:
            p = Path(bpy.path.abspath(im.filepath)).resolve()
            try:
                out.append(p.relative_to(ROOT).as_posix())
            except ValueError:
                out.append("outside-project:" + p.name)
    return sorted(set(out))


# ------------------------------------------------------------------ builders

def build_character(spec, face):
    import style02_cast
    rec = style02_cast.load_record(spec["cast_id"])
    rig = style02_cast.import_cast(spec["cast_id"], spec["cast_id"], face_path=face, outfit=spec.get("outfit"))
    name = spec["cast_id"]
    rig["root"].name = "root"
    for part in G.PARTS:
        rig["joints"][part].name = G.part_node(part, "joint")
        rig["parts"][part].name = G.part_node(part, "part")
    for part in G.JOINTED:                           # R6-10joint: elbow and knee nodes (identity rest rotation)
        if part in rig["joints"]:
            rig["joints"][part].name = G.part_node(part, "joint")
    head = rig["parts"]["Head"]
    skin = rec["skin"]["color"]
    face_mat = bpy.data.materials.new("face")       # the face picture itself is swapped per frame by the renderer
    face_mat.use_nodes = True
    b = face_mat.node_tree.nodes["Principled BSDF"]
    old = head.data.materials[0] if head.data.materials else None
    ob_bsdf = next((n for n in old.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if old and old.use_nodes else None
    import style02_materials as SM
    b.inputs["Base Color"].default_value = (*SM.lin(skin), 1.0)
    if ob_bsdf is not None:
        for k in ("Roughness", BC_IN("Specular IOR Level")):
            if k in b.inputs and k in ob_bsdf.inputs and not ob_bsdf.inputs[k].is_linked:
                b.inputs[k].default_value = ob_bsdf.inputs[k].default_value
    face_mat["oddtown_face"] = {"skin": skin, "mix": "face texture over skin by the texture's alpha", "wrap": "clamp"}
    head.data.materials[0] = face_mat
    objs = list(rig["collection"].objects)
    hair_id = rec["hair"]["asset_id"]
    accs = [a["asset_id"] for a in rec["accessories"] if a.get("default")]
    reserved = {"root"} | {o.name for o in rig["joints"].values()} | {o.name for o in rig["parts"].values()}
    counters = {}
    for ob in objs:
        if ob.name in reserved:
            continue
        tag = None
        if ob.name.startswith(name + "_hair"):
            tag = "hair_" + G.node_name(hair_id)
        else:
            tag = next(("acc_" + G.node_name(a) for a in accs if ob.name.startswith("%s_%s" % (name, a))), None)
        if tag:
            counters[tag] = counters.get(tag, 0) + 1
            ob.name = "%s_%d" % (tag, counters[tag])
    unique_names(objs, reserved | {o.name for o in objs if o.name.startswith(("hair_", "acc_"))})
    bpy.context.view_layer.update()
    pivots = {G.part_node(p, "joint"): to_three(rig["joints"][p].matrix_world.translation)
              for p in G.PARTS + G.JOINTED if p in rig["joints"]}
    flat = {}
    for ob in objs:
        if ob.type == "MESH":
            for m in ob.data.materials:
                if m and m.name not in flat and m.name != "face":
                    flat[m.name] = flatten_material(m)
    return objs, dict(skin=skin, head_variant=rec["head"]["variant"], joint_pivots=pivots, hair=hair_id,
                      rig=rig.get("rig_type", "R6-6joint"), outfit=spec.get("outfit"),
                      accessories=accs, flattened={k: v for k, v in flat.items() if v})


def build_set(spec, lighting):
    import sets as bsets
    import lighting_presets as lp
    scene = bpy.context.scene
    look = bsets.look_for(spec["set"])
    look["lighting"] = lp.resolve(lighting)[0]
    for k, v in lp.look_mix(lighting).items():
        look[k] = v
    bsets.build(spec["set"], scene, look)
    bpy.context.view_layer.update()
    _, cfg = lp.resolve(lighting)
    lights = []
    for ob in scene.objects:
        if ob.type != "LIGHT":
            continue
        L = ob.data
        fwd = ob.matrix_world.to_quaternion() @ Vector((0, 0, -1))
        lights.append(dict(name=G.node_name(ob.name), type=L.type.lower(), position=to_three(ob.matrix_world.translation),
                           direction=to_three(fwd), color=[round(c, 4) for c in L.color], energy=L.energy,
                           size=getattr(L, "size", 0.0), size_y=getattr(L, "size_y", 0.0),
                           angle=getattr(L, "angle", 0.0), shadow=bool(getattr(L, "use_shadow", True))))
    world = dict(color=list(cfg["world_color"]), strength=cfg["world_strength"], exposure=cfg["exposure"],
                 view_transform=cfg["view_transform"], look_mix=lp.look_mix(lighting))
    to_meshes()
    for ob in [o for o in scene.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(ob, do_unlink=True)
    skipped = sorted(o.name for o in scene.objects if o.hide_render)
    objs = [o for o in scene.objects if not o.hide_render and o.type in ("MESH", "EMPTY")]
    unique_names(objs, set())

    def names(group):
        return sorted({G.node_name(c.name) for o in group for c in all_children(o) if c in objs})

    cutaways = [dict(nodes=names(g["objs"]), p=list(g["p"]), n=list(g["n"]), margin=g["m"]) for g in bsets.CUTAWAYS]
    occluders = [dict(nodes=names(g["objs"]), lo=g["lo"], hi=g["hi"], body=g["body"]) for g in bsets.OCCLUDERS]
    flat = {}
    for ob in objs:
        if ob.type == "MESH":
            for m in ob.data.materials:
                if m and m.name not in flat:
                    flat[m.name] = flatten_material(m)
    return objs, dict(lighting=look["lighting"], lights=lights, world=world, cutaways=cutaways, occluders=occluders,
                      coords_of_cutaways="blender (+Z up, studs), as the bake", skipped_hidden=skipped,
                      flattened={k: v for k, v in flat.items() if v})


def build_prop(spec):
    import proplib
    root = proplib.build(spec["prop"])
    root.name = "root"
    to_meshes()
    objs = [o for o in bpy.context.scene.objects if o.type in ("MESH", "EMPTY")]
    unique_names(objs, {"root"})
    flat = {}
    for ob in objs:
        if ob.type == "MESH":
            for m in ob.data.materials:
                if m and m.name not in flat:
                    flat[m.name] = flatten_material(m)
    return objs, dict(flattened={k: v for k, v in flat.items() if v})


# ------------------------------------------------------------------ main

def default_face(cast_id):
    folder = ROOT / "assets" / "style02" / "face_cache" / cast_id
    found = sorted(folder.glob("*.png")) if folder.is_dir() else []
    if not found:
        raise SystemExit("no composed face picture for %s in %s: bake the clip once (python make_video.py check ...) so "
                         "the face cache exists" % (cast_id, folder.relative_to(ROOT)))
    return str(found[0])


def main(argv):
    ap = argparse.ArgumentParser(description="export OddTown GLB assets (run inside Blender)")
    ap.add_argument("--assets", nargs="*")
    ap.add_argument("--lighting", nargs="*", default=["bright_everyday"])
    ap.add_argument("--for-bake", help="export exactly the assets this Bake v2 (or v1) file draws, for its lighting preset")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--report")
    a = ap.parse_args(argv)
    report = dict(blender=BLENDER, exporter=G.EXPORTER_VERSION, assets=[])
    t_all = time.perf_counter()
    wanted = list(a.assets or [])
    if a.for_bake:
        import bake_v2
        data = json.loads(Path(a.for_bake).read_text(encoding="utf-8"))
        v2 = data if "schema" in data else bake_v2.from_v1(data)
        wanted += [c["asset_ref"] for c in v2["characters"].values()] + ["set:%s" % v2["scene"]["set"]]
        wanted += ["prop:%s" % p["prop"] for p in v2["props"] if p.get("kind") == "lib"]
        if v2["scene"].get("lighting"):
            a.lighting = [v2["scene"]["lighting"]]
    wanted = list(dict.fromkeys(wanted or G.DEFAULT_EXPORT))
    jobs = []
    for asset_id in wanted:
        spec = G.ASSETS.get(asset_id)
        if spec is None:
            raise SystemExit("%r is not exportable (have %s); legacy Roblox-origin assets are never exported"
                             % (asset_id, ", ".join(G.ASSETS)))
        for lighting in (a.lighting if spec["kind"] == "set" else [None]):
            jobs.append((asset_id, spec, lighting))
    for asset_id, spec, lighting in jobs:
        params = {"lighting": lighting} if spec["kind"] == "set" else {}
        k = G.key(asset_id, BLENDER, params)
        glb_rel, side_rel = G.paths(asset_id, k)
        glb, side = ROOT / glb_rel, ROOT / side_rel
        if not a.force and glb.is_file() and side.is_file():
            problems = G.check(glb, json.loads(side.read_text(encoding="utf-8")))
            if not problems:
                report["assets"].append(dict(id=asset_id, key=k, cached=True, glb=glb_rel, bytes=glb.stat().st_size))
                print("cached  %s -> %s" % (asset_id, glb_rel))
                continue
        t0 = time.perf_counter()
        fresh_scene()
        if spec["kind"] == "character":
            objs, extra = build_character(spec, default_face(spec["cast_id"]))
        elif spec["kind"] == "set":
            objs, extra = build_set(spec, lighting)
        else:
            objs, extra = build_prop(spec)
        files = loaded_files()
        export(objs, str(glb))
        gltf, binary = G.read_glb(glb)
        s = G.summarize(gltf, binary)
        sidecar = dict(schema=G.SCHEMA, id=asset_id, kind=spec["kind"], key=k, params=params,
                       glb=Path(glb_rel).name, glb_sha256=G.sha256_bytes(glb), units="stud", up="+Y",
                       blender=BLENDER, exporter=G.EXPORTER_VERSION, sources=G.sources(asset_id),
                       provenance=G.provenance_ids(asset_id), loaded_files=files,
                       nodes=s["nodes"], triangles=s["triangles"], bounds=s["bounds"], materials=s["materials"],
                       images=[i["name"] for i in s["images"]], **extra)
        side.write_text(json.dumps(sidecar, indent=1, sort_keys=True), encoding="utf-8", newline="\n")
        problems = G.check(glb, sidecar)
        secs = round(time.perf_counter() - t0, 3)
        report["assets"].append(dict(id=asset_id, key=k, cached=False, glb=glb_rel, bytes=glb.stat().st_size,
                                     seconds=secs, triangles=s["triangles"], problems=problems))
        print("export  %s -> %s (%d triangles, %.1f s)%s" % (asset_id, glb_rel, s["triangles"], secs,
                                                           "" if not problems else "\n  PROBLEMS: " + "; ".join(problems)))
        if problems:
            raise SystemExit("export of %s is not usable: %s" % (asset_id, "; ".join(problems)))
    report["seconds"] = round(time.perf_counter() - t_all, 3)
    if a.report:
        Path(a.report).write_text(json.dumps(report, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
