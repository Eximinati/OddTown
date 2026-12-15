"""Draw one set on its own from a few camera spots, and time it.

    python tools/set_shot.py <set> [--cam "x,y,z:tx,ty,tz:lens" ...] [--actor "s08:tao@x,y,turn,emotion" ...]
                                   -> renders/sets/<set>_<n>.png
"""
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
for p in ("blender", "bounce/core", "bounce/render"):
    sys.path.insert(0, os.path.join(ROOT, p))
OUT = os.path.join(ROOT, "renders", "sets")


def inside_blender(job_path):
    import builtins

    import bpy
    from mathutils import Vector

    old = bpy.app.version < (4, 0, 0)
    names = {"Emission Color": "Emission", "Specular IOR Level": "Specular", "Subsurface Weight": "Subsurface"}
    builtins.BC_IN = lambda n: names.get(n, n) if old else n
    import sets
    job = json.load(open(job_path, encoding="utf-8"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    t0 = time.time()
    built = sets.build(job["set"], scene)
    sets.finish(built["look"])
    lk = built["look"]
    print("BUILT %.1f s, %d objects" % (time.time() - t0, len(scene.collection.all_objects)))
    import importlib
    import math

    import proplib
    import styles
    for a in job["actors"]:
        prefix, cid = styles.parse(a["avatar"])
        rig = importlib.import_module(styles.STYLES[prefix][1]).import_cast(cid, name=cid, face_path=a["face"])
        rig["root"].location = (a["x"], a["y"], 0.0)
        rig["root"].rotation_euler = (0.0, 0.0, math.radians(a["turn"]))
        if rig.get("jointed"):
            import jointed_rig
            jointed_rig.pose_frame(rig, {})
    cam = bpy.data.cameras.new("cam")
    ob = bpy.data.objects.new("cam", cam)
    scene.collection.objects.link(ob)
    scene.camera = ob
    cam.clip_end = 5000
    scene.render.engine = "BLENDER_EEVEE" if old else "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x, scene.render.resolution_y = 540, 960
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = lk.get("exposure", 0.0)
    if old:
        scene.eevee.taa_render_samples = 8
        scene.eevee.use_soft_shadows = True
        scene.eevee.shadow_cube_size = "512"
        scene.eevee.shadow_cascade_size = "1024"
        scene.eevee.use_bloom = True
        scene.eevee.bloom_threshold = lk.get("bloom_threshold", 0.9)
        scene.eevee.bloom_intensity = lk.get("bloom", 0.3) * 0.12
    for i, (loc, target, lens) in enumerate(job["cams"]):
        ob.location = loc
        ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        cam.lens = lens
        scene.render.filepath = os.path.join(OUT, "%s_%d.png" % (job["set"], i))
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print("SHOT %s %.1f s" % (scene.render.filepath, time.time() - t0))


def main(argv):
    import settings
    name, cams = argv[0], []
    for i, a in enumerate(argv):
        if a == "--cam":
            loc, target, lens = argv[i + 1].split(":")
            cams.append(([float(v) for v in loc.split(",")], [float(v) for v in target.split(",")], float(lens)))
    cams = cams or [([0.0, 15.0, 4.0], [0.0, 0.0, 4.5], 32.0)]
    import face_state
    import styles
    actors = []
    for i, a in enumerate(argv):
        if a == "--actor":
            avatar, rest = argv[i + 1].split("@")
            x, y, turn, emo = rest.split(",")
            with open(styles.record_path(avatar, ROOT), encoding="utf-8") as f:
                rec = json.load(f)
            actors.append(dict(avatar=avatar, x=float(x), y=float(y), turn=float(turn), face=face_state.compose(rec, emo, 0.5)))
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "job.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"set": name, "cams": cams, "actors": actors}, f)
    done = subprocess.run([settings.blender_exe(), "-b", "--python", os.path.abspath(__file__), "--", path],
                          capture_output=True, text=True, errors="replace")
    os.remove(path)
    lines = [ln for ln in done.stdout.splitlines() if ln.startswith(("BUILT", "SHOT "))]
    print("\n".join(lines))
    if len(lines) < len(cams) + 1:
        print(done.stdout[-3000:] + done.stderr[-3000:])
        sys.exit(1)


if __name__ == "__main__":
    if "--" in sys.argv:
        inside_blender(sys.argv[sys.argv.index("--") + 1])
    else:
        main(sys.argv[1:])
