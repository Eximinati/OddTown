"""Phase 3B diagnostic previews: bake a scene module, draw it with Blender (and/or write the shared Bake v2 for the
Three.js player), then a contact sheet and a short MP4. Diagnostic only: never a commercial path.

    python tools/p3b_preview.py <scene.py> --scene hug --out renders/phase_3b/previews/hug [--res 360x640] [--fps 24]
        [--frames 1-40 | --only 30,92] [--samples 16] [--blender PATH] [--no-render] [--v2]

Writes <out>/bake.json (v1, what Blender reads), <out>/bake.v2.json with --v2 (what the Three.js player reads),
<out>/frames/*.png, <out>/contact_sheet.png, <out>/preview.mp4 and <out>/timing.json (seconds per frame).
"""
import argparse
import importlib.util
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT] + [os.path.join(ROOT, "bounce", d) for d in ("core", "moves", "camera")] + [os.path.join(ROOT, "tools")]
os.environ.setdefault("ODDTOWN_MODE", "diagnostic")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("scene_file")
    ap.add_argument("--scene")
    ap.add_argument("--out", required=True)
    ap.add_argument("--res", default="360x640")
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--frames")
    ap.add_argument("--only", help="just these frames, e.g. 30,92: several stills of one bake in one Blender launch")
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--blender", default=os.environ.get("BLENDER", ""))
    ap.add_argument("--quality", default="preview")
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--v2", action="store_true")
    ap.add_argument("--every", type=int, default=4)
    a = ap.parse_args(argv)
    if os.environ.get("ODDTOWN_MODE") != "diagnostic":
        sys.exit("p3b_preview draws diagnostic previews only")
    if a.scene:
        os.environ["SCENE"] = a.scene
    spec = importlib.util.spec_from_file_location("p3b_scene", a.scene_file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    from bounce import run
    S = mod.build()
    out = os.path.abspath(a.out)
    os.makedirs(os.path.join(out, "frames"), exist_ok=True)
    t0 = time.time()
    baked = run.bake_scene(S, a.fps, 0)
    with open(os.path.join(out, "bake.json"), "wb") as f:
        f.write(baked)
    timing = dict(bake_s=round(time.time() - t0, 2), frames=len(json.loads(baked)["frames"]))
    if a.v2:
        import bake_v2
        v2 = bake_v2.from_v1(json.loads(baked))
        with open(os.path.join(out, "bake.v2.json"), "w", encoding="utf-8") as f:
            json.dump(v2, f)
    if not a.no_render:
        cmd = [a.blender or "blender", "-b", "--python-exit-code", "1", "--python", os.path.join(ROOT, "bounce", "render", "blender_render.py"), "--",
               os.path.join(out, "bake.json"), os.path.join(out, "frames"), "--res", a.res, "--samples", str(a.samples),
               "--blur", "0", "--dof", "0", "--quality", a.quality]
        if a.frames:
            cmd += ["--frames", a.frames]
        if a.only:
            cmd += ["--only", a.only]
        t1 = time.time()
        r = subprocess.run(cmd, capture_output=True, text=True)
        with open(os.path.join(out, "blender.log"), "w", encoding="utf-8") as f:
            f.write(r.stdout + "\n--- stderr ---\n" + r.stderr)
        if "RENDERED" not in r.stdout or r.returncode != 0:
            print(r.stdout[-3000:], r.stderr[-3000:])
            sys.exit("Blender render failed (exit %d); full log in %s" % (r.returncode, os.path.join(out, "blender.log")))
        dev = [ln for ln in r.stdout.splitlines() if ln.startswith("cycles_gpu:")]
        if dev:
            print(dev[0])
            timing["device"] = dev[0]
        n = len([f for f in os.listdir(os.path.join(out, "frames")) if f.endswith(".png")])
        timing.update(blender_s=round(time.time() - t1, 1), drawn=n, s_per_frame=round((time.time() - t1) / max(1, n), 2))
        import p3b_sheets
        p3b_sheets.frames(os.path.join(out, "frames"), os.path.join(out, "contact_sheet.png"), every=a.every,
                          label="%s  %s  %s  Blender %s (diagnostic)" % (S.name, a.scene or "", a.res, a.quality))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(a.fps), "-pattern_type", "glob", "-i",
                        os.path.join(out, "frames", "*.png"), "-pix_fmt", "yuv420p", "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2",
                        os.path.join(out, "preview.mp4")], check=False)
    with open(os.path.join(out, "timing.json"), "w", encoding="utf-8") as f:
        json.dump(timing, f, indent=1)
    print(json.dumps(timing))


if __name__ == "__main__":
    main()
