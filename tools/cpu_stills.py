"""Draw a few still pictures of a story on the PROCESSOR only (Cycles CPU, no graphics card; --gpu = the card), to judge framing, lighting
and materials without a render.

    python tools/cpu_stills.py <clip> <seg>:<t>[,<t>...] [<seg>:<t>...] [--res 360x640] [--samples 6] [--out DIR] [--sheet]

Example:  python tools/cpu_stills.py blackboard_1b 0:0.5,1.5 3:2.0 --sheet
Each time is seconds inside that segment. One Blender process at a time; about 10-60 s per picture at this size.
Output: <out>/<clip>_s<seg>_t<time>.png (+ a sheet). Writes only under renders/phase_1b (or --out).
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import settings  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clip")
    ap.add_argument("specs", nargs="+", help="seg:t,t,...")
    ap.add_argument("--res", default="360x640")
    ap.add_argument("--samples", type=int, default=6)
    ap.add_argument("--out", default=None)
    ap.add_argument("--sheet", action="store_true")
    ap.add_argument("--look", default=None)
    ap.add_argument("--gpu", action="store_true", help="use the graphics card (settings.json Blender) instead of the processor")
    a = ap.parse_args()
    clip = os.path.join(ROOT, "bounce", "clips", a.clip)
    out = a.out or os.path.join(ROOT, "renders", "phase_1b", "stills", a.clip)
    os.makedirs(out, exist_ok=True)
    made = []
    for spec in a.specs:
        seg, ts = spec.split(":")
        work = os.path.join(out, "_work", "seg" + seg)
        env = dict(os.environ, SEG=seg)
        r = subprocess.run([sys.executable, os.path.join(ROOT, "bounce", "run.py"), os.path.join(clip, "story.py"),
                            "--fps", "24", "--out", work, "--curves"], env=env, capture_output=True, text=True)
        if not os.path.isfile(os.path.join(work, "bake.json")):
            sys.exit("bake failed: " + (r.stdout + r.stderr)[-1500:])
        n = len(json.load(open(os.path.join(work, "bake.json")))["frames"])
        times = [float(x) for x in ts.split(",")]
        nums = [min(n, int(round(t * 24)) + 1) for t in times]
        fdir = os.path.join(work, "frames")
        cmd = [settings.blender_exe(), "-b", "--python", os.path.join(ROOT, "bounce", "render", "blender_render.py"),
               "--", os.path.join(work, "bake.json"), fdir, "--res", a.res, "--samples", str(a.samples), "--blur", "0",
               "--quality", "final", "--only", ",".join(map(str, nums))]
        if not a.gpu:
            cmd += ["--engine", "cpu"]
        if a.look:
            cmd += ["--look", a.look]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if "RENDERED" not in r.stdout:
            sys.exit("render failed:\n" + r.stdout[-2500:] + r.stderr[-1500:])
        for t, k in zip(times, nums):
            dst = os.path.join(out, "%s_s%s_t%05.2f.png" % (a.clip, seg, t))
            shutil.copyfile(os.path.join(fdir, "%04d.png" % k), dst)
            made.append(dst)
            print(dst, flush=True)
    if a.sheet and made:
        import cv2
        import numpy as np
        ims = [cv2.imread(p) for p in made]
        h = min(i.shape[0] for i in ims)
        ims = [cv2.resize(i, (int(i.shape[1] * h / i.shape[0]), h)) for i in ims]
        cols = min(len(ims), 6)
        rows = []
        for k in range(0, len(ims), cols):
            row = ims[k:k + cols]
            while len(row) < cols:
                row.append(np.zeros_like(ims[0]))
            rows.append(np.hstack(row))
        sp = os.path.join(out, "sheet_%s.jpg" % "_".join(s.replace(":", "-").replace(",", "_") for s in a.specs)[:80])
        cv2.imwrite(sp, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88])
        print("sheet", sp)


if __name__ == "__main__":
    main()
