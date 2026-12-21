"""Render changed story segments, then refresh only the post outputs that need it.

    python bounce/tools/story_render.py <clip> [--segs 0,3] [--force-segs 0,3] [--list-changes] [--only-post]
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from dataclasses import dataclass
import json
import os
from pathlib import Path
import shutil
import sys
import threading
import time

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
B = HERE.parent
ROOT = B.parent
sys.path.insert(0, str(ROOT))
from bounce import run
from bounce.core import commercial_gate, joblock, provenance, segcache
from bounce.core import styles as studio_styles
import settings
import foley
import post

VISUAL_STEPS = ("grade", "captions", "video", "encode")


def default_grade(clip):
    """plan.json "grade" wins. Otherwise "vivid" suits the Roblox-like look; storybook designs (jointed bodies) are lit
    softly and vivid crushes their faces and shadows, so a cast with any of them gets the light "cinematic" pass."""
    try:
        plan = json.loads((clip / "plan.json").read_text(encoding="utf-8"))
        if plan.get("grade"):
            return plan["grade"]
    except (OSError, ValueError):
        return "vivid"
    for avatar in plan.get("cast", {}).values():
        if studio_styles.parse(avatar):
            record = json.loads(Path(studio_styles.record_path(avatar, str(ROOT))).read_text(encoding="utf-8"))
            if record["body"]["rig"] == "jointed-10":
                return "cinematic"
    return "vivid"


@dataclass
class Segment:
    index: int
    scene: object
    baked: bytes
    opts: dict
    inputs: dict
    key: str
    reason: str | None


def post_reuse_refusal(previous, opts):
    """--only-post reuses a segment's existing frames under the settings they were drawn with, but only when those frames
    fit this run: same frame range and mode (frames drawn in another mode are never certified here), the same renderer
    (never Blender frames for a Three.js video or the other way round), and no diagnostic approval this run lacks
    (Three.js frames drawn with --allow-missing are a preview the user accepted with features missing). -> None or why not."""
    if previous.get("frames") != opts["frames"]:
        return "--only-post: its frames cover %s, this run needs %s" % (previous.get("frames"), opts["frames"])
    if previous.get("mode") != opts["mode"]:
        return "--only-post: its frames were drawn in %s mode, this run is %s" % (previous.get("mode"), opts["mode"])
    was, now = previous.get("renderer", "blender"), opts.get("renderer", "blender")
    if was != now:
        return "--only-post: its frames were drawn by %s, this video is drawn by %s" % (was, now)
    if now == "threejs" and previous.get("allow_missing") and not opts.get("allow_missing"):
        return ("--only-post: its frames are a diagnostic Three.js preview drawn with features missing (--allow-missing), "
                "which this run did not accept")
    return None


def _threejs_final():
    sys.path.insert(0, str(ROOT / "bounce" / "core"))
    import threejs_final
    return threejs_final


def threejs_before_drawing(segments, args):
    """Phase 3A commercial safeguards 1-6 for every segment: characters, export provenance and freshness, profile,
    missing features, calibration, face pictures and fonts (bounce/core/threejs_final.py)."""
    tf = _threejs_final()
    sys.path.insert(0, str(ROOT / "bounce" / "core"))
    import threejs_profiles
    import threejs_scene
    problems = []
    avatars = set()
    for segment in segments:
        data = json.loads(segment.baked)
        avatars.update(data.get("actors", {}).values())
        opts = segment.opts
        try:
            scene = threejs_scene.build(data, opts["res"], ROOT, allow_missing=True,
                                        profile=threejs_profiles.resolve(opts.get("threejs_quality"),
                                                                         opts.get("threejs_effects")),
                                        look_override=opts.get("look"), blur=float(opts.get("blur") or 0.0))
        except (threejs_scene.SceneError, ValueError) as e:
            problems.append("segment %d: %s" % (segment.index, e))
            continue
        assets = {}
        for asset_id, glb in scene["asset_files"].items():
            side = Path(ROOT / glb).with_name(Path(glb).name[:-len(".glb")] + ".asset.json")
            assets[asset_id] = (glb, json.loads(side.read_text(encoding="utf-8")))
        problems += ["segment %d: %s" % (segment.index, p) for p in
                     tf.scene_problems(scene, opts.get("allow_missing")) + tf.asset_problems(assets)]
    problems += tf.character_problems(avatars)
    return list(dict.fromkeys(problems))


def threejs_frame_checks(clip, story, segments):
    tf = _threejs_final()
    problems = []
    for segment in segments:
        first, last = segment.opts["frames"]
        size = tuple(map(int, segment.opts["res"].split("x")))
        problems += tf.frame_problems(clip / "segs" / str(segment.index), first, last, size)
    return problems


def threejs_certify(clip, story, segments, args):
    tf = _threejs_final()
    checks = dict(frames=threejs_frame_checks(clip, story, segments))
    try:
        duration = json.loads((clip / "timings.json").read_text(encoding="utf-8"))["duration"]
        size = tuple(map(int, segments[0].opts["res"].split("x")))
        checks["output"] = tf.output_problems(clip, size, story.FPS, duration)
    except (OSError, ValueError, KeyError) as e:
        checks["output"] = ["cannot check the output: %s" % e]
    if args.mode == "commercial":
        checks["before_drawing"] = threejs_before_drawing(segments, args)
    rec = tf.certify(clip, args.mode, checks)
    print("three.js certificate:", "issued" if rec.get("certified") else "not issued (%s)" % ", ".join(sorted(rec["problems"])),
          flush=True)
    return rec


def prepare(clip, story, args, forced):
    source = segcache.SegmentInputs()
    for index, (_, t0, t1, _, _) in enumerate(story.SEGMENTS):
        scene = story.build(index)
        baked = run.bake_scene(scene, story.FPS, index, read_only=args.list_changes or args.only_post)
        first, last = story.frames_of(t0, t1)
        count = len(json.loads(baked)["frames"])
        if count != last - first:
            raise ValueError(f"Segment {index} baked {count} frames; expected {last - first}.")
        out = clip / "segs" / str(index)
        opts = run.render_settings(args, count, args.pause, renderer=getattr(args, "renderer", "blender"), bake=baked)
        if opts.get("renderer") == "threejs":
            opts["allow_missing"] = bool(getattr(args, "allow_missing", False))
        refused = None
        if args.only_post:
            previous = segcache.read_record(out / "cache_key.json").get("settings")
            if isinstance(previous, dict):
                refused = post_reuse_refusal(previous, opts)
                if refused is None:
                    opts = previous
        inputs = source.snapshot(baked, opts)
        reason = segcache.segment_reason(out, inputs, opts)
        if refused and reason:
            reason = refused
        yield Segment(index, scene, baked, opts, inputs, segcache.key_for(inputs),
                      "forced by --force-segs" if index in forced else reason)


def render_segments(clip, segments, args, project, command):
    stop = threading.Event()
    for segment in segments:
        out = clip / "segs" / str(segment.index)
        run.plot(segment.scene, out)
        work = run.pending_dir(out, segment.key)
        work.mkdir(parents=True, exist_ok=True)
        (work / "bake.json").write_bytes(segment.baked)

    def render(segment):
        index, opts = segment.index, segment.opts
        out = clip / "segs" / str(index)
        cmd = [sys.executable, "-B", str(B / "run.py"), str(clip / "story.py"), "--fps", str(opts["fps"]),
               "--res", opts["res"], "--samples", str(opts["samples"]), "--sheet-only", "--out", str(out),
               "--prepared", segment.key, "--dof", str(opts["dof"]), "--blur", str(opts["blur"])]
        for name in ("quality", "look"):
            if opts[name] is not None:
                cmd += ["--" + name, opts[name]]
        if opts.get("renderer") == "threejs":
            cmd += ["--renderer", "threejs"] + (["--allow-missing"] if opts.get("allow_missing") else [])
            cmd += ["--threejs-quality", opts["threejs_quality"]]
            if opts.get("threejs_effects"):
                cmd += ["--threejs-effects", ",".join("%s=%s" % (k, "on" if v else "off")
                                                      for k, v in sorted(opts["threejs_effects"].items()))]
        env = dict(os.environ, SEG=str(index), BOUNCE_GENTLE="0" if args.pause is None else "1")
        env.update({joblock.GPU_TOKEN: gpu.child_token(), joblock.PROJECT_TOKEN: project.child_token()})
        result = joblock.run_child(cmd, capture=True, stop=stop, env=env)
        if result.returncode:
            print(result.stdout[-2000:], result.stderr[-2000:], file=sys.stderr, flush=True)
            if result.returncode == 130:
                raise KeyboardInterrupt
            raise RuntimeError(f"Segment {index} failed. Partial frames kept; rerun to resume.")
        print(f"segment {index} ok (key {segment.key[:8]})", flush=True)

    with joblock.JobLock(joblock.GPU_LOCK, command) as gpu:
        for name in VISUAL_STEPS:
            (clip / ".post-cache" / (name + ".json")).unlink(missing_ok=True)
        if args.pause is not None or args.jobs == 1:
            for offset, segment in enumerate(segments):
                if offset and args.pause is not None:
                    time.sleep(20)
                render(segment)
        else:
            with ThreadPoolExecutor(max(1, args.jobs)) as pool:
                try:
                    list(pool.map(render, segments))
                except BaseException:
                    stop.set()
                    raise


def post_plan(clip, story, segments, args):
    pairs, sources, sfx, ambience = [], [], [], []
    prev_set = None
    for segment, (_, t0, t1, set_name, _) in zip(segments, story.SEGMENTS):
        first, last = story.frames_of(t0, t1)
        out = clip / "segs" / str(segment.index)
        pairs.extend((out / "frames" / f"{local:04d}.png", f"{absolute:04d}.png")
                     for local, absolute in enumerate(range(first + 1, last + 1), 1))
        sources.append([segment.key, first, last])
        bake = json.loads(segment.baked)
        base = first / story.FPS
        effects, bed = foley.segment(bake, base, set_name, prev_set)
        sfx.extend(effects)
        if bed and args.ambience:
            ambience.append(bed)
        prev_set = set_name
        for effect in bake.get("effects", []):
            if effect["kind"] == "sfx":
                sfx.append([round(base + effect["t"], 3), effect["name"], effect.get("gain", 1.0), effect.get("dur")])
    sfx.sort(key=lambda event: event[0])
    if [name for _, name in pairs] != segcache.frame_names(1, len(pairs)):
        raise ValueError("Story segments must cover a continuous frame sequence before encoding.")

    timings = json.loads((clip / "timings.json").read_bytes())
    captions_file = clip / "captions.json"
    words = json.loads(captions_file.read_bytes()) if captions_file.exists() else timings
    import captions as captions_mod
    caps = captions_mod.plan(words["words"], words["times"], timings["duration"], getattr(args, "captions", "word"))
    if getattr(args, "cap_placement", "fixed") != "fixed":                 # move each caption off faces (bounce/camera/cine.py)
        import cine
        bands = []
        for index, (name, t0, t1, set_name, _) in enumerate(story.SEGMENTS):
            os.environ["SEG"] = str(index)
            scene = story.build(index)
            scene.prepare()
            bands += [(t0 + t, b) for t, b in cine.caption_baseline(scene, 0.0, t1 - t0)]
        for cap in caps:
            mid = (cap[0] + min(cap[1], cap[0] + 1.2)) / 2
            near = [b for t, b in bands if t <= mid + 1e-6]
            cap.append(near[-1] if near else cine.caption_bands()[0])
    if not getattr(args, "list_changes", False):            # a dry run must not touch the clip's files
        (clip / "subtitles.srt").write_text(captions_mod.subtitles(caps), encoding="utf8")
    caption_data = dict(fps=story.FPS, captions=caps, effects=[])
    duration = "%.3f" % timings["duration"]
    ffmpeg = shutil.which("ffmpeg")
    ffmpeg_id = [ffmpeg, segcache.file_hash(ffmpeg) if ffmpeg else None]
    post_code = segcache.file_hash(HERE / "post.py")
    music = next(iter(sorted((clip / "audio").glob("music.*"))), None)
    sys.path.insert(0, str(ROOT / "tools"))
    import sounds                                            # what the script asks to hear, and its screen punches
    timeline, beats_file = None, clip / "audio/beats.json"
    if sounds.declared(clip):
        sections, punches, problems, notes = sounds.timeline(clip)
        if problems:
            sys.exit("sound is missing, so nothing was rendered:" + "".join("\n  - " + p for p in problems))
        timeline = dict(sections=sections, punches=punches)
        caption_data["effects"] = punches
        for note in notes:
            print(note)
    if not getattr(args, "list_changes", False):
        if timeline:
            sounds.remember(clip, timeline["sections"])
            beats_file.write_text(json.dumps(timeline, indent=1), encoding="utf8")
        else:
            beats_file.unlink(missing_ok=True)
    audio = [duration, sfx, ambience, args.music_db, ffmpeg_id, segcache.file_hash(ROOT / "audio_tools/mix.py"),
             segcache.file_hash(clip / "audio/vo.wav"), [music.name, segcache.file_hash(music)] if music else None, timeline,
             {sample.name: segcache.file_hash(sample) for sample in (ROOT / "assets/sfx").glob("*.wav")}]
    keys = segcache.post_keys(sources=sources, grade=[args.grade, segcache.file_hash(HERE / "grade.py")],
                             captions=[caption_data, post_code, getattr(args, "mode", None) or provenance.mode_from_env(), [(font, segcache.file_hash(font))
                                                                for font, _ in post.WORD_FONTS]],
                             audio=audio, encode=[story.FPS, ffmpeg_id, post_code])
    return keys, pairs, caption_data, duration, sfx, ambience


def post_process(clip, story, segments, args):
    keys, pairs, captions, duration, sfx, ambience = post_plan(clip, story, segments, args)
    cache = clip / ".post-cache"
    graded = cache / "grade-frames"
    frames = clip / "frames"
    names = [name for _, name in pairs]
    size = tuple(map(int, segments[0].opts["res"].split("x")))
    sheet_paths = [clip / f"sheet_{index:02d}.jpg"
                   for index in range(1, (len(names) - 1) // (story.FPS * 3) + 2)]

    def rebuild_frames(folder, sources, preset="none"):
        folder.mkdir(parents=True, exist_ok=True)
        targets = [(str(source), str(folder / name)) for source, name in sources]
        if preset != "none":
            import grade
            grade.grade_files(targets, preset)
        else:
            for source, target in targets:
                shutil.copyfile(source, target)
        keep = set(names)
        for extra in folder.glob("*.png"):
            if extra.name not in keep:
                extra.unlink()
        if not segcache.frames_match(folder, names, size):
            raise RuntimeError(f"Missing or invalid frames after rebuilding {folder.name}.")

    def grade_frames():
        rebuild_frames(graded, pairs, args.grade)

    def caption_frames():
        rebuild_frames(frames, [(graded / name, name) for name in names])
        post.captions(str(frames), captions)
        post.sheet(str(frames), str(clip), story.FPS, per=story.FPS * 3, cols=8, w=120)

    def mix_audio():
        (clip / "sfx.json").write_text(json.dumps(sfx), encoding="utf8")
        (clip / "amb.json").write_text(json.dumps(ambience), encoding="utf8")
        result = joblock.run_child([sys.executable, "-B", str(ROOT / "audio_tools/mix.py"), duration], cwd=clip,
                                   env=dict(os.environ, MUSIC_DB=args.music_db))
        result.check_returncode()

    silent = clip / "silent.mp4"
    audio = clip / "audio/final_audio.wav"
    output = clip / "out.mp4"

    def video():
        tmp = clip / f".silent-{os.getpid()}.pending.mp4"
        post.encode(str(frames), str(tmp), story.FPS)
        tmp.replace(silent)

    def encode():
        tmp = clip / f".out-{os.getpid()}.pending.mp4"
        result = joblock.run_child(["ffmpeg", "-v", "error", "-y", "-i", str(silent), "-i", str(audio),
                                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(tmp)])
        result.check_returncode()
        tmp.replace(output)

    steps = [("grade", grade_frames, graded, []), ("captions", caption_frames, frames, sheet_paths),
             ("audio-mix", mix_audio, None, [audio, clip / "audio/mix.wav", clip / "sfx.json", clip / "amb.json"]),
             ("video", video, None, [silent]), ("encode", encode, None, [output])]
    for name, action, folder, files in steps:
        record = cache / (name + ".json")
        key = keys[name]
        redraw = args.list_changes and name in VISUAL_STEPS and any(segment.reason for segment in segments)
        saved = {} if redraw else segcache.read_record(record)

        def outputs():
            return {path.name: segcache.file_hash(path) for path in files}

        def valid(digests):
            return (len(digests) == len(files) and all(digests.values()) and all(path.stat().st_size for path in files) and
                    (folder is None or segcache.frames_match(folder, names, size)))

        digests = outputs() if saved.get("key") == key else {}
        cached = saved.get("key") == key and saved.get("files") == digests and valid(digests)
        print(f"post {name}: {'cached' if cached else 'will run'} (key {key[:8]})", flush=True)
        if not cached and not args.list_changes:
            record.unlink(missing_ok=True)
            action()
            digests = outputs()
            if not valid(digests):
                raise RuntimeError(f"Post step {name} did not produce its expected outputs.")
            segcache.write_record(record, dict(key=key, files=digests))


def main(argv=None, command=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("clip")
    ap.add_argument("--res", default="540x960")
    ap.add_argument("--samples", type=int, default=12)
    ap.add_argument("--quality")
    ap.add_argument("--look")
    ap.add_argument("--blur", type=float, default=0.0)
    ap.add_argument("--dof", type=float, default=0)
    ap.add_argument("--segs")
    ap.add_argument("--force-segs", help="comma-separated, zero-based segment numbers")
    ap.add_argument("--list-changes", action="store_true", help="explain planned changes without writing or rendering")
    ap.add_argument("--only-post", action="store_true")
    ap.add_argument("--ambience", action=argparse.BooleanOptionalAction, default=None)
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--grade")
    ap.add_argument("--captions", choices=["word", "phrase", "hybrid"], help="caption style (default word)")
    ap.add_argument("--cap-placement", choices=["auto", "fixed"],
                    help="auto: each caption goes where no face is (default); fixed: the old mid-frame position")
    ap.add_argument("--music-db")
    ap.add_argument("--blender-reference", action="store_true",
                    help="a Blender reference preview of a Three.js video, only when the user asked for one")
    ap.add_argument("--allow-missing", action="store_true",
                    help="Three.js diagnostic preview: draw even though features the renderer lacks are listed as missing "
                         "(only when the user accepted that preview)")
    ap.add_argument("--threejs-quality", choices=["fast", "balanced", "high", "preview"],
                    help="Three.js videos: render profile (default balanced; preview = Phase 2's picture, the regression "
                         "baseline). Fixed for the whole render.")
    ap.add_argument("--threejs-effects", help="Three.js videos: switch effects for this render, e.g. bloom=off,dof=on")
    ap.add_argument("--mode", choices=["commercial", "diagnostic"],
                    help="commercial blocks every asset not cleared in assets/manifest.json (default for final); "
                         "diagnostic only reports and stamps the output not publishable (default for previews)")
    args = ap.parse_args(argv)
    if args.mode is None:
        args.mode = "commercial" if args.quality == "final" else "diagnostic"
    os.environ["ODDTOWN_MODE"] = args.mode          # read by the draw program, caption fonts and cache keys
    args.frames = None
    args.pause = settings.gpu_pause()
    clip = Path(args.clip).resolve()
    if not (clip / "story.py").is_file():
        ap.error(f"No story.py in {clip}.")
    from bounce.core import renderer_choice                       # each video is drawn by its own renderer, never another
    try:
        used = renderer_choice.backend(clip, clip.name, reference=args.blender_reference,
                                       final=args.quality == "final" or args.mode == "commercial")
    except renderer_choice.RendererError as e:
        ap.error(str(e))
    args.renderer = "threejs" if used == "threejs" else "blender"
    if used == "blender-reference":
        print("Blender reference preview of a Three.js video (asked for by the user).", flush=True)
    elif used == "threejs":
        print("Three.js preview (diagnostic: not visually verified against Blender yet).", flush=True)
    if not (args.list_changes or args.only_post):                # the same gate as make_video.py: no way round it from here
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
        import story_bible
        problems = story_bible.gate(clip)
        if problems:
            ap.error("This video is not drawn yet:\n  - " + "\n  - ".join(problems[:8]))
    command = command or f"story_render.py {clip.name}" + (" --only-post" if args.only_post else "")
    joblock.interrupt_signals()
    lock = nullcontext() if args.list_changes else joblock.JobLock(clip / ".job.lock", command)
    try:
        with lock as project:
            post_settings = clip / ".post-cache/settings.json"
            previous = segcache.read_record(post_settings) if args.only_post else {}
            for name, default in (("grade", default_grade(clip)), ("music_db", "21"), ("ambience", False), ("captions", "word"),
                                  ("cap_placement", "auto")):
                if getattr(args, name) is None:
                    setattr(args, name, previous.get(name, default))
            story = run.load_module(clip / "story.py")
            args.fps = story.FPS
            indices = set(range(len(story.SEGMENTS)))
            chosen = {int(index) for index in args.segs.split(",")} if args.segs else indices
            forced = {int(index) for index in args.force_segs.split(",")} if args.force_segs else set()
            if not indices or not chosen <= indices or not forced <= indices:
                ap.error("Select existing segments using zero-based numbers, e.g. 0,3.")
            if args.only_post and forced:
                ap.error("--force-segs cannot be used with --only-post.")
            segments = list(prepare(clip, story, args, forced))
            for segment in segments:
                state = f"will re-render: {segment.reason}" if segment.reason else "cached"
                print(f"segment {segment.index} {state} (key {segment.key[:8]})", flush=True)
            report = commercial_gate.report(clip, [segment.baked for segment in segments], args.mode,
                                            post_final=args.only_post)   # project + character approvals, assets, voice, music
            print(report.text(), flush=True)
            report.enforce()                        # commercial: stops here, before any Blender job or encode
            threejs_commercial = args.renderer == "threejs" and args.mode == "commercial" and not args.list_changes
            if threejs_commercial:                  # Phase 3A safeguards: before anything is drawn
                problems = threejs_before_drawing(segments, args)
                if problems:
                    raise RuntimeError("Three.js final blocked before drawing:\n  - " + "\n  - ".join(problems[:20]))
            pending = [segment for segment in segments if segment.reason]
            selected = [segment for segment in pending if segment.index in chosen | forced]
            from bounce.core import videos
            kind = videos.kind_of(clip) if args.only_post else "final" if args.quality == "final" else "preview"
            if not args.list_changes:
                videos.keep_existing_final(clip)    # before anything draws over a finished full-size video
            if args.list_changes:
                post_process(clip, story, segments, args)
                if pending and (args.only_post or len(selected) != len(pending)):
                    print("Post is blocked until all segments have current frames.")
                return
            if pending and args.only_post:
                raise RuntimeError("Some segments have no verified current frames. Run preview or final before post.")
            if selected:
                render_segments(clip, selected, args, project, command)
            if len(selected) != len(pending):
                raise RuntimeError("Some unselected segments need new frames. Rerun without --segs to finish the video.")
            for segment in selected:
                out = clip / "segs" / str(segment.index)
                if segcache.segment_reason(out, segment.inputs, segment.opts):
                    raise RuntimeError(f"Segment {segment.index} did not produce verified current frames.")
                segment.reason = None
            if threejs_commercial:                  # every frame of every segment is the one the capture wrote
                problems = threejs_frame_checks(clip, story, segments)
                if problems:
                    raise RuntimeError("Three.js final blocked, frames not verified:\n  - " + "\n  - ".join(problems[:20]))
            post_process(clip, story, segments, args)
            config = dict(grade=args.grade, music_db=args.music_db, ambience=args.ambience, captions=args.captions,
                          cap_placement=args.cap_placement)
            if segcache.read_record(post_settings) != config:
                segcache.write_record(post_settings, config)
            if args.renderer == "threejs":         # no certificate (diagnostic, or a failed check) = not publishable
                cert = threejs_certify(clip, story, segments, args)
                if not cert.get("certified"):
                    report.problems += ["three.js certification: %s: %s" % (k, "; ".join(v[:3]))
                                        for k, v in sorted(cert["problems"].items())]
            stamp = provenance.stamp(clip, args.mode, report)
            videos.mark(clip, kind)
            print("done ->", clip / "out.mp4", "| asset clearance:", "cleared" if stamp["publishable_assets"] else
                  "NOT cleared for publishing (%s mode)" % args.mode)
            saved = videos.save(clip, kind)
            if saved:
                print("YOUR VIDEO:", saved)
    except KeyboardInterrupt:
        print(joblock.STOPPED, file=sys.stderr)
        raise SystemExit(130) from None
    except (RuntimeError, ValueError) as exc:
        raise SystemExit(str(exc)) from None


if __name__ == "__main__":
    main()
