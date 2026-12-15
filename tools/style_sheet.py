"""One picture per look, and one of all of them, so a person can choose.

    python tools/style_sheet.py            -> renders/styles/<style_id>.png and renders/styles/all_styles.png

Each character is built by the same builder the videos use, stood in one plain studio and lit the same way. The first
person in each row waves and the second holds their arms out, so shoulders and joints can be checked at a glance.
"""
import json
import math
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in ("blender", "bounce/core"):
    sys.path.insert(0, os.path.join(ROOT, p))
import styles  # noqa: E402

OUT = os.path.join(ROOT, "renders", "styles")
SKIP = ("s05:tavi_nohand", "s05:tavi_cheek", "s05:odo_noarm")          # story variants with pieces missing
EXTRA = {"style_05": ["s05:odo_noarm"]}                                # the only build of Odo


def rows():
    by = {}
    for avatar in styles.all_avatars(ROOT):
        sid = styles.style_of(avatar)
        if avatar not in SKIP or avatar in EXTRA.get(sid, []):
            by.setdefault(sid, []).append(avatar)
    return by


def inside_blender(job_path):
    import builtins
    import importlib

    import bpy
    from mathutils import Vector

    old = bpy.app.version < (4, 0, 0)
    names = {"Emission Color": "Emission", "Specular IOR Level": "Specular", "Subsurface Weight": "Subsurface"}
    builtins.BC_IN = lambda n: names.get(n, n) if old else n
    job = json.load(open(job_path, encoding="utf-8"))
    for row in job["rows"]:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        n = len(row["cast"])
        gap = 4.6
        for i, c in enumerate(row["cast"]):
            prefix, cid = styles.parse(c["avatar"])
            builder = importlib.import_module(styles.STYLES[prefix][1])
            rig = builder.import_cast(cid, name=cid, face_path=c["face"])
            rig["root"].location = ((n - 1) / 2 * gap - i * gap, 0.0, 0.0)     # first person on the picture's left
            rig["root"].rotation_euler = (0.0, 0.0, math.radians(14 if i % 2 == 0 else -14))
            for part, side in (("Left Arm", "l"), ("Right Arm", "r")):
                j = rig["joints"][part]
                j.rotation_mode = "XZY"
                sign = 1.0 if side == "l" else -1.0
                swing, lift = 0.0, 5.0
                if i == 0 and side == "r":
                    swing, lift = 158.0, -28.0                                   # wave (overhead rule: swing, then out)
                if i == 1:
                    swing, lift = 6.0, 48.0
                j.rotation_euler = (math.radians(swing), math.radians(sign * lift), 0.0)
            if rig.get("jointed"):                                             # elbows and knees
                import jointed_rig
                jointed_rig.pose_frame(rig, {p: tuple(rig["joints"][p].rotation_euler) for p in ("Left Arm", "Right Arm")})
        world = bpy.data.worlds.new("studio")
        scene.world = world
        world.use_nodes = True
        bg = world.node_tree.nodes["Background"]
        bg.inputs["Color"].default_value = (0.20, 0.22, 0.34, 1.0)
        bg.inputs["Strength"].default_value = 1.0
        floor = bpy.data.meshes.new("floor")
        floor.from_pydata([(-60, -60, -0.01), (60, -60, -0.01), (60, 60, -0.01), (-60, 60, -0.01)], [], [(0, 1, 2, 3)])
        m = bpy.data.materials.new("floor")
        m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.11, 0.12, 0.19, 1.0)
        m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
        floor.materials.append(m)
        scene.collection.objects.link(bpy.data.objects.new("floor", floor))
        for energy, rot, color in ((2.4, (48, 0, 148), (1.0, 0.94, 0.86)), (0.8, (62, 0, -130), (0.66, 0.76, 1.0))):
            light = bpy.data.lights.new("sun", "SUN")
            light.energy, light.color = energy, color
            ob = bpy.data.objects.new("sun", light)
            ob.rotation_euler = tuple(math.radians(a) for a in rot)
            scene.collection.objects.link(ob)
        cam = bpy.data.cameras.new("cam")
        cam.lens = 85
        ob = bpy.data.objects.new("cam", cam)
        scene.collection.objects.link(ob)
        scene.camera = ob
        width = max(n, 3) * gap + 1.0
        dist = width * cam.lens / cam.sensor_width * 1.02
        ob.location = (0.0, dist, 5.4)
        aim = Vector((0.0, 0.0, 3.1)) - ob.location
        ob.rotation_euler = aim.to_track_quat("-Z", "Y").to_euler()
        scene.render.engine = "BLENDER_EEVEE" if old else "BLENDER_EEVEE_NEXT"
        scene.render.resolution_x, scene.render.resolution_y = 1500, 620
        scene.view_settings.view_transform = "Standard"
        if old:
            scene.eevee.taa_render_samples = 24
            scene.eevee.use_gtao = True
            scene.eevee.use_soft_shadows = True
        scene.render.filepath = row["out"]
        bpy.ops.render.render(write_still=True)
        print("SHEET", row["out"])


def main():
    import face_state
    import settings
    from PIL import Image, ImageDraw, ImageFont

    os.makedirs(OUT, exist_ok=True)
    job = {"rows": []}
    for sid, avatars in sorted(rows().items()):
        cast = []
        for avatar in avatars:
            rec = json.load(open(styles.record_path(avatar, ROOT), encoding="utf-8"))
            base = rec.get("emotional_baseline", {"emotion": "happy", "intensity": 0.5})
            face = face_state.compose(rec, "happy" if len(cast) == 0 else base["emotion"], base["intensity"])
            cast.append(dict(avatar=avatar, face=face))
        job["rows"].append(dict(style=sid, cast=cast, out=os.path.join(OUT, sid + ".png")))
    path = os.path.join(OUT, "job.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(job, f)
    done = subprocess.run([settings.blender_exe(), "-b", "--python", os.path.abspath(__file__), "--", path],
                          capture_output=True, text=True, errors="replace")
    os.remove(path)
    if done.stdout.count("\nSHEET ") + done.stdout.startswith("SHEET ") < len(job["rows"]):
        print(done.stdout[-3000:] + done.stderr[-3000:])
        sys.exit(1)

    try:
        font = ImageFont.truetype(os.path.join(ROOT, "assets", "fonts", sorted(
            x for x in os.listdir(os.path.join(ROOT, "assets", "fonts")) if x.lower().endswith(".ttf"))[0]), 38)
    except (OSError, IndexError):
        font = ImageFont.load_default()
    titles = {}
    for sid, _ in sorted(rows().items()):
        with open(os.path.join(ROOT, "production", "styles", sid + ".json"), encoding="utf-8") as f:
            titles[sid] = "%s   (%s)" % (json.load(f)["name"], sid)
    tiles = []
    for row in job["rows"]:
        picture = Image.open(row["out"]).convert("RGB")
        ImageDraw.Draw(picture).text((28, 20), titles[row["style"]], font=font, fill="white", stroke_width=3, stroke_fill="black")
        picture.save(row["out"])
        tiles.append(picture)
    sheet = Image.new("RGB", (tiles[0].width, sum(t.height for t in tiles) + 8 * (len(tiles) - 1)), "white")
    y = 0
    for t in tiles:
        sheet.paste(t, (0, y))
        y += t.height + 8
    sheet.save(os.path.join(OUT, "all_styles.png"))
    print("done ->", os.path.join(OUT, "all_styles.png"))


if __name__ == "__main__":
    try:
        import bpy  # noqa: F401
    except ImportError:
        sys.path.insert(0, ROOT)
        main()
    else:
        inside_blender(sys.argv[sys.argv.index("--") + 1])
