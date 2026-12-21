"""Bob evaluation: render one GLB (made by Bob or by our kits) in Blender with fixed, identical settings.

Experiment only (docs/bob_eval/BOB_FEASIBILITY.md). Run inside Blender:

    blender -b --factory-startup --python tools/bob_eval/render_compare.py -- --glb A.glb --asset townhouse --png A.png
            [--engine EEVEE|CYCLES] [--samples 32] [--copies 1] [--report A.json]

Same camera, lights, world, resolution, samples and colour management for every GLB of one asset, so any difference in
render time or memory comes from the asset itself. --copies N lays out N linked duplicates (instances sharing one mesh)
in a grid behind the original, the scene-cost test: does a Bob asset make a whole scene cheaper to render, or only
cheaper to make? The report gives import time, render time, triangles and objects drawn, and Blender's peak memory.
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

# camera position, look-at point, lens (mm), resolution: the same views as the Bob scripts' cameras
VIEWS = {
    "townhouse": ((12.0, 19.0, 6.5), (0.0, 0.0, 5.2), 32.0, (540, 960)),
    "hourglass": ((0.55, 1.05, 0.5), (0.0, 0.0, 0.24), 38.0, (540, 960)),
    "park_set": ((1.8, 9.5, 2.6), (1.8, 0.0, 1.4), 30.0, (960, 540)),
}
SPACING = {"townhouse": 8.0, "hourglass": 0.45, "park_set": 9.5}


def setup(asset, engine, samples, copies=1):
    sc = bpy.context.scene
    cam_at, look, lens, (w, h) = VIEWS[asset]
    if copies > 1:                                   # pull back so the rows of copies are in the picture too
        rows = (copies - 1) // 4 + 1
        look = Vector(look) + Vector((0.0, -SPACING[asset] * rows / 2, 0.0))
        cam_at = look + (Vector(cam_at) - Vector(VIEWS[asset][1])) * (1.6 + 0.5 * rows)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    cam.location = cam_at
    cam.rotation_euler = (Vector(look) - Vector(cam_at)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    cam.data.clip_end = 1000.0
    sc.camera = cam
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sc.collection.objects.link(sun)
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(50), 0.0, math.radians(150))
    fill = bpy.data.objects.new("fill", bpy.data.lights.new("fill", "AREA"))
    sc.collection.objects.link(fill)
    fill.data.energy = {"hourglass": 40.0}.get(asset, 4000.0)
    fill.data.size = {"hourglass": 0.8}.get(asset, 8.0)
    fill.location = Vector(cam_at) * 1.1 + Vector((-3.0 if asset != "hourglass" else -0.4, 0.0, 2.0 if asset != "hourglass" else 0.4))
    fill.rotation_euler = (Vector(look) - fill.location).to_track_quat("-Z", "Y").to_euler()
    world = bpy.data.worlds.new("world")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.62, 0.72, 0.86, 1.0)
    bg.inputs[1].default_value = 0.8
    sc.world = world
    ground = bpy.data.meshes.new("ground")
    s = 60.0
    ground.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
    gm = bpy.data.materials.new("ground")
    gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.55, 0.55, 0.58, 1.0)
    ground.materials.append(gm)
    sc.collection.objects.link(bpy.data.objects.new("ground", ground))

    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    sc.view_settings.view_transform = "Filmic" if "Filmic" in [i.identifier for i in
                                                                 sc.view_settings.bl_rna.properties["view_transform"].enum_items] else "AgX"
    if engine == "CYCLES":
        sc.render.engine = "CYCLES"
        sc.cycles.device = "CPU"
        sc.cycles.samples = samples
        sc.cycles.use_denoising = False
        sc.cycles.max_bounces = 6
        sc.cycles.seed = 1
    else:
        names = [e.identifier for e in sc.render.bl_rna.properties["engine"].enum_items]
        sc.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in names else "BLENDER_EEVEE_NEXT"
        sc.eevee.taa_render_samples = samples


def import_glb(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    new = [o for o in bpy.data.objects if o not in before]
    for o in [o for o in new if o.type in ("LIGHT", "CAMERA")]:     # a Bob --scene GLB carries its own; use ours
        bpy.data.objects.remove(o)
    return [o for o in bpy.data.objects if o not in before]


def lay_copies(objs, asset, copies):
    """Linked duplicates (shared mesh data, like instances in a set) in rows behind the original."""
    roots = [o for o in objs if o.parent is None]
    step = SPACING[asset]
    made = 0
    for k in range(1, copies):
        dx = ((k % 4) - 1.5) * step
        dy = -(k // 4 + 1) * step
        for r in roots:
            stack = [(r, None)]
            while stack:
                src, parent = stack.pop()
                dup = src.copy()                     # linked: dup.data is src.data
                bpy.context.scene.collection.objects.link(dup)
                if parent is None:
                    dup.location = src.location + Vector((dx, dy, 0.0))
                else:
                    dup.parent = parent
                stack.extend((c, dup) for c in src.children)
                made += 1
    return made


def refraction_for_glass():
    """Legacy EEVEE refracts only with screen-space refraction on the material and in the scene; glTF import sets
    neither. Turned on for every transmissive material, whichever system made the GLB (what sets.mat(glass=) does)."""
    any_glass = False
    for m in bpy.data.materials:
        b = m.node_tree.nodes.get("Principled BSDF") if m.use_nodes else None
        if not b:
            continue
        key = "Transmission Weight" if "Transmission Weight" in b.inputs else "Transmission"
        if b.inputs[key].default_value > 0:
            m.use_screen_refraction = True
            any_glass = True
    if any_glass:
        bpy.context.scene.eevee.use_ssr = True
        bpy.context.scene.eevee.use_ssr_refraction = True


def stats():
    dg = bpy.context.evaluated_depsgraph_get()
    tris, meshes, objs = 0, set(), 0
    for inst in dg.object_instances:
        ob = inst.object
        if ob.type != "MESH":
            continue
        objs += 1
        me = ob.data
        meshes.add(me.name)
        me.calc_loop_triangles()
        tris += len(me.loop_triangles)
    return dict(objects_drawn=objs, unique_meshes=len(meshes), triangles_drawn=tris, materials=len(bpy.data.materials))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--glb", required=True)
    ap.add_argument("--asset", required=True, choices=sorted(VIEWS))
    ap.add_argument("--png", required=True)
    ap.add_argument("--engine", default="EEVEE", choices=("EEVEE", "CYCLES"))
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--copies", type=int, default=1)
    ap.add_argument("--report")
    a = ap.parse_args(argv)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    t0 = time.perf_counter()
    objs = import_glb(a.glb)
    t_import = time.perf_counter() - t0
    made = lay_copies(objs, a.asset, a.copies) if a.copies > 1 else 0
    setup(a.asset, a.engine, a.samples, a.copies)
    if a.engine == "EEVEE" and bpy.app.version < (4, 2, 0):
        refraction_for_glass()
    st = stats()
    sc = bpy.context.scene
    sc.render.filepath = str(Path(a.png).resolve())
    t1 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    t_render = time.perf_counter() - t1
    rep = dict(glb=a.glb, asset=a.asset, engine=sc.render.engine, samples=a.samples, copies=a.copies, duplicates_made=made,
               import_s=round(t_import, 3), render_s=round(t_render, 3), blender=bpy.app.version_string, **st)
    try:
        import resource                              # Linux and macOS; on Windows run_benchmark.py measures it
        rep["blender_peak_rss_mb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)
    except ImportError:
        pass
    if a.report:
        Path(a.report).write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print("RENDER_REPORT " + json.dumps(rep))


if __name__ == "__main__":
    main()
