"""Each design standing in its own set, next to the reference picture it was designed from.

    python tools/design_shots.py [style_03 ...]   -> renders/styles/compare_<style>.png (and renders/styles/designs.png)

The left half is the owner's reference picture (the target); the right half is what the engine draws.
"""
import json
import math
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in ("blender", "bounce/core", "bounce/render"):
    sys.path.insert(0, os.path.join(ROOT, p))
import styles  # noqa: E402

OUT = os.path.join(ROOT, "renders", "styles")
REF = os.path.join(ROOT, "production", "styles", "reference")
# style: avatar, set, turn (degrees), emotion, pose channels, prop (name, hand or "stand")
SHOTS = {
    "style_01": dict(avatar="s01:bram", set="school_courtyard", turn=22, emotion="confident",
                     pose={"larm.swing": 18, "rarm.swing": 24, "larm.raise": 6, "rarm.raise": 6, "larm.bend": 80, "rarm.bend": 90,
                           "larm.fold": 82, "rarm.fold": 82, "lleg.raise": 10, "rleg.raise": 10, "head.turn": -10, "head.nod": -4}),
    "style_03": dict(avatar="s03:liora", set="fantasy_market", turn=18, emotion="confident", prop=("staff_crystal", "stand"),
                     pose={"rarm.raise": 24, "rarm.swing": 14, "rarm.bend": 62, "larm.raise": 16, "larm.bend": 14, "lleg.raise": 8,
                           "rleg.raise": 8, "head.turn": -26, "head.nod": -10}),
    "style_04": dict(avatar="s04:bolt", set="robot_workshop", turn=18, emotion="happy",
                     pose={"larm.raise": 14, "rarm.raise": 14, "larm.swing": 8, "rarm.swing": -6, "larm.bend": 22, "rarm.bend": 18,
                           "lleg.raise": 8, "rleg.raise": 8, "head.turn": 8, "head.nod": -8}),
    "style_05": dict(avatar="s05:rook", set="voxel_market", turn=22, emotion="confident", prop=("sword_crystal", "Left Arm"),
                     pose={"larm.swing": 14, "larm.raise": 18, "larm.bend": 18, "rarm.raise": 14, "rarm.bend": 26, "lleg.raise": 11,
                           "rleg.raise": 11, "head.turn": -18}),
    "style_06": dict(avatar="s06:vesper", set="gothic_library", turn=18, emotion="curious", prop=("journal", "chest"),
                     pose={"rarm.swing": 42, "rarm.raise": -2, "rarm.bend": 122, "rarm.fold": 34, "larm.swing": 12, "larm.bend": 84,
                           "larm.fold": 76, "lleg.raise": 4, "rleg.raise": 7, "head.turn": -16, "head.nod": -8, "head.tilt": 8}),
}


def inside_blender(job_path):
    import builtins
    import importlib

    import bpy
    from mathutils import Euler, Vector

    old = bpy.app.version < (4, 0, 0)
    names = {"Emission Color": "Emission", "Specular IOR Level": "Specular", "Subsurface Weight": "Subsurface"}
    builtins.BC_IN = lambda n: names.get(n, n) if old else n
    import jointed_rig
    import proplib
    import propinfo
    import sets
    job = json.load(open(job_path, encoding="utf-8"))
    r = math.radians
    for shot in job["shots"]:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sets._MATS_CLEAR() if hasattr(sets, "_MATS_CLEAR") else None
        proplib._MATS.clear()
        scene = bpy.context.scene
        built = sets.build(shot["set"], scene)
        sets.finish(built["look"])
        prefix, cid = styles.parse(shot["avatar"])
        rig = importlib.import_module(styles.STYLES[prefix][1]).import_cast(cid, name=cid, face_path=shot["face"])
        rig["root"].rotation_euler = (0.0, 0.0, r(shot["turn"]))
        p = lambda k: shot["pose"].get(k, 0.0)
        eul = {"Left Arm": (p("larm.swing"), p("larm.raise"), -p("larm.twist")), "Right Arm": (p("rarm.swing"), -p("rarm.raise"), p("rarm.twist")),
               "Left Leg": (p("lleg.swing"), p("lleg.raise"), -p("lleg.twist")), "Right Leg": (p("rleg.swing"), -p("rleg.raise"), p("rleg.twist")),
               "Head": (-p("head.nod"), p("head.tilt"), p("head.turn"))}
        radians = {part: tuple(r(a) for a in e) for part, e in eul.items()}
        for part, e in radians.items():
            joint = rig["joints"][part]
            joint.rotation_mode = "XZY" if part != "Head" else "XYZ"
            joint.rotation_euler = e
        for part, g in (("Left Elbow", "larm"), ("Right Elbow", "rarm")):
            radians[part] = (r(p(g + ".bend")), 0.0, r(p(g + ".fold")))
        jointed_rig.pose_frame(rig, radians)
        bpy.context.view_layer.update()
        if shot.get("prop"):
            name, where = shot["prop"]
            prop = proplib.build(name)
            if where == "stand":                                               # upright in the right hand
                fist = rig["parts"]["Right Arm"].matrix_world @ Vector((0.0, 0.0, -0.8))
                prop.location = (fist.x + 0.06, fist.y + 0.12, 3.25)
                prop.rotation_euler = (r(90), 0.0, 0.0)
            elif where == "chest":
                prop.parent = rig["joints"]["Torso"]
                prop.location = (-0.10, 0.46, -0.22)
                prop.scale = (0.74, 0.74, 0.74)
                prop.rotation_euler = (r(90), r(8), r(180))
            else:
                prop.parent = rig["parts"][where]
                loc, rot = propinfo.grip(name)
                prop.location = loc
                prop.rotation_euler = tuple(r(a) for a in rot)
        cam = bpy.data.cameras.new("cam")
        cam.lens = 41
        cam.dof.use_dof = True
        cam.dof.aperture_fstop = 0.5
        ob = bpy.data.objects.new("cam", cam)
        scene.collection.objects.link(ob)
        scene.camera = ob
        ob.location = (0.3, 7.8, 1.8)
        ob.rotation_euler = (Vector((0.0, 0.0, 3.05)) - ob.location).to_track_quat("-Z", "Y").to_euler()
        cam.dof.focus_distance = (Vector((0.0, 0.4, 3.6)) - ob.location).length
        lk = built["look"]
        scene.render.engine = "BLENDER_EEVEE" if old else "BLENDER_EEVEE_NEXT"
        scene.render.resolution_x, scene.render.resolution_y = 720, 900
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.exposure = lk.get("exposure", 0.0)
        if old:
            scene.eevee.taa_render_samples = 32
            scene.eevee.use_gtao = True
            scene.eevee.gtao_distance = 1.2
            scene.eevee.use_soft_shadows = True
            scene.eevee.shadow_cube_size = "1024"
            scene.eevee.shadow_cascade_size = "2048"
            scene.eevee.use_bloom = True
            scene.eevee.bloom_threshold = lk.get("bloom_threshold", 0.9)
            scene.eevee.bloom_intensity = lk.get("bloom", 0.3) * 0.12
            scene.eevee.use_ssr = True
        scene.render.filepath = shot["out"]
        bpy.ops.render.render(write_still=True)
        print("SHOT", shot["out"])


def main(wanted):
    import face_state
    import settings
    from PIL import Image, ImageDraw, ImageFont

    os.makedirs(OUT, exist_ok=True)
    job = {"shots": []}
    for sid, shot in SHOTS.items():
        if wanted and sid not in wanted:
            continue
        with open(styles.record_path(shot["avatar"], ROOT), encoding="utf-8") as f:
            rec = json.load(f)
        job["shots"].append(dict(shot, style=sid, face=face_state.compose(rec, shot["emotion"], 0.5),
                                 out=os.path.join(OUT, "shot_%s.png" % sid)))
    path = os.path.join(OUT, "shots.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(job, f)
    done = subprocess.run([settings.blender_exe(), "-b", "--python", os.path.abspath(__file__), "--", path],
                          capture_output=True, text=True, errors="replace")
    os.remove(path)
    if done.stdout.count("SHOT ") < len(job["shots"]):
        print(done.stdout[-3000:] + done.stderr[-3000:])
        sys.exit(1)
    try:
        fonts = os.path.join(ROOT, "assets", "fonts")
        font = ImageFont.truetype(os.path.join(fonts, sorted(x for x in os.listdir(fonts) if x.lower().endswith(".ttf"))[0]), 34)
    except (OSError, IndexError):
        font = ImageFont.load_default()
    for shot in job["shots"]:
        with open(os.path.join(ROOT, "production", "styles", shot["style"] + ".json"), encoding="utf-8") as f:
            title = json.load(f)["name"]
        ours = Image.open(shot["out"]).convert("RGB")
        ref = Image.open(os.path.join(REF, shot["style"] + ".png")).convert("RGB").resize((720, 900))
        pair = Image.new("RGB", (1452, 900), "white")
        pair.paste(ref, (0, 0))
        pair.paste(ours, (732, 0))
        draw = ImageDraw.Draw(pair)
        for x, text in ((20, "TARGET (your picture)"), (752, "BUILT: " + title)):
            draw.text((x, 850), text, font=font, fill="white", stroke_width=4, stroke_fill="black")
        pair.save(os.path.join(OUT, "compare_%s.png" % shot["style"]))
        print("done ->", os.path.join(OUT, "compare_%s.png" % shot["style"]))
    have = [os.path.join(OUT, "shot_%s.png" % s) for s in SHOTS]
    if all(os.path.isfile(p) for p in have):
        row = Image.new("RGB", (len(have) * 432 + (len(have) - 1) * 6, 540), "white")
        for i, p in enumerate(have):
            row.paste(Image.open(p).convert("RGB").resize((432, 540)), (i * 438, 0))
        row.save(os.path.join(OUT, "designs.png"))


if __name__ == "__main__":
    try:
        import bpy  # noqa: F401
    except ImportError:
        sys.path.insert(0, ROOT)
        main(sys.argv[1:])
    else:
        inside_blender(sys.argv[sys.argv.index("--") + 1])
