"""Cast evidence: front / three-quarter / side / rear of each Style 02 identity, plus a lineup.

    blender -b --factory-startup -P tools/render_cast_studies.py -- [--cast kai,nora,vance] [--views front,q34,side,rear]
                                                                  [--out renders/phase_1a/cast] [--face neutral]

Faces are composed first by the host Python (needs Pillow):  python bounce/core/face_state.py
Neutral studio lighting; this is a model check, not the story look.
"""
import argparse
import glob
import math
import os
import subprocess
import sys

import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "blender")]
import style02_cast  # noqa: E402

VIEWS = {"front": 0.0, "q34": 35.0, "side": 90.0, "rear": 180.0}


def face_png(cast_id, emotion):
    code = ("import sys; sys.path.insert(0, r'%s'); import face_state as f; "
            "print(f.compose(f.load_record('%s'), *f.resolve('%s', 'neutral')))"
            % (os.path.join(ROOT, "bounce", "core"), cast_id, emotion))
    return subprocess.check_output(["python", "-c", code], text=True).strip().splitlines()[-1]


def studio(res=(540, 720)):
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = "AgX"
    world = sc.world or bpy.data.worlds.new("w")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.32, 0.34, 0.38, 1)
    bg.inputs[1].default_value = 0.8
    for name, energy, rot in (("key", 3.0, (50, 0, 150)), ("fill", 0.9, (65, 0, -130)), ("rim", 2.2, (55, 0, 20))):
        light = bpy.data.lights.new(name, "SUN")
        light.energy, light.angle = energy, math.radians(12)
        ob = bpy.data.objects.new(name, light)
        ob.rotation_euler = tuple(math.radians(v) for v in rot)
        sc.collection.objects.link(ob)
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
    floor = bpy.data.materials.new("floor")
    floor.use_nodes = True
    floor.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.2, 0.21, 0.24, 1)
    bpy.context.object.data.materials.append(floor)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = 85
    sc.collection.objects.link(cam)
    sc.camera = cam
    return sc, cam


def aim(cam, target_z, dist, x=0.0):
    cam.location = (x, dist, target_z + dist * 0.09)
    cam.rotation_euler = (math.radians(90) - math.atan(0.09), 0, math.radians(180))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cast", default="kai,nora,vance")
    ap.add_argument("--views", default="front,q34,side,rear")
    ap.add_argument("--face", default="neutral")
    ap.add_argument("--out", default="renders/phase_1a/cast")
    ap.add_argument("--lineup", action="store_true")
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    out = os.path.join(ROOT, args.out)
    os.makedirs(out, exist_ok=True)
    ids = args.cast.split(",")
    if args.lineup:
        sc, cam = studio((1080, 720))
        for i, cid in enumerate(ids):
            rig = style02_cast.import_cast(cid, face_path=face_png(cid, args.face))
            rig["root"].location.x = (1 - i) * 4.2          # screen left to right
            rig["root"].rotation_euler.z = math.radians((i - 1) * 14)
        aim(cam, 3.0, 33.0)
        sc.render.filepath = os.path.join(out, "lineup.png")
        bpy.ops.render.render(write_still=True)
        return
    for cid in ids:
        sc, cam = studio()
        rig = style02_cast.import_cast(cid, face_path=face_png(cid, args.face))
        aim(cam, 2.9, 19.5)
        for view in args.views.split(","):
            rig["root"].rotation_euler.z = math.radians(VIEWS[view])
            sc.render.filepath = os.path.join(out, "%s_%s.png" % (cid, view))
            bpy.ops.render.render(write_still=True)


main()
