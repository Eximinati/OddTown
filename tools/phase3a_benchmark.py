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


# Measured on the owner's PC at e257661 (blackboard_1b, 540x960): per frame with saving, plus one browser start-up per run
PC_S_PER_FRAME = dict(balanced=0.134, high=0.208)
PC_STARTUP_S = 12.0
VARIANT_BLENDER_FRAMES = (43, 87)                # section 10: the two close-ups (Nora, then Kai) of the lighting variants
VARIANT_SAMPLE_RANGES = ("1-24", "44-49")        # section 11: with 43, 31 frames without an effect, for a sampled calibration
P2_BLENDER_START_S = 25.0                        # Blender start-up per call, measured in section 10


def budget(romance_frames_count=None):
    """PC run section 12 (lighting model 3): three.js only, every Blender frame is reused. Per preset: draw, calibrate,
    redraw to confirm, and a second calibration pass only when the confirm run is more than 1% off (moonlight was 2.9% off
    in section 11). Estimated from the PC's own section 10 and 11 measurements."""
    rf = romance_frames_count or romance_frames()
    three = lambda q, n: n * PC_S_PER_FRAME[q] + PC_STARTUP_S    # noqa: E731
    rows = [
        ("baseline three.js preview and balanced", "114 frames per run: calibrate each path, confirm (4-6 runs)",
         "%.0f-%.0f s" % (4 * three("balanced", 114), 6 * three("balanced", 114)), "stop at 10 minutes each"),
        ("romance three.js balanced and high", "%d frames per run: calibrate, confirm, and high for the motes (3-4 runs)" % rf,
         "%.0f-%.0f s" % (2 * three("balanced", rf) + three("high", rf), 3 * three("balanced", rf) + three("high", rf)),
         "stop at 10 minutes each"),
        ("golden hour and moonlight", "three.js high, %d frames per run: calibrate on the sampled frames, confirm "
         "(2-3 runs each)" % rf, "%.0f-%.0f s" % (4 * three("high", rf), 6 * three("high", rf)), "stop at 10 minutes each"),
        ("pictures", "montages of frames already drawn (no rendering)", "a few seconds", "-"),
    ]
    total = 6 * three("balanced", 114) + 3 * three("balanced", rf) + three("high", rf) + 6 * three("high", rf)
    return rows, total


def cmd_budget(a):
    rows, total = budget()
    print("Phase 3A re-check, lighting model 3 (owner's PC, three.js only; estimates from the PC's own runs):")
    for name, what, est, stop in rows:
        print("  - %s: %s. Estimate %s (%s)." % (name, what, est, stop))
    print("At most about %.0f minutes, all of it three.js; Blender draws nothing. One job at a time; free "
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


BENCHMARK_ONLY = ("benchmark-only adult versions named by the owner for this diagnostic test; canon, character files and "
                  "approval status are unchanged, and nothing here makes them production or main characters")


def prepare(cast, adults_confirmed, clip=CLIP, ages=None):
    """Write the romance benchmark clip. Refuses unless the owner confirmed both characters are adults; the ages the owner
    gave (benchmark versions only) are recorded, never written to a character's or series' file."""
    import glb_assets
    if not adults_confirmed:
        raise SystemExit("the romantic benchmark needs two characters the owner has confirmed are adults: ask the owner, "
                         "then pass --adults-confirmed. No character's age is recorded in its file, so it is never assumed.")
    for slot, avatar in cast.items():
        if not re.fullmatch(r"s02:[a-z0-9_]+", avatar) or "character:" + avatar not in glb_assets.ASSETS:
            raise SystemExit("%s=%s is not an exportable Style 02 R6 character" % (slot, avatar))
    if len(set(cast.values())) != 2:
        raise SystemExit("the two cast slots need two different characters")
    ages = dict(ages or {})
    if set(ages) - set(SLOTS) or any(not (isinstance(v, int) and v >= 18) for v in ages.values()):
        raise SystemExit("--ages takes lead_a=<age>,lead_b=<age>, each 18 or over, as the owner gave them")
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
    meta = dict(renderer="threejs", benchmark=True, publishable=False, adults_confirmed_by_owner=True)
    if ages:
        meta.update(benchmark_ages={cast[k]: v for k, v in sorted(ages.items())}, note=BENCHMARK_ONLY)
    (clip / "project.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    shutil.copyfile(ROOT / "bounce" / "clips" / "blackboard_1b" / "story.py", clip / "story.py")
    return clip


def _parse_ages(text):
    ages = {}
    for part in (text or "").split(","):
        slot, _, age = part.partition("=")
        if slot.strip():
            try:
                ages[slot.strip()] = int(age)
            except ValueError:
                raise SystemExit("--ages takes lead_a=<age>,lead_b=<age>")
    return ages


def cmd_prepare(a):
    clip = prepare(_parse_cast(a.cast), a.adults_confirmed, ages=_parse_ages(a.ages))
    print("romance benchmark clip written: %s (diagnostic only, never published)" % clip.relative_to(ROOT))


def romance_paths(lighting=None):
    """The romance clip and output folder; a lighting variant (golden hour, moonlight) gets its own of each."""
    if lighting in (None, "", PLAN_LIGHTING):
        return CLIP, OUT_ROMANCE
    if lighting not in LIGHTING:
        raise SystemExit("--lighting must be one of %s" % ", ".join(LIGHTING))
    return CLIP.parent / ("%s_%s" % (CLIP.name, lighting)), OUT_ROMANCE.parent / ("romance_%s" % lighting)


def _use_scene(name, lighting=None):
    """Point phase2_benchmark's functions at a scene: baseline = its own folders, romance = out/phase3a/romance (or
    romance_<preset> for a lighting variant)."""
    if lighting and name != "romance":
        raise SystemExit("--lighting is only for the romance scene")
    if name == "romance":
        clip, out = romance_paths(lighting)
        P2.OUT = out
        P2.CLIP = clip
        bake = out / "bake.v2.json"
        if bake.is_file():
            n = P2.COUNT = len(json.loads(bake.read_text(encoding="utf-8"))["frames"])
            P2.COMPARE_FRAMES = tuple(sorted({1, max(1, n // 3), max(1, 2 * n // 3), n}))
    return P2


LIGHTING = ("bright_everyday", "emotional_closeup", "warm_afternoon", "night_interior")
PLAN_LIGHTING = "emotional_closeup"              # the template's preset; golden hour and moonlight are variants of it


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
    clip, out = romance_paths(a.lighting)
    if clip != CLIP:                                  # a lighting variant: the same plan with another preset
        shutil.rmtree(clip, ignore_errors=True)
        shutil.copytree(CLIP, clip)
        plan = json.loads((clip / "plan.json").read_text(encoding="utf-8"))
        for beat in plan["beats"]:
            beat["lighting"] = a.lighting
        (clip / "plan.json").write_text(json.dumps(plan, indent=1) + "\n", encoding="utf-8")
    spec = importlib.util.spec_from_file_location("bench_romance", clip / "story.py")
    story = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(story)
    t0 = time.perf_counter()
    v1 = brun.bake_scene(story.build(0), story.FPS, 0)
    v2 = bake_v2.from_v1(json.loads(v1), ROOT, clip=clip.name, segment=0, first_frame=0)
    problems = bake_v2.validate(v2, ROOT, check_files=True)
    out.mkdir(parents=True, exist_ok=True)
    (out / "bake.v1.json").write_bytes(v1)
    (out / "bake.v2.json").write_text(json.dumps(v2, separators=(",", ":")), encoding="utf-8")
    P2.OUT = out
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
    _use_scene(a.scene, a.lighting)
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
    blender_run = None
    if a.renderer == "blender" and a.effects:
        if a.effects.replace(" ", "") != "dof=off":
            raise SystemExit("a Blender reference takes only --effects dof=off (its automatic focus blur off)")
        P2.BLENDER_DOF, blender_run = "-1", "dofoff"
    tag = a.renderer + ("_" + blender_run if blender_run else "" if a.renderer == "blender" else "_" + run)
    with GpuSampler() as gpu:
        try:
            P2.cmd_render(argparse.Namespace(renderer=a.renderer, frames=a.frames, browser=a.browser,
                                             run=blender_run if a.renderer == "blender" else run))
        finally:
            rec = P2.load("render_%s.json" % tag)
            if rec and rec.get("runs"):
                rec["runs"][-1]["gpu_use"] = gpu.result()
                P2.save("render_%s.json" % tag, rec)


def calibrate_sampled(a, min_frames=None):
    """A calibration from the frames both renderers drew when Blender drew only some of them (the golden-hour and
    moonlight variants): the median Blender/three.js brightness over those without an effect on screen, at least
    MIN_PLAIN_FRAMES of them, relative to the scale the three.js run used. Stored like a full calibration, marked sampled."""
    import blender_look
    three = "threejs_" + a.threejs_run
    rec = P2.load("render_%s.json" % three)
    if not rec:
        raise SystemExit("no %s run recorded" % three)
    b = P2.brightness(three)
    plain = b["plain"]
    need = min_frames or P2.MIN_PLAIN_FRAMES
    if plain["count"] < need:
        raise SystemExit("only %d frames without an effect have both renderers' pictures; a sampled calibration needs %d"
                         % (plain["count"], need))
    used = ((rec.get("runs") or [{}])[-1].get("scene_exposure_scale") or 1.0)
    scale = round(plain["median_ratio"] * used, 4)
    if not 0.5 <= scale <= 2.0:
        raise SystemExit("measured exposure scale %.3f is outside 0.5-2.0: a lighting bug, not a calibration" % scale)
    bake = json.loads((P2.OUT / "bake.v2.json").read_text(encoding="utf-8"))
    return scale, dict(when=time.strftime("%Y-%m-%d"), commit=P2.git_head(),
                       against="Blender 3.6 preview, %s seg 0, %d sampled frames" % (P2.CLIP.name, b["count"]),
                       threejs_run=three, frames=plain["count"], sampled=True, frame_list=[r["n"] for r in b["frames"]],
                       excluded_effect_frames=len([r for r in b["frames"] if r["effect"]]), median_ratio=plain["median_ratio"],
                       p10_ratio=plain["p10_ratio"], p90_ratio=plain["p90_ratio"], scale_in_that_run=used,
                       lighting=bake["scene"]["lighting"], lighting_model=blender_look.LIGHTING_MODEL)


def cmd_calibrate(a):
    """Like phase2_benchmark calibrate, but a run drawn with post effects stores its scale under by_pipeline["post"] and
    keeps the Phase 2 ("plain") scale as it is."""
    _use_scene(a.scene, a.lighting)
    path_of = lambda preset: ROOT / "renderers" / "threejs" / "calibration" / ("%s.json" % preset)   # noqa: E731
    preset = json.loads((P2.OUT / "bake.v2.json").read_text(encoding="utf-8"))["scene"]["lighting"]
    before = json.loads(path_of(preset).read_text(encoding="utf-8")) if path_of(preset).is_file() else None
    scene = P2.OUT / ("threejs_" + a.threejs_run) / "threejs" / "scene.json"
    import threejs_scene
    pipe = threejs_scene.pipeline(json.loads(scene.read_text(encoding="utf-8"))["render"]) if scene.is_file() else "plain"
    import blender_look
    if a.sampled:
        scale, measured = calibrate_sampled(a)
        new = dict(schema="oddtown.threejs_calibration/1", lighting=preset, exposure_scale=scale, measured=measured)
        print("exposure scale %.4f for %s from %d sampled frames (median ratio %.4f)" % (scale, preset, measured["frames"],
                                                                                       measured["median_ratio"]))
    else:
        P2.cmd_calibrate(argparse.Namespace(threejs_run=a.threejs_run))
        new = json.loads(path_of(preset).read_text(encoding="utf-8"))
    new["lighting_model"] = blender_look.LIGHTING_MODEL
    if before is not None and before.get("lighting_model") is None and "lighting_model" not in (before.get("measured") or {}):
        before["lighting_model"] = 1                  # measured before the ambient/exposure fix
    if pipe != "post":
        merged = dict(before or {}, **{k: new[k] for k in ("schema", "lighting", "exposure_scale", "measured", "lighting_model")})
        path_of(preset).write_text(json.dumps(merged, indent=1) + "\n", encoding="utf-8")
    if pipe == "post":
        merged = dict(before or new)
        merged.setdefault("pipeline", "plain")
        merged.setdefault("by_pipeline", {})["post"] = new["exposure_scale"]
        merged.setdefault("measured_by_pipeline", {})["post"] = new["measured"]
        merged.setdefault("lighting_model_by_pipeline", {})["post"] = blender_look.LIGHTING_MODEL
        if before is None or merged.get("pipeline") == "post":      # the top level is the post path too: keep it in step
            merged.update(exposure_scale=new["exposure_scale"], pipeline="post", measured=new["measured"],
                          lighting_model=blender_look.LIGHTING_MODEL)
        path_of(preset).write_text(json.dumps(merged, indent=1) + "\n", encoding="utf-8")
        print("stored as the post-effects scale; the plain (Phase 2) scale is kept")


def cmd_compare(a):
    _use_scene(a.scene, a.lighting)
    P2.cmd_compare(argparse.Namespace(threejs_run=a.threejs_run))


def _frame_list(text):
    out = []
    for part in text.split(","):
        a, _, b = part.partition("-")
        out += list(range(int(a), int(b or a) + 1))
    return sorted(set(out))


def montage(out_dir, runs, frames, dest, every=1, width=180, crop=None):
    """A grid with one row per frame and one column per run (e.g. blender, threejs_balanced_v2), labelled, for looking at
    effect frames side by side. Reads frames already drawn; renders nothing. A missing frame is a dark cell."""
    from PIL import Image, ImageDraw
    frames = frames[::max(1, every)]
    sample = next((out_dir / r / "frames" / ("%04d.png" % n) for r in runs for n in frames
                   if (out_dir / r / "frames" / ("%04d.png" % n)).is_file()), None)
    if sample is None:
        raise SystemExit("none of those frames exist under %s" % out_dir)
    with Image.open(sample) as im:
        w0, h0 = im.size
    box = None
    if crop:                                   # a part of the frame, as fractions x0,y0,x1,y1 of its width and height
        box = tuple(int(round(v * (w0 if i % 2 == 0 else h0))) for i, v in enumerate(crop))
        w0, h0 = box[2] - box[0], box[3] - box[1]
    h = int(round(width * h0 / w0))
    grid = Image.new("RGB", (60 + len(runs) * (width + 6), 24 + len(frames) * (h + 6)), "#111111")
    d = ImageDraw.Draw(grid)
    for j, r in enumerate(runs):
        d.text((60 + j * (width + 6), 6), r, fill="#ffffff")
    missing = []
    for i, n in enumerate(frames):
        y = 24 + i * (h + 6)
        d.text((6, y + h // 2), "%d" % n, fill="#ffffff")
        for j, r in enumerate(runs):
            f = out_dir / r / "frames" / ("%04d.png" % n)
            if f.is_file():
                with Image.open(f) as im:
                    im = im.convert("RGB").crop(box) if box else im.convert("RGB")
                    grid.paste(im.resize((width, h)), (60 + j * (width + 6), y))
            else:
                missing.append("%s/%04d" % (r, n))
    dest.parent.mkdir(parents=True, exist_ok=True)
    grid.save(dest)
    return dict(file=str(dest), frames=frames, runs=runs, missing=missing)


def cmd_montage(a):
    _use_scene(a.scene, a.lighting)
    runs = a.blender_runs.split(",") + ["threejs_" + r for r in a.threejs_runs.split(",")]
    dest = P2.OUT / ("montage_%s_%s.png" % (a.name or a.frames.replace(",", "_"), "_".join(r.split("_", 1)[-1] for r in runs[1:])))
    crop = [float(v) for v in a.crop.split(",")] if a.crop else None
    print(json.dumps(montage(P2.OUT, runs, _frame_list(a.frames), dest, every=a.every, width=a.width, crop=crop), indent=1))


def _hsv(path):
    import numpy as np
    from PIL import Image
    with Image.open(path) as im:
        c = np.asarray(im.convert("RGB"), dtype=np.float32) / 255.0
    mx, mn = c.max(axis=2), c.min(axis=2)
    d = np.where(mx - mn > 1e-6, mx - mn, 1.0)
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60.0
    s = np.where(mx > 1e-6, (mx - mn) / np.maximum(mx, 1e-6), 0.0)
    return h, s, mx


def _blobs(mask, boxes=False):
    """Connected groups of True pixels (4-neighbour), numpy only: -> list of pixel counts (or (count, pixels) pairs)."""
    import numpy as np
    lab = np.zeros(mask.shape, dtype=np.int32)
    sizes, n = [], 0
    ys, xs = np.nonzero(mask)
    for y0, x0 in zip(ys, xs):
        if lab[y0, x0]:
            continue
        n += 1
        stack, size, pts = [(y0, x0)], 0, []
        lab[y0, x0] = n
        while stack:
            y, x = stack.pop()
            size += 1
            pts.append((y, x))
            for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 0 <= yy < mask.shape[0] and 0 <= xx < mask.shape[1] and mask[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = n
                    stack.append((yy, xx))
        sizes.append((size, pts) if boxes else size)
    return sizes


def measure_frame(path, what, hue=(30.0, 60.0), crop=None):
    """Numbers to compare a look between renderers, from one frame (no rendering).
    gold: chalk letters and the board glow (anything gold counts, Kai's hoodie too: crop to the board in wide shots). 'strong' = saturated bright gold (the letters, the frame bars), 'soft' =
    any visibly gold pixel (the halo); their bounding boxes, pixel counts, and the halo's spread (mean distance of soft
    gold pixels from their centre, in pixels).
    sparkle: motes and glints = small bright warm spots: how many, and their sizes."""
    import numpy as np
    h, s, v = _hsv(path)
    if crop:                                   # fractions x0,y0,x1,y1: measure only there (e.g. the board, not a gold hoodie)
        H, W = v.shape
        y0, y1, x0, x1 = int(crop[1] * H), int(crop[3] * H), int(crop[0] * W), int(crop[2] * W)
        h, s, v = h[y0:y1, x0:x1], s[y0:y1, x0:x1], v[y0:y1, x0:x1]
    warm = (h >= hue[0]) & (h <= hue[1])
    out = {}
    if what == "gold":
        for name, m in (("strong", warm & (s > 0.45) & (v > 0.6)), ("soft", warm & (s > 0.2) & (v > 0.3))):
            ys, xs = np.nonzero(m)
            if len(xs):
                cy, cx = ys.mean(), xs.mean()
                out[name] = dict(pixels=int(len(xs)), bbox=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
                                 width=int(xs.max() - xs.min() + 1), height=int(ys.max() - ys.min() + 1),
                                 spread_px=round(float(np.sqrt(((xs - cx) ** 2 + (ys - cy) ** 2).mean())), 1))
            else:
                out[name] = dict(pixels=0)
    else:
        # A sparkle (mote, glint) is a small warm spot much brighter than everything around it. Section 13's first count
        # took any bright pixel and counted the ragged edges of a bright wall, faces and buttons (checked on Blender frames).
        local = _box_mean(v, 6)
        warm = (s >= 0.08) & (s < 0.6) & (h >= 15) & (h <= 60)
        m = (v > 0.85) & (v - local > 0.15) & (warm | (v > 0.97))          # warm glints, or clipped white cores
        sizes = []
        for n, pts in _blobs(m, boxes=True):
            ys, xs = [p[0] for p in pts], [p[1] for p in pts]
            y0, y1, x0, x1 = min(ys), max(ys), min(xs), max(xs)
            bh, bw = y1 - y0 + 1, x1 - x0 + 1
            if not (3 <= n <= 4000 and max(bh, bw) <= 90 and max(bh, bw) <= 3 * min(bh, bw) + 2):   # a spot, not a line
                continue
            Y0, Y1, X0, X1 = max(0, y0 - 3), min(v.shape[0], y1 + 4), max(0, x0 - 3), min(v.shape[1], x1 + 4)
            ring = v[Y0:Y1, X0:X1].sum() - sum(v[p] for p in pts)
            ring_n = (Y1 - Y0) * (X1 - X0) - n
            if ring_n and ring / ring_n < sum(v[p] for p in pts) / n - 0.2:       # darker all around it
                sizes.append(n)
        out = dict(spots=len(sizes), spot_pixels=int(sum(sizes)), largest=max(sizes) if sizes else 0)
    return out


def _box_mean(a, r):
    """Mean of a (2r+1)^2 box around each pixel (edges clamped), numpy only."""
    import numpy as np
    p = np.pad(a, r + 1, mode="edge").astype(np.float64)
    c = p.cumsum(0).cumsum(1)
    k = 2 * r + 1
    tot = c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]
    return (tot / (k * k))[:a.shape[0], :a.shape[1]]


def cmd_measure(a):
    _use_scene(a.scene, a.lighting)
    hue = tuple(float(v) for v in a.hue.split("-"))
    crop = [float(v) for v in a.crop.split(",")] if a.crop else None
    rows = []
    for n in _frame_list(a.frames):
        row = dict(frame=n)
        for label, run in (("blender", a.blender_run), ("threejs", "threejs_" + a.threejs_run)):
            f = P2.OUT / run / "frames" / ("%04d.png" % n)
            row[label] = measure_frame(f, a.what, hue, crop) if f.is_file() else "missing"
        rows.append(row)
    rec = dict(scene=a.scene, lighting=a.lighting, what=a.what, threejs_run=a.threejs_run, blender_run=a.blender_run, rows=rows)
    P2.save("measure_%s_%s_%s.json" % (a.what, a.blender_run, a.threejs_run), rec)
    for r in rows:
        b, t = r["blender"], r["threejs"]
        if a.what == "gold" and isinstance(b, dict) and isinstance(t, dict):
            fmt = lambda d: "%(pixels)d px, %(width)dx%(height)d, spread %(spread_px).1f" % d if d.get("pixels") else "none"   # noqa: E731
            print("frame %d strong: Blender %s | three.js %s" % (r["frame"], fmt(b["strong"]), fmt(t["strong"])))
            print("frame %d soft:   Blender %s | three.js %s" % (r["frame"], fmt(b["soft"]), fmt(t["soft"])))
        elif isinstance(b, dict) and isinstance(t, dict):
            print("frame %d sparkles: Blender %d spots (%d px) | three.js %d spots (%d px)" % (
                r["frame"], b["spots"], b["spot_pixels"], t["spots"], t["spot_pixels"]))
        else:
            print("frame %d: Blender %s, three.js %s" % (r["frame"], "ok" if isinstance(b, dict) else b,
                                                       "ok" if isinstance(t, dict) else t))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("budget")
    p = sub.add_parser("prepare")
    p.add_argument("--cast", required=True)
    p.add_argument("--adults-confirmed", action="store_true",
                   help="only when the owner has said both characters are adults")
    p.add_argument("--ages", help="the ages the owner gave for the benchmark versions, e.g. lead_a=23,lead_b=22")
    b = sub.add_parser("bake")
    b.add_argument("--lighting", help="bake a lighting variant (warm_afternoon, night_interior) into its own folder")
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
    r.add_argument("--lighting")
    k = sub.add_parser("calibrate")
    k.add_argument("--scene", choices=["baseline", "romance"], required=True)
    k.add_argument("--threejs-run", required=True)
    k.add_argument("--lighting")
    k.add_argument("--sampled", action="store_true", help="Blender drew only some frames (lighting variants)")
    c = sub.add_parser("compare")
    c.add_argument("--scene", choices=["baseline", "romance"], required=True)
    c.add_argument("--threejs-run", required=True)
    c.add_argument("--lighting")
    m = sub.add_parser("montage")
    m.add_argument("--scene", choices=["baseline", "romance"], required=True)
    m.add_argument("--threejs-runs", required=True, help="comma-separated run names, e.g. balanced_v2,high_v2")
    m.add_argument("--frames", required=True, help="e.g. 10-37,74-90")
    m.add_argument("--every", type=int, default=1)
    m.add_argument("--blender-runs", default="blender", help="e.g. blender,blender_dofoff")
    m.add_argument("--width", type=int, default=180)
    m.add_argument("--crop", help="x0,y0,x1,y1 as fractions of the frame, e.g. 0.1,0.1,0.9,0.5")
    q = sub.add_parser("measure")
    q.add_argument("--scene", choices=["baseline", "romance"], required=True)
    q.add_argument("--threejs-run", required=True)
    q.add_argument("--blender-run", default="blender")
    q.add_argument("--frames", required=True)
    q.add_argument("--what", choices=["gold", "sparkle"], required=True)
    q.add_argument("--hue", default="30-60", help="gold hue range in degrees")
    q.add_argument("--crop", help="x0,y0,x1,y1 as fractions: measure only that part (e.g. the board)")
    q.add_argument("--lighting")
    m.add_argument("--name")
    m.add_argument("--lighting")
    a = ap.parse_args(argv)
    dict(budget=cmd_budget, prepare=cmd_prepare, bake=cmd_bake, export=cmd_export, render=cmd_render, calibrate=cmd_calibrate,
         compare=cmd_compare, montage=cmd_montage, measure=cmd_measure)[a.cmd](a)


if __name__ == "__main__":
    main()
