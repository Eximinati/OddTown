"""Phase 3B character design sheets: each lead in each outfit from the front, three-quarter, side and back, plus an
expression row and a pose with bent elbows and knees (the R6-10joint body).

    blender -b --factory-startup -P tools/render_phase3b_characters.py -- [--cast elio,iris] [--outfits casual,date,fantasy]
            [--views front,q34,side,rear,pose] [--out renders/phase_3b/characters] [--res 540x720]

Neutral studio light: a model check for the owner's approval, not the story look. Faces are composed by the host Python.
"""
import argparse
import math
import os
import subprocess
import sys

import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "blender"), os.path.join(ROOT, "tools")]
import style02_cast  # noqa: E402

VIEWS = {"front": 0.0, "q34": 35.0, "side": 90.0, "rear": 180.0, "pose": 25.0}
POSE = {"Left Arm": (math.radians(70), math.radians(8), 0.0), "Left Elbow": (math.radians(95), 0.0, 0.0),
        "Right Arm": (math.radians(-20), math.radians(-10), 0.0), "Right Elbow": (math.radians(40), 0.0, 0.0),
        "Left Leg": (math.radians(35), 0.0, 0.0), "Left Knee": (math.radians(-60), 0.0, 0.0),
        "Right Leg": (math.radians(-10), 0.0, 0.0), "Right Knee": (math.radians(-25), 0.0, 0.0),
        "Head": (math.radians(-6), 0.0, math.radians(12))}
# turnaround views: a relaxed A-pose (arms a little out and forward, elbows soft), not the stiff zero rest pose.
# Same conventions as anim.joint_eulers: x = swing, y = raise (+ out for the left arm, - for the right), elbow x = bend
REST = {"Left Arm": (math.radians(6), math.radians(13), 0.0), "Left Elbow": (math.radians(18), 0.0, 0.0),
        "Right Arm": (math.radians(6), math.radians(-13), 0.0), "Right Elbow": (math.radians(16), 0.0, 0.0),
        "Left Leg": (0.0, math.radians(2), 0.0), "Left Knee": (0.0, 0.0, 0.0),
        "Right Leg": (0.0, math.radians(-2), 0.0), "Right Knee": (0.0, 0.0, 0.0), "Head": (0.0, 0.0, 0.0)}


def face_png(cast_id, emotion):
    code = ("import sys; sys.path.insert(0, r'%s'); import face_state as f; "
            "print(f.compose(f.load_record('%s'), *f.resolve('%s', 'neutral')))"
            % (os.path.join(ROOT, "bounce", "core"), cast_id, emotion))
    return subprocess.check_output([os.environ.get("ODDTOWN_PY", "python3"), "-c", code], text=True).strip().splitlines()[-1]


def studio(res):
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    if os.environ.get("ODDTOWN_ENGINE") == "gpu":   # Colab fallback: Cycles on the graphics card
        import cycles_gpu
        cycles_gpu.use(sc, 48)
    sc.eevee.use_soft_shadows = True
    sc.eevee.use_gtao = True
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = "Filmic"
    sc.view_settings.look = "Medium High Contrast"
    world = sc.world or bpy.data.worlds.new("w")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.46, 0.47, 0.50, 1)
    bg.inputs[1].default_value = 0.9
    for name, energy, rot in (("key", 3.2, (50, 0, 150)), ("fill", 1.0, (65, 0, -130)), ("rim", 2.4, (55, 0, 20))):
        light = bpy.data.lights.new(name, "SUN")
        light.energy, light.angle = energy, math.radians(14)
        ob = bpy.data.objects.new(name, light)
        ob.rotation_euler = tuple(math.radians(v) for v in rot)
        sc.collection.objects.link(ob)
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
    floor = bpy.data.materials.new("floor")
    floor.use_nodes = True
    floor.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.30, 0.31, 0.34, 1)
    bpy.context.object.data.materials.append(floor)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = 85
    sc.collection.objects.link(cam)
    sc.camera = cam
    return sc, cam


def aim(cam, target_z, dist):
    cam.location = (0.0, dist, target_z + dist * 0.09)
    cam.rotation_euler = (math.radians(90) - math.atan(0.09), 0, math.radians(180))


def pose(rig, joints):
    for part, e in joints.items():
        j = rig["joints"].get(part)
        if j is not None:
            j.rotation_mode = "XZY" if part.endswith(("Arm", "Leg")) else "XYZ"
            j.rotation_euler = e


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cast", default="elio,iris")
    ap.add_argument("--outfits", default="casual,date,fantasy")
    ap.add_argument("--views", default="front,q34,side,rear,pose")
    ap.add_argument("--faces", default="")
    ap.add_argument("--face", default="neutral")
    ap.add_argument("--out", default="renders/phase_3b/characters")
    ap.add_argument("--res", default="540x720")
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    out = os.path.join(ROOT, args.out)
    os.makedirs(out, exist_ok=True)
    res = tuple(int(v) for v in args.res.split("x"))
    for cid in args.cast.split(","):
        rec = style02_cast.load_record(cid)
        scale = rec.get("body", {}).get("scale", 1.0)
        for variant in args.outfits.split(","):
            sc, cam = studio(res)
            rig = style02_cast.import_cast(cid, face_path=face_png(cid, args.face), outfit=variant)
            rig["root"].scale = (scale,) * 3
            aim(cam, 2.9, 19.5)
            for view in args.views.split(","):
                pose(rig, POSE if view == "pose" else REST)
                rig["root"].rotation_euler.z = math.radians(VIEWS[view])
                sc.render.filepath = os.path.join(out, "%s_%s_%s.png" % (cid, variant, view))
                bpy.ops.render.render(write_still=True)
        if args.faces:
            for emo in args.faces.split(","):
                sc, cam = studio((400, 400))
                rig = style02_cast.import_cast(cid, face_path=face_png(cid, emo))
                cam.data.lens = 85
                cam.location = (0.0, 7.0, 4.6 * scale)
                cam.rotation_euler = (math.radians(90), 0, math.radians(180))
                rig["root"].scale = (scale,) * 3
                sc.render.filepath = os.path.join(out, "%s_face_%s.png" % (cid, emo.replace("@", "_")))
                bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
