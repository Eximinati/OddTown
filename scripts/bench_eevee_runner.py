"""Host desktop EEVEE benchmark runner (called by scripts/host_eevee_benchmark.ps1)."""
import argparse
import os
import sys

import bpy
from mathutils import Vector

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "blender"))
sys.path.insert(0, os.path.join(REPO, "bounce", "render"))
sys.path.insert(0, os.path.join(REPO, "bounce", "render", "setlib"))

import sets
import classroom
import stylized_import
import lighting_presets


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=["single", "anim48", "anim120", "final24"], required=True)
    p.add_argument("--out", required=True)
    return p.parse_args(argv)


def main():
    args = parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    lighting_presets.configure_eevee_quality(sc, samples=24)

    classroom.build(None, "room", variant="bright_daytime_classroom")
    rig = stylized_import.import_stylized_character("kai_v2", {"face": "happy", "accessory": "backpack"})
    rig["root"].location = (0.0, 5.2, 0.0)
    rig["root"].rotation_euler = (0.0, 0.0, 3.14159)

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 42.0
    cam = bpy.data.objects.new("Cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam

    if args.mode == "final24":
        sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
    else:
        sc.render.resolution_x, sc.render.resolution_y = 540, 960
    sc.render.resolution_percentage = 100

    n_frames = {"single": 1, "anim48": 48, "anim120": 120, "final24": 24}[args.mode]
    os.makedirs(args.out if n_frames > 1 else os.path.dirname(args.out), exist_ok=True)

    for f in range(n_frames):
        t = f / 24.0
        # Subtle walk bounce + camera push
        rig["root"].location.y = 5.2 - t * 0.6
        rig["joints"]["Left Arm"].rotation_euler = (0.4 * math.sin(t * 6.0), 0, 0) if "math" in globals() else (0, 0, 0)
        cam.location = (2.8 - t * 0.25, -4.5 + t * 0.35, 3.8)
        cam.rotation_euler = (Vector((0, 6.0, 3.3)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.frame_set(f + 1)
        sc.render.filepath = f"{args.out}.png" if n_frames == 1 else os.path.join(args.out, f"{f + 1:04d}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    import math
    main()
