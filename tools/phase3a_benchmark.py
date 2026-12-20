"""Phase 3A benchmarks on the owner's PC: the Phase 2 regression baseline (blackboard_1b segment 0) under each three.js
profile, and the new romantic close-up scene. Every step is separate and bounded; nothing renders until the owner has
approved the budget that `budget` prints (docs/PHASE3A_PC_RUN.md).

    python tools/phase3a_benchmark.py budget                       the proposed render and export budget (prints only)
    python tools/phase3a_benchmark.py prepare --cast lead_a=s02:<id>,lead_b=s02:<id> --adults-confirmed
                                                                    write the romance benchmark clip (owner-confirmed adults)
    python tools/phase3a_benchmark.py bake                         bake the romance benchmark (faces composed), no drawing
    python tools/phase3a_benchmark.py export [--romance-cast]      one Blender export session (4 lighting presets), no frames
    python tools/phase3a_benchmark.py render threejs --scene baseline|romance --quality balanced --frames 1-3 [--effects ...]
    python tools/phase3a_benchmark.py render blender --scene romance --frames 1-3
    python tools/phase3a_benchmark.py calibrate --scene baseline --threejs-run <run>   (stores the "post" picture path's scale)
    python tools/phase3a_benchmark.py compare --scene baseline|romance --threejs-run <run>

The baseline reuses tools/phase2_benchmark.py (its bake, Blender frames and export in out/phase2). The romance scene uses
out/phase3a/romance with the same commands. Measured per run: wall time, first frame, per-frame draw and save times,
GPU string and (on Windows) GPU 3D-engine use sampled once a second, Node and page memory and the machine's free-memory
drop (browser + Node + anything else running, an upper bound), frame completeness (every PNG and its sha256).
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "bounce" / "core"))
import phase2_benchmark as P2  # noqa: E402

BENCH = ROOT / "renderers" / "threejs" / "benchmarks" / "romance_closeup"
CLIP = ROOT / "bounce" / "clips" / "bench_romance_closeup"
OUT_ROMANCE = ROOT / "out" / "phase3a" / "romance"
SLOTS = ("lead_a", "lead_b")
WORD_S = 0.24                                    # synthetic narration pace for the benchmark (no voice is recorded)

# Phase 2 measurements on the owner's PC (i7-4790, HD 4600), the basis of the estimates below
P2_BLENDER_S_PER_FRAME = 602.0 / 114
P2_THREEJS_S_PER_FRAME = 20.5 / 114              # fix3: 4.7 s + 15.8 s for 114 frames, preview profile, with saving
POST_COST = dict(preview=1.0, fast=0.8, balanced=1.6, high=2.6)   # assumed multipliers until measured (bloom, DOF passes)


def romance_frames():
    plan = json.loads((BENCH / "plan.template.json").read_text(encoding="utf-8"))
    return int(round((len(plan["beats"][0]["text"].split()) * WORD_S + 0.4) * 24))


THREEJS_STOP_S = 10 * 60                         # per three.js run (Phase 2 allowed 30 minutes; it needed 21 s)


def budget(romance_frames_count=None):
    rf = romance_frames_count or romance_frames()
    rows = [("export", "Blender: re-export Kai, Nora, the pizza box and the classroom for bright_everyday, plus the classroom "
                       "for emotional_closeup, warm_afternoon and night_interior (no frames)", "about 1 minute", "~22 s in Phase 2 for 4 assets")]
    for q in ("balanced", "high"):
        s = 114 * P2_THREEJS_S_PER_FRAME * POST_COST[q]
        rows.append(("baseline three.js %s" % q, "114 frames of blackboard_1b seg 0 at 540x960", "%.0f s" % s,
                     "stop at 10 minutes"))
    rows.append(("baseline three.js high, bloom=off and dof=off", "frames 1-3 each, to price each effect on its own",
                 "under 1 minute", "stop at 5 minutes"))
    rows.append(("romance three.js high", "%d frames at 540x960" % rf, "%.0f s" % (rf * P2_THREEJS_S_PER_FRAME * POST_COST["high"]),
                 "stop at 10 minutes"))
    rows.append(("romance Blender reference", "%d frames at 540x960, 8 samples (needed to calibrate emotional_closeup and "
                 "to compare looks)" % rf, "about %.0f minutes" % (rf * P2_BLENDER_S_PER_FRAME / 60), "stop at 30 minutes"))
    total = 60 + 114 * P2_THREEJS_S_PER_FRAME * (POST_COST["balanced"] + POST_COST["high"]) + 60 + \
        rf * P2_THREEJS_S_PER_FRAME * POST_COST["high"] + rf * P2_BLENDER_S_PER_FRAME
    return rows, total


def cmd_budget(a):
    rows, total = budget()
    print("Proposed Phase 3A benchmark budget (owner's PC; nothing runs until it is approved):")
    for name, what, est, stop in rows:
        print("  - %s: %s. Estimate %s (%s)." % (name, what, est, stop))
    print("Total about %.0f minutes, almost all of it the Blender reference of the romance scene. One job at a time; free "
          "memory floor 1.5 GB." % (total / 60))


def _parse_cast(text):
    cast = {}
    for part in (text or "").split(","):
        slot, _, avatar = part.partition("=")
        if slot.strip():
            cast[slot.strip()] = avatar.strip()
    if set(cast) != set(SLOTS):
        raise SystemExit("--cast needs exactly %s, e.g. lead_a=s02:<id>,lead_b=s02:<id>" % " and ".join(SLOTS))
    return cast


def prepare(cast, adults_confirmed, clip=CLIP):
    """Write the romance benchmark clip. Refuses unless the owner confirmed both characters are adults."""
    import glb_assets
    if not adults_confirmed:
        raise SystemExit("the romantic benchmark needs two characters the owner has confirmed are adults: ask the owner, "
                         "then pass --adults-confirmed. No character's age is recorded in its file, so it is never assumed.")
    for slot, avatar in cast.items():
        if not re.fullmatch(r"s02:[a-z0-9_]+", avatar) or "character:" + avatar not in glb_assets.ASSETS:
            raise SystemExit("%s=%s is not an exportable Style 02 R6 character" % (slot, avatar))
    if len(set(cast.values())) != 2:
        raise SystemExit("the two cast slots need two different characters")
    plan = json.loads((BENCH / "plan.template.json").read_text(encoding="utf-8"))
    plan["cast"] = dict(cast)
    text = plan["beats"][0]["text"]
    words = text.split()
    times = [[round(i * WORD_S, 3), round((i + 1) * WORD_S, 3)] for i in range(len(words))]
    clip.mkdir(parents=True, exist_ok=True)
    (clip / "plan.json").write_text(json.dumps(plan, indent=1) + "\n", encoding="utf-8")
    (clip / "timings.json").write_text(json.dumps(dict(words=words, times=times, duration=round(len(words) * WORD_S + 0.4, 3)),
                                                  indent=0) + "\n", encoding="utf-8")
    (clip / "script.txt").write_text(text + "\n", encoding="utf-8")
    (clip / "project.json").write_text(json.dumps(dict(renderer="threejs", benchmark=True, publishable=False,
                                                       adults_confirmed_by_owner=True), indent=1) + "\n", encoding="utf-8")
    shutil.copyfile(ROOT / "bounce" / "clips" / "blackboard_1b" / "story.py", clip / "story.py")
    return clip


def cmd_prepare(a):
    clip = prepare(_parse_cast(a.cast), a.adults_confirmed)
    print("romance benchmark clip written: %s (diagnostic only, never published)" % clip.relative_to(ROOT))


def _use_scene(name):
    """Point phase2_benchmark's functions at a scene: baseline = its own folders, romance = out/phase3a/romance."""
    if name == "romance":
        P2.OUT = OUT_ROMANCE
        P2.CLIP = CLIP
        bake = OUT_ROMANCE / "bake.v2.json"
        if bake.is_file():
            n = P2.COUNT = len(json.loads(bake.read_text(encoding="utf-8"))["frames"])
            P2.COMPARE_FRAMES = tuple(sorted({1, max(1, n // 3), max(1, 2 * n // 3), n}))
    return P2


LIGHTING = ("bright_everyday", "emotional_closeup", "warm_afternoon", "night_interior")


def cmd_export(a):
    """One Blender session: the Phase 2 assets again (glb_assets.py changed in Phase 3A, so every key is new) and the
    classroom once per romantic preset; with --romance-cast also the two benchmark characters. No frames."""
    import settings
    import glb_assets
    assets = list(glb_assets.DEFAULT_EXPORT)
    if a.romance_cast:
        plan = json.loads((CLIP / "plan.json").read_text(encoding="utf-8"))
        assets += ["character:" + v for v in plan["cast"].values()]
    out = ROOT / "out" / "phase3a"
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    r = subprocess.run([settings.blender_exe(), "-b", "--factory-startup", "--python", str(ROOT / "tools" / "export_glb.py"),
                        "--", "--assets"] + assets + ["--lighting"] + list(LIGHTING) +
                       ["--report", str(out / "export_report.json")])
    if r.returncode:
        raise SystemExit("the Blender export failed")
    rep = json.loads((out / "export_report.json").read_text(encoding="utf-8"))
    rep["wall_s"] = round(time.perf_counter() - t0, 2)
    (out / "export.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print("exported %d asset files in %.1f s" % (len(rep["assets"]), rep["wall_s"]))


def cmd_bake(a):
    import importlib.util
    from bounce import run as brun
    import bake_v2
    if not (CLIP / "plan.json").is_file():
        raise SystemExit("prepare the romance benchmark first (its cast needs the owner's confirmation)")
    spec = importlib.util.spec_from_file_location("bench_romance", CLIP / "story.py")
    story = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(story)
    t0 = time.perf_counter()
    v1 = brun.bake_scene(story.build(0), story.FPS, 0)
    v2 = bake_v2.from_v1(json.loads(v1), ROOT, clip=CLIP.name, segment=0, first_frame=0)
    problems = bake_v2.validate(v2, ROOT, check_files=True)
    OUT_ROMANCE.mkdir(parents=True, exist_ok=True)
    (OUT_ROMANCE / "bake.v1.json").write_bytes(v1)
    (OUT_ROMANCE / "bake.v2.json").write_text(json.dumps(v2, separators=(",", ":")), encoding="utf-8")
    P2.OUT = OUT_ROMANCE
    P2.save("bake.json", dict(seconds=round(time.perf_counter() - t0, 3), frames=len(v2["frames"]), problems=problems))
    if problems:
        raise SystemExit("the romance bake is invalid: %s" % problems[:5])
    print("romance bake ok: %d frames, lighting %s" % (len(v2["frames"]), v2["scene"]["lighting"]))


class GpuSampler:
    """Windows only: the GPU's 3D engine use, once a second, from the built-in typeperf (nothing installed). Elsewhere,
    or if the counter does not exist, it records nothing and says so."""

    COUNTER = r"\GPU Engine(*engtype_3D)\Utilization Percentage"

    def __init__(self):
        self.samples, self.note, self.proc = [], None, None

    def __enter__(self):
        if sys.platform != "win32" or not shutil.which("typeperf"):
            self.note = "GPU use not measured (needs Windows typeperf)"
            return self
        self.proc = subprocess.Popen(["typeperf", self.COUNTER, "-si", "1"], stdout=subprocess.PIPE,
                                     stderr=subprocess.DEVNULL, text=True)
        threading.Thread(target=self._read, daemon=True).start()
        return self

    def _read(self):
        for line in self.proc.stdout:
            cells = [c.strip('"') for c in line.strip().split('","')]
            vals = []
            for c in cells[1:]:
                try:
                    vals.append(float(c))
                except ValueError:
                    pass
            if vals:
                self.samples.append(round(sum(vals), 1))       # all 3D engine instances of all processes

    def __exit__(self, *exc):
        if self.proc:
            self.proc.terminate()
        return False

    def result(self):
        if not self.samples:
            return dict(measured=False, note=self.note or "the GPU counter gave no samples")
        s = sorted(self.samples)
        return dict(measured=True, samples=len(s), mean_pct=round(sum(s) / len(s), 1), p90_pct=s[int(0.9 * (len(s) - 1))],
                    max_pct=s[-1])


def cmd_render(a):
    _use_scene(a.scene)
    run = a.run or (a.quality + ("_" + a.effects.replace("=", "").replace(",", "_") if a.effects else ""))
    if a.renderer == "threejs":
        orig = P2._render_threejs

        def with_profile(folder, first, last, budget, browser):
            from bounce.tools import threejs_render
            import threejs_profiles
            report = folder.parent / ("capture_%d-%d.json" % (first, last))
            real = threejs_render.draw
            try:
                threejs_render.draw = lambda *x, **k: real(*x, **dict(k, quality=a.quality,
                                                                     effects=threejs_profiles.parse_overrides(a.effects)))
                info = orig(folder, first, last, min(budget, THREEJS_STOP_S), browser)
            finally:
                threejs_render.draw = real
            rep = json.loads(report.read_text(encoding="utf-8")) if report.is_file() else {}
            info.update(profile=rep.get("profile"), page_heap_peak_mb=rep.get("page_heap_peak_mb"),
                        combined_mem_drop_mb=rep.get("combined_mem_drop_mb"),
                        frames_with_sha256=sum(1 for f in rep.get("frames", []) if f.get("sha256")))
            return info

        P2._render_threejs = with_profile
    tag = a.renderer + ("" if a.renderer == "blender" else "_" + run)
    with GpuSampler() as gpu:
        try:
            P2.cmd_render(argparse.Namespace(renderer=a.renderer, frames=a.frames, browser=a.browser,
                                             run=None if a.renderer == "blender" else run))
        finally:
            rec = P2.load("render_%s.json" % tag)
            if rec and rec.get("runs"):
                rec["runs"][-1]["gpu_use"] = gpu.result()
                P2.save("render_%s.json" % tag, rec)


def cmd_calibrate(a):
    """Like phase2_benchmark calibrate, but a run drawn with post effects stores its scale under by_pipeline["post"] and
    keeps the Phase 2 ("plain") scale as it is."""
    _use_scene(a.scene)
    path_of = lambda preset: ROOT / "renderers" / "threejs" / "calibration" / ("%s.json" % preset)   # noqa: E731
    preset = json.loads((P2.OUT / "bake.v2.json").read_text(encoding="utf-8"))["scene"]["lighting"]
    before = json.loads(path_of(preset).read_text(encoding="utf-8")) if path_of(preset).is_file() else None
    scene = P2.OUT / ("threejs_" + a.threejs_run) / "threejs" / "scene.json"
    import threejs_scene
    pipe = threejs_scene.pipeline(json.loads(scene.read_text(encoding="utf-8"))["render"]) if scene.is_file() else "plain"
    P2.cmd_calibrate(argparse.Namespace(threejs_run=a.threejs_run))
    new = json.loads(path_of(preset).read_text(encoding="utf-8"))
    if pipe == "post":
        merged = dict(before or new)
        merged.setdefault("pipeline", "plain")
        merged.setdefault("by_pipeline", {})["post"] = new["exposure_scale"]
        merged.setdefault("measured_by_pipeline", {})["post"] = new["measured"]
        if before is None:
            merged["exposure_scale"], merged["pipeline"] = new["exposure_scale"], "post"
        path_of(preset).write_text(json.dumps(merged, indent=1) + "\n", encoding="utf-8")
        print("stored as the post-effects scale; the plain (Phase 2) scale is kept")


def cmd_compare(a):
    _use_scene(a.scene)
    P2.cmd_compare(argparse.Namespace(threejs_run=a.threejs_run))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("budget")
    p = sub.add_parser("prepare")
    p.add_argument("--cast", required=True)
    p.add_argument("--adults-confirmed", action="store_true",
                   help="only when the owner has said both characters are adults")
    sub.add_parser("bake")
    e = sub.add_parser("export")
    e.add_argument("--romance-cast", action="store_true", help="also export the two romance benchmark characters")
    r = sub.add_parser("render")
    r.add_argument("renderer", choices=["blender", "threejs"])
    r.add_argument("--scene", choices=["baseline", "romance"], required=True)
    r.add_argument("--frames", required=True)
    r.add_argument("--quality", default="balanced", choices=["fast", "balanced", "high", "preview"])
    r.add_argument("--effects")
    r.add_argument("--run")
    r.add_argument("--browser", default="auto", choices=["auto", "msedge", "chrome", "bundled"])
    k = sub.add_parser("calibrate")
    k.add_argument("--scene", choices=["baseline", "romance"], required=True)
    k.add_argument("--threejs-run", required=True)
    c = sub.add_parser("compare")
    c.add_argument("--scene", choices=["baseline", "romance"], required=True)
    c.add_argument("--threejs-run", required=True)
    a = ap.parse_args(argv)
    dict(budget=cmd_budget, prepare=cmd_prepare, bake=cmd_bake, export=cmd_export, render=cmd_render, calibrate=cmd_calibrate,
         compare=cmd_compare)[a.cmd](a)


if __name__ == "__main__":
    main()
