"""Draw a few still frames of one story beat from the CURRENT plan, without rendering the video.

    python bounce/tools/story_still.py <clip> <beat> <t1,t2,...> [--res 270x480] [--samples 8] [--out DIR]

`t` is seconds from the start of the beat. The beat is built and baked from plan.json in memory, written to
<out>/<clip>_b<beat>/bake.json, and only the asked frames are drawn (Blender 3.6 or newer, whatever settings.json names).
Takes the GPU lock, so it refuses politely while a render runs. Nothing under <clip>/segs is touched. Phase 2 stabilization.
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
B = HERE.parent
ROOT = B.parent
sys.path[:0] = [str(ROOT), str(B / "core"), str(B / "moves"), str(B / "camera"), str(HERE)]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("clip")
    ap.add_argument("beat", type=int)
    ap.add_argument("times")
    ap.add_argument("--res", default="270x480")
    ap.add_argument("--samples", type=int, default=8)
    ap.add_argument("--out", default=str(ROOT / "renders" / "stills"))
    a = ap.parse_args(argv)
    import make_video
    import settings
    from bounce import run
    from bounce.core import joblock

    clip = Path(make_video.clip_dir(a.clip))
    story = make_video._story(str(clip))
    os.environ["SEG"] = str(a.beat)
    scene = story.build(a.beat)
    data = json.loads(run.bake_scene(scene, story.FPS, a.beat))
    frames = sorted({min(len(data["frames"]), max(1, int(round(float(t) * story.FPS)) + 1)) for t in a.times.split(",")})
    out = Path(a.out) / ("%s_b%d" % (a.clip, a.beat))
    out.mkdir(parents=True, exist_ok=True)
    (out / "bake.json").write_text(json.dumps(data), encoding="utf8")
    cmd = [settings.blender_exe(), "-b", "--python", str(B / "render" / "blender_render.py"), "--", str(out / "bake.json"),
           str(out), "--res", a.res, "--samples", str(a.samples), "--blur", "0", "--quality", "preview",
           "--only", ",".join(map(str, frames))]
    with joblock.JobLock(joblock.GPU_LOCK, "story_still.py %s %d" % (a.clip, a.beat)):
        res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode:
        print(res.stdout[-1500:], res.stderr[-1500:], file=sys.stderr)
        return res.returncode
    for f in frames:
        print(out / ("%04d.png" % f))
    return 0


if __name__ == "__main__":
    sys.exit(main())
