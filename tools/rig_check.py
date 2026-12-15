"""Builds every studio character in Blender and measures its body. Block characters must match the R6 rig exactly, or the
shared movement (walking, poses, sitting, holding props) breaks. Jointed designs (their record says "jointed-10") keep
their own proportions, so they are checked for: head at the engine's head height, soles on the floor standing, walking
and sitting, and elbows and knees that really bend.

    blender -b --python tools/rig_check.py            (or: python tools/rig_check.py)

Checks per character: six parts; shoulder, hip, neck pivots where bounce/core/anim.py expects them; each arm and leg
about 1 x 2 x 1 studs and the torso about 2 x 2 x 1, so hands and feet end where the engine thinks they do.
"""
import math
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in ("blender", "bounce/core"):
    sys.path.insert(0, os.path.join(ROOT, p))

# how far a part's mesh may stick past (or fall short of) its rig box, studs: shoes have toes, coats flare
SLACK_Z = 0.2


def lowest(rig, part):
    from mathutils import Vector
    pts, stack = [], [rig["joints"][part]]
    while stack:
        ob = stack.pop()
        stack += list(ob.children)
        if ob.type == "MESH":
            pts += [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    return min(p.z for p in pts)


def check_jointed(rig):
    import anim
    import bpy
    import jointed_rig
    problems = []
    bpy.context.view_layer.update()
    head = rig["parts"]["Head"].matrix_world.translation.z
    if abs(head - jointed_rig.HEAD_Z) > 0.05:
        problems.append("head at %.2f, cameras aim at %.2f" % (head, jointed_rig.HEAD_Z))
    for label, swing in (("standing", 0.0), ("striding", 30.0)):
        pose = {"Left Leg": (math.radians(swing), 0.0, 0.0), "Right Leg": (math.radians(-swing), 0.0, 0.0)}
        for part, e in pose.items():
            rig["joints"][part].rotation_euler = e
        jointed_rig.pose_frame(rig, pose)
        bpy.context.view_layer.update()
        eul = {name: pose.get(name, (0.0, 0.0, 0.0)) for name in ("Torso", "Head", "Left Arm", "Right Arm", "Left Leg", "Right Leg")}
        z = min(lowest(rig, "Left Leg"), lowest(rig, "Right Leg")) - anim.lowest_point(eul)      # the engine grounds the root
        if not -SLACK_Z <= z <= SLACK_Z:
            problems.append("%s: lowest foot at %.2f, the floor is 0" % (label, z))
    for label, root_z in (("sitting on a seat", 0.0), ("sitting on the floor", -1.5)):
        pose = {"Left Leg": (math.radians(90), 0.0, 0.0), "Right Leg": (math.radians(90), 0.0, 0.0)}
        for part, e in pose.items():
            rig["joints"][part].rotation_euler = e
        jointed_rig.pose_frame(rig, pose, root_z)
        bpy.context.view_layer.update()
        hip = rig["joints"]["Left Leg"].matrix_world.translation.z + root_z
        foot = min(lowest(rig, "Left Leg"), lowest(rig, "Right Leg")) + root_z
        if abs(hip - (2.0 + root_z)) > 0.1:
            problems.append("%s: hips at %.2f, a block character's are at %.2f" % (label, hip, 2.0 + root_z))
        if foot < -0.35:
            problems.append("%s: feet at %.2f, under the floor" % (label, foot))
    jointed_rig.pose_frame(rig, {"Left Elbow": (math.radians(90), 0.0, 0.0), "Left Knee": (math.radians(90), 0.0, 0.0)})
    for part in ("Left Elbow", "Left Knee"):
        if abs(rig["joints"][part].rotation_euler[0]) < math.radians(80):
            problems.append("%s does not bend" % part)
    return problems


def main_inside_blender():
    import builtins
    import importlib

    import bpy
    from mathutils import Vector

    old = bpy.app.version < (4, 0, 0)
    names = {"Emission Color": "Emission", "Specular IOR Level": "Specular", "Subsurface Weight": "Subsurface"}
    builtins.BC_IN = lambda n: names.get(n, n) if old else n
    import styles

    face = os.path.join(ROOT, "assets", "generated", "rig_check_face.png")
    os.makedirs(os.path.dirname(face), exist_ok=True)
    img = bpy.data.images.new("blank_face", 64, 64, alpha=True)
    img.pixels = [0.0] * (64 * 64 * 4)
    img.filepath_raw, img.file_format = face, "PNG"
    img.save()

    joints = {"Left Arm": (-1.0, 0.0, 3.5), "Right Arm": (1.0, 0.0, 3.5), "Left Leg": (-0.5, 0.0, 2.0),
              "Right Leg": (0.5, 0.0, 2.0), "Head": (0.0, 0.0, 4.0), "Torso": (0.0, 0.0, 3.0)}
    heights = {"Left Arm": (2.0, 4.0), "Right Arm": (2.0, 4.0), "Left Leg": (0.0, 2.0), "Right Leg": (0.0, 2.0)}
    bad = 0
    for avatar in styles.all_avatars(ROOT):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        prefix, cid = styles.parse(avatar)
        rec_path = styles.record_path(avatar, ROOT)
        rec = __import__("json").load(open(rec_path, encoding="utf-8"))
        builder = importlib.import_module(styles.STYLES[prefix][1])
        rig = builder.import_cast(cid, name=cid, face_path=face)
        bpy.context.view_layer.update()
        problems = []
        if rec["body"]["rig"] == "jointed-10":
            problems = check_jointed(rig)
            bad += bool(problems)
            print("RIG %-20s %s" % (avatar, "ok (jointed)" if not problems else "; ".join(problems)))
            continue
        if sorted(rig["joints"]) != sorted(joints):
            problems.append("joints are %s" % sorted(rig["joints"]))
        for part, want in joints.items():
            got = rig["joints"][part].matrix_world.translation
            if (got - Vector(want)).length > 0.02:
                problems.append("%s pivot at (%.2f, %.2f, %.2f), rig wants %s" % (part, got.x, got.y, got.z, want))
        gone = rec.get("missing", {})
        for part, (lo, hi) in heights.items():
            pts = []
            stack = [rig["parts"][part]]
            while stack:
                ob = stack.pop()
                stack += list(ob.children)
                if ob.type == "MESH":
                    pts += [ob.matrix_world @ Vector(c) for c in ob.bound_box]
            zlo, zhi = min(p.z for p in pts), max(p.z for p in pts)
            if part in gone:
                zlo = lo                                              # a story removed cubes on purpose
            if abs(zlo - lo) > SLACK_Z or zhi - hi > SLACK_Z:
                problems.append("%s spans %.2f..%.2f, rig box is %.0f..%.0f" % (part, zlo, zhi, lo, hi))
        bad += bool(problems)
        print("RIG %-20s %s" % (avatar, "ok" if not problems else "; ".join(problems)))
    print("RIG RESULT: %d character(s) off the rig" % bad)


if __name__ == "__main__":
    try:
        import bpy  # noqa: F401
    except ImportError:
        sys.path.insert(0, ROOT)
        import settings
        done = subprocess.run([settings.blender_exe(), "-b", "--python", os.path.abspath(__file__)], capture_output=True, text=True)
        rows = [line for line in done.stdout.splitlines() if line.startswith(("RIG", "Traceback", "  File", "Error"))]
        print("\n".join(rows) or done.stdout[-3000:] + done.stderr[-3000:])
        sys.exit(0 if "RIG RESULT: 0 " in done.stdout else 1)
    else:
        main_inside_blender()
