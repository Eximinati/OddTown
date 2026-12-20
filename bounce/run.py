"""Bake and render a scene. A scene script defines build() -> anim.Scene.

    python bounce/run.py bounce/scenes/walk.py --fps 24 --sheet-only
    python bounce/run.py bounce/scenes/walk.py --curves
"""
import argparse
from contextlib import nullcontext
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
for folder in ("core", "moves", "tools"):
    sys.path.insert(0, str(HERE / folder))
import settings
from bounce.core import joblock, segcache


def load_module(path):
    spec = importlib.util.spec_from_file_location("scene_mod", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def bake_scene(scene, fps, index, *, read_only=False):
    import face_state

    data = scene.bake(fps)
    if read_only:
        from unittest.mock import patch

        def face_path(record, emotion, intensity, gaze, blink, mouth, accent):
            traits = record["face"]["traits"]
            level = "hi" if intensity >= 0.75 and emotion + "+" in face_state.EXPRESSIONS else "lo"
            tag = hashlib.sha1(json.dumps([face_state.VERSION, traits], sort_keys=True).encode()).hexdigest()[:8]
            name = f"{emotion}-{level}-{gaze}-{blink}-{mouth}-{accent or 'auto'}-{tag}.png"
            return os.path.join(face_state.CACHE, record["id"], name)

        with patch.object(face_state, "compose", face_path):
            face_state.apply(data, scene, offset=index * 5.0)
    else:
        face_state.apply(data, scene, offset=index * 5.0)
    return json.dumps(data).encode()


def build_id(exe):
    """Identity of the Blender program (size + modified time): replacing it at the same path must not reuse old frames."""
    try:
        st = os.stat(exe)
        return "%d:%d" % (st.st_size, st.st_mtime_ns)
    except (OSError, TypeError):
        return "unknown"


def render_settings(args, count, pause, renderer="blender", bake=None):
    first, last = map(int, args.frames.split("-")) if args.frames else (1, count)
    if not 1 <= first <= last <= count:
        raise ValueError(f"Frame range must be within 1-{count}.")
    auto_final = int(args.res.split("x")[0]) >= 1080 or args.samples >= 32
    opts = dict(res=args.res, samples=args.samples, quality=args.quality, look=args.look, blur=float(args.blur),
                dof=float(args.dof), fps=args.fps, frames=[first, last], partial=bool(args.frames), gentle=pause,
                final_quality=args.quality == "final" or (args.quality in (None, "auto") and auto_final),
                painted=bool(os.environ.get("PAINTED")), blender=settings.blender_exe(required=False),
                mode=os.environ.get("ODDTOWN_MODE", "diagnostic"),    # commercial vs diagnostic frames never share a cache entry
                blender_build=build_id(settings.blender_exe(required=False)))
    if renderer == "threejs":              # only Three.js segments carry these, so every Blender cache key stays as it was
        from bounce.tools import threejs_render
        from bounce.core import threejs_profiles
        quality = getattr(args, "threejs_quality", None) or threejs_profiles.DEFAULT
        browser = getattr(args, "threejs_browser", None) or "auto"
        effects = threejs_profiles.parse_overrides(getattr(args, "threejs_effects", None))
        opts.update(renderer="threejs", threejs_quality=quality, threejs_browser=browser, threejs_effects=effects,
                    threejs_build=threejs_render.build_id(bake, quality, browser, effects=effects))
    return opts


def pending_dir(out, key):
    return Path(out) / ".render-work" / key


def missing_ranges(folder, first, last, size):
    start = None
    for frame in range(first, last + 2):
        missing = frame <= last and segcache.png_size(folder / f"{frame:04d}.png") != size
        if missing and start is None:
            start = frame
        if not missing and start is not None:
            yield start, frame - 1
            start = None


def discard_untrusted_work(folder, opts):
    """Commercial mode: frames left by an interrupted run were not drawn by THIS run, and a PNG of the right size could be anything
    (Codex finding 2). Redraw them; their bytes are what the digests will certify. Diagnostic previews keep fast resume."""
    if opts.get("mode") != "commercial":
        return 0
    first, last = opts["frames"]
    gone = 0
    for name in segcache.frame_names(first, last):
        if (folder / name).is_file():
            (folder / name).unlink()
            gone += 1
    return gone


def draw_frames(work, opts, *, legacy_resume=None):
    folder = work / "frames"
    folder.mkdir(exist_ok=True)
    if legacy_resume is None:
        discard_untrusted_work(folder, opts)
    bake = work / "bake.json"
    first, last = opts["frames"]
    size = tuple(map(int, opts["res"].split("x")))
    if opts.get("renderer") == "threejs":
        from bounce.tools import threejs_render
        for begin, end in missing_ranges(folder, first, last, size):
            threejs_render.draw(bake, folder, opts["res"], begin, end, allow_missing=opts.get("allow_missing", False),
                                quality=opts.get("threejs_quality", "preview"), browser=opts.get("threejs_browser", "auto"),
                                expect_build=opts["threejs_build"], effects=opts.get("threejs_effects"),
                                look=opts.get("look"), blur=float(opts.get("blur") or 0.0))
        names = segcache.frame_names(first, last)
        if not segcache.frames_match(folder, names, size):
            raise RuntimeError("Three.js did not produce the expected PNGs. Partial frames kept; rerun to resume.")
        return names
    for begin, end in missing_ranges(folder, first, last, size):
        cmd = [opts["blender"] or settings.blender_exe(), "-b", "--python", str(HERE / "render/blender_render.py"),
               "--", str(bake), str(folder), "--res", opts["res"], "--samples", str(opts["samples"]),
               "--blur", str(opts["blur"]), "--dof", str(opts["dof"])]
        if opts["partial"] or (begin, end) != (first, last):
            cmd += ["--frames", f"{begin}-{end}"]
        for name in ("quality", "look", "gentle"):
            if opts[name] is not None:
                cmd += ["--" + name, str(opts[name])]
        env = dict(os.environ, BOUNCE_RESUME="1" if legacy_resume else "0")
        if legacy_resume is not None:
            for name in segcache.frame_names(begin, end):
                frame = folder / name
                if frame.exists():
                    kept = work.parent / f"{work.name}-{time.time_ns()}-{name}.partial"
                    frame.replace(kept)
            result = subprocess.run(cmd, capture_output=True, text=True, env=env)
        else:
            result = joblock.run_child(cmd, capture=True, env=env)
        if "RENDERED" not in result.stdout or (legacy_resume is None and result.returncode):
            print(result.stdout[-4000:], result.stderr[-4000:], file=sys.stderr)
            raise RuntimeError("Render failed. Partial frames kept; rerun to resume.")
    names = segcache.frame_names(first, last)
    if legacy_resume is not None:
        return [name for name in names if (folder / name).is_file()]
    if not segcache.frames_match(folder, names, size):
        raise RuntimeError("Render did not produce the expected PNGs. Partial frames kept; rerun to resume.")
    return names


def finish_frames(out, work, names, opts, inputs, *, partial=False, sheet_only=False):
    import post

    folder = out / "frames"
    folder.mkdir(parents=True, exist_ok=True)
    (out / "cache_key.json").unlink(missing_ok=True)
    for name in names:
        shutil.copyfile(work / "frames" / name, folder / name)
    if not partial:
        for extra in folder.glob("*.png"):
            if extra.name not in names:
                extra.unlink()
    data = json.loads((work / "bake.json").read_bytes())
    post.captions(str(folder), data)
    post.sheet(str(folder), str(out), data["fps"])
    if not sheet_only:
        post.encode(str(folder), str(out / "out.mp4"), data["fps"])
    (work / "bake.json").replace(out / "bake.json")
    evidence = segcache.read_record(work / "render_record.json")
    if evidence:
        segcache.write_record(out / "render_record.json", dict(evidence, frames=opts["frames"]))
    if not partial:
        segcache.save_segment(out, inputs, opts)
    for name in names:
        (work / "frames" / name).unlink()
    (work / "frames").rmdir()
    (work / "render_record.json").unlink(missing_ok=True)
    work.rmdir()


def plot(scene, out):
    try:
        import plot_curves           # needs OpenCV; the curves picture is a diagnostic, never part of the video
    except ImportError as e:
        print("curves plot skipped (%s): pip install -r requirements.txt" % e, file=sys.stderr)
        return

    out.mkdir(parents=True, exist_ok=True)
    plot_curves.plot(scene, str(out / "curves.png"), fps=30)


def project_lock_path(out):
    return next((parent for parent in (out, *out.parents) if (parent / "story.py").is_file()), out) / ".job.lock"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scene")
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--res", default="540x960")
    ap.add_argument("--samples", type=int, default=12)
    ap.add_argument("--blur", type=float, default=0.0)
    ap.add_argument("--dof", type=float, default=0)
    ap.add_argument("--out")
    ap.add_argument("--frames", help="a-b (1-based) render only these")
    ap.add_argument("--curves", action="store_true", help="plot channel curves only, no render")
    ap.add_argument("--sheet-only", action="store_true")
    ap.add_argument("--quality", help="preview | final (renderer default: auto by resolution)")
    ap.add_argument("--look", help="look preset override: day | night | interior")
    ap.add_argument("--prepared", help=argparse.SUPPRESS)
    ap.add_argument("--renderer", choices=["blender", "threejs"], default="blender", help=argparse.SUPPRESS)
    ap.add_argument("--allow-missing", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--threejs-quality", help=argparse.SUPPRESS)
    ap.add_argument("--threejs-effects", help=argparse.SUPPRESS)
    ap.add_argument("--blender-reference", action="store_true",
                    help="a Blender reference preview of a Three.js video, only when the user asked for one")
    args = ap.parse_args()
    command = f"run.py {Path(args.scene).name}"

    if args.prepared:
        if (not args.out or len(args.prepared) != 64 or set(args.prepared) - set("0123456789abcdef")):
            ap.error("invalid prepared segment")
        out = Path(args.out).resolve()
        if not (joblock.accepts_child(project_lock_path(out), os.environ.get(joblock.PROJECT_TOKEN)) and
                joblock.accepts_child(joblock.GPU_LOCK, os.environ.get(joblock.GPU_TOKEN))):
            raise RuntimeError("The parent render no longer holds the required job locks. Rerun the story render.")
        work = pending_dir(out, args.prepared)
        baked = (work / "bake.json").read_bytes()
        opts = render_settings(args, len(json.loads(baked)["frames"]), settings.gpu_pause(), renderer=args.renderer,
                               bake=baked)
        if args.renderer == "threejs":
            opts["allow_missing"] = bool(args.allow_missing)
        inputs = segcache.SegmentInputs().snapshot(baked, opts)
        if segcache.key_for(inputs) != args.prepared:
            raise RuntimeError("Segment inputs changed while starting the render. Rerun the story render.")
        names = draw_frames(work, opts)
        finish_frames(out, work, names, opts, inputs, sheet_only=True)
    else:
        scene_path = Path(args.scene).resolve()
        mode = os.environ.get("ODDTOWN_MODE", "diagnostic").strip().lower()
        if mode == "commercial" or ((args.frames or os.environ.get("BOUNCE_RESUME") in ("0", "1"))
                                    and (scene_path.parent / "project.json").is_file()):
            raise SystemExit("The legacy standalone `bounce/run.py` path is excluded from commercial and /oddtown "
                             "workflows (use `make_video.py preview|final` via story_render.py).")
        from bounce.core import renderer_choice                   # a Three.js video is never drawn by Blender by itself
        try:
            if not args.curves:
                renderer_choice.require_blender(scene_path.parent, reference=args.blender_reference)
            else:
                renderer_choice.project_renderer(scene_path.parent)
        except renderer_choice.RendererError as exc:
            raise SystemExit(str(exc)) from None
        scene = load_module(args.scene).build()
        out = Path(args.out or HERE / "out" / scene.name).resolve()
        with joblock.JobLock(project_lock_path(out), command):
            baked = bake_scene(scene, args.fps, float(os.environ.get("SEG", "0")))
            plot(scene, out)
            data = json.loads(baked)
            print("baked", len(data["frames"]), "frames ->", out / "bake.json")
            if args.curves:
                (out / "bake.json").write_bytes(baked)
                return
            opts = render_settings(args, len(data["frames"]), settings.gpu_pause())
            inputs = segcache.SegmentInputs().snapshot(baked, opts)
            key = segcache.key_for(inputs)
            work = pending_dir(out, key)
            resume_flag = os.environ.get("BOUNCE_RESUME") if opts["gentle"] is not None else None
            stamp = out / "gentle_stamp.json"
            old = segcache.read_record(stamp)
            legacy_resume = None if resume_flag not in ("0", "1") else resume_flag == "1" and old.get("key") == key
            if legacy_resume and old.get("done") and (args.sheet_only or (out / "out.mp4").is_file()):
                print("done ->", out)
                return
            work.mkdir(parents=True, exist_ok=True)
            (work / "bake.json").write_bytes(baked)
            with joblock.JobLock(joblock.GPU_LOCK, command):
                if legacy_resume is not None:
                    segcache.write_record(stamp, dict(key=key, done=False))
                try:
                    names = draw_frames(work, opts, legacy_resume=legacy_resume)
                except RuntimeError as exc:
                    raise SystemExit(str(exc)) from None
            complete = segcache.frames_match(work / "frames", segcache.frame_names(*opts["frames"]),
                                             tuple(map(int, opts["res"].split("x"))))
            finish_frames(out, work, names, opts, inputs, partial=bool(args.frames) or not complete,
                          sheet_only=args.sheet_only)
            if legacy_resume is not None:
                segcache.write_record(stamp, dict(key=key, done=True))
    print("done ->", out)


if __name__ == "__main__":
    joblock.interrupt_signals()
    try:
        main()
    except KeyboardInterrupt:
        print(joblock.STOPPED, file=sys.stderr)
        sys.exit(130)
    except (RuntimeError, ValueError) as exc:
        sys.exit(str(exc))
