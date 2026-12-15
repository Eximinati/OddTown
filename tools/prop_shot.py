"""Draw props on a plain backdrop to look at them.   python tools/prop_shot.py name [name ...]  -> renders/sets/props.png"""
import json
import os
import subprocess
import sys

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
    import proplib
    job = json.load(open(job_path, encoding="utf-8"))
    for i, name in enumerate(job["names"]):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        proplib._MATS.clear()
        scene = bpy.context.scene
        world = bpy.data.worlds.new("w")
        scene.world = world
        world.use_nodes = True
        bg = world.node_tree.nodes["Background"]
        bg.inputs["Color"].default_value = (0.10, 0.14, 0.30, 1.0)
        for rot, energy in (((50, 0, 140), 3.0), ((60, 0, -130), 1.6)):
            sun = bpy.data.lights.new("s", "SUN")
            sun.energy = energy
            ob = bpy.data.objects.new("s", sun)
            ob.rotation_euler = [a * 3.14159 / 180 for a in rot]
            scene.collection.objects.link(ob)
        proplib.build(name)
        bpy.context.view_layer.update()
        pts = [o.matrix_world @ Vector(c) for o in scene.collection.all_objects if o.type == "MESH" for c in o.bound_box]
        lo = Vector([min(p[k] for p in pts) for k in range(3)])
        hi = Vector([max(p[k] for p in pts) for k in range(3)])
        mid, span = (lo + hi) / 2, max(hi.x - lo.x, (hi.z - lo.z) * 0.9, 0.5)
        cam = bpy.data.cameras.new("c")
        cam.lens, cam.clip_end = 60, 5000
        ob = bpy.data.objects.new("c", cam)
        scene.collection.objects.link(ob)
        scene.camera = ob
        ob.location = mid + Vector((0.45, 1.0, 0.25)).normalized() * span * 2.3
        ob.rotation_euler = (mid - ob.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.engine = "BLENDER_EEVEE" if old else "BLENDER_EEVEE_NEXT"
        scene.render.resolution_x = scene.render.resolution_y = 420
        scene.view_settings.view_transform = "Standard"
        if old:
            scene.eevee.taa_render_samples = 8
            scene.eevee.use_bloom = True
        scene.render.filepath = os.path.join(OUT, "prop_%d.png" % i)
        bpy.ops.render.render(write_still=True)
        print("SHOT")


def main(argv):
    import settings
    from PIL import Image, ImageDraw
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "job.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"names": argv}, f)
    done = subprocess.run([settings.blender_exe(), "-b", "--python", os.path.abspath(__file__), "--", path], capture_output=True, text=True, errors="replace")
    os.remove(path)
    if done.stdout.count("SHOT") < len(argv):
        print(done.stdout[-2500:] + done.stderr[-2500:])
        sys.exit(1)
    cols = min(6, len(argv))
    sheet = Image.new("RGB", (cols * 424, ((len(argv) + cols - 1) // cols) * 424), "white")
    d = ImageDraw.Draw(sheet)
    for i, name in enumerate(argv):
        f = os.path.join(OUT, "prop_%d.png" % i)
        sheet.paste(Image.open(f).convert("RGB"), ((i % cols) * 424, (i // cols) * 424))
        os.remove(f)
        d.text(((i % cols) * 424 + 8, (i // cols) * 424 + 6), name, fill="white")
    sheet.save(os.path.join(OUT, "props.png"))
    print("renders/sets/props.png")


if __name__ == "__main__":
    if "--" in sys.argv:
        inside_blender(sys.argv[sys.argv.index("--") + 1])
    else:
        main(sys.argv[1:])
