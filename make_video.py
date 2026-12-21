"""One command for a whole "In this world" Short (bounce engine). Run from the project folder.

    python make_video.py new <name> --script my_script.txt      start a video from YOUR script (or --text "...")
    python make_video.py new <name>                             empty folder; write script.txt yourself / with the skill
    python make_video.py voice <name> [--format standard_short]  makes the narration from script.txt (free voice by
                                                                default, see settings.json) -> vo.wav + word timings.
                                                                Your own recording at audio/vo_raw.mp3 always wins.
                                                                --redo makes a new voice even if one exists.
    python make_video.py check <name>                           every beat: picture matches the line, collisions
                                                                (incl. extras/creatures), hook motion, cut rate,
                                                                camera (back of head, blocked, tiny, edge, inside)
    python make_video.py preview <name>                         360x640 render + contact sheets (fast; --profile preview = 540x960)
    python make_video.py final <name>                           1080x1920 final -> bounce/clips/<name>/out.mp4
    python make_video.py cast                                   list the characters you can use
    python make_video.py demo [--final]                         make the built-in test video (checks everything works)
    python make_video.py post <name>                            redo grade / captions / sound mix only
    python make_video.py dub <name>_es                          translated copy of a finished clip: needs
                                                                beats_es.json (one line per source beat); voice from
                                                                audio/vo_raw.* or the voice in settings.json; reuses the
                                                                source staging + music; then check + final as usual

Files in bounce/clips/<name>/: script.txt, plan.json (staging, see bounce/tools/plan_story.py), story.py (generated
stub; a hand-written story.py also works), audio/vo_raw.*, audio/music.wav (instrumental), timings.json, out.mp4.
Full rules: bounce/STORY_PIPELINE.md.
"""
import argparse
import glob
import json
import math
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
B = os.path.join(ROOT, "bounce")
CLIPS = os.path.join(B, "clips")
STUB = '''import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
import plan_story  # noqa: E402
FPS, SEGMENTS, frames_of, build = plan_story.load(os.path.dirname(os.path.abspath(__file__)))
'''


def clip_dir(name):
    if not name or "/" in name or "\\" in name or ".." in name or name in (".", ".."):
        sys.exit("invalid clip name %r (must be a plain folder name under bounce/clips/)" % name)
    return os.path.join(CLIPS, name)


def cmd_new(a):
    d = clip_dir(a.name)
    text = a.text or (open(a.script, encoding="utf8").read() if a.script else "")
    text = re.sub(r"\s+", " ", text).strip()
    sp = os.path.join(d, "script.txt")
    had_script = os.path.exists(sp)
    if text and had_script:
        with open(sp, encoding="utf8") as f:
            old = f.read()
        if old.split() and old.split() != text.split():
            if not getattr(a, "replace", False):
                sys.exit("a video called %r already exists, with a different script. Nothing was changed.\n"
                         "  A new video:                        pick another name\n"
                         "  The user asked to rewrite this one: add --replace (the old script is kept as a backup)" % a.name)
            n = 1
            while os.path.exists(os.path.join(d, "script.backup-%d.txt" % n)):
                n += 1
            with open(os.path.join(d, "script.backup-%d.txt" % n), "w", encoding="utf8") as f:
                f.write(old)
            print("old script kept as", os.path.join(d, "script.backup-%d.txt" % n))
    os.makedirs(os.path.join(d, "audio"), exist_ok=True)
    if text:
        with open(sp, "w", encoding="utf8") as f:
            f.write(text)
    if not had_script and a.name != "demo" and not os.path.exists(os.path.join(d, "project.json")):
        sys.path.insert(0, os.path.join(ROOT, "tools"))    # every new video gets a record, so `final` asks for the user's yes
        import oddtown
        oddtown.new_project(a.name, oddtown.AUTO_REQUEST)
    if not os.path.exists(os.path.join(d, "story.py")):
        with open(os.path.join(d, "story.py"), "w") as f:
            f.write(STUB)
    pp = os.path.join(d, "plan.json")
    if text and not os.path.exists(pp):
        # skeleton: one beat per sentence, to be staged (set, place, do) by the assistant
        sents = re.findall(r"[^.!?]+[.!?\"]*", text)
        beats = [dict(text=s.strip(), set="baseplate", place={}, do=[]) for s in sents if s.strip()]
        with open(pp, "w", encoding="utf8") as f:
            json.dump(dict(cast={}, beats=beats), f, indent=2)
    if getattr(a, "format", None) or getattr(a, "target", None) is not None:
        _format_choice(a, d)                   # saved now, so voice / check / dub reuse it without repeating it
    print("ready:", d)
    if _story_bible().gate(d):
        print("next: the novelist (production/workflows/story_bible.md, also for the user's own script), then "
              "python tools/oddtown.py bible plan %s. Nothing is drawn before that." % a.name)
    else:
        print("next: stage plan.json (sets, places, actions), then: python make_video.py voice", a.name,
              "   (or put your own recording at audio/vo_raw.mp3 first)")


def make_voice(d, dest=None, provider=None, voice=None, speed=None):
    sys.path.insert(0, os.path.join(ROOT, "audio_tools"))
    import make_voice as MV
    MV.make(d, provider=provider, voice=voice, speed=speed, dest=dest)
    return True


def _clip_format(d):
    """The length format a video was made for (production/formats/lengths.json), saved in project.json or plan.json."""
    sys.path.insert(0, os.path.join(B, "core"))
    import formats
    return formats.saved(d)[0]


def _format_choice(a, d, persist=True):
    """Resolve --format/--target against what the video saved, validate them, and save an explicit choice so later
    commands (voice, check, dub) reuse it. Exits with the reason on an invalid or contradictory choice.

    An explicit --target alone (no --format) is a deliberate duration change: it is validated and saved with the video's
    saved format, or with the default format when none was saved. Zero, negative, NaN and infinite targets are refused,
    never replaced by the format's default."""
    sys.path.insert(0, os.path.join(B, "core"))
    import formats
    saved_fmt, saved_target = formats.saved(d)
    asked_fmt = getattr(a, "format", None)
    asked_target = getattr(a, "target", None)
    fmt = asked_fmt or saved_fmt
    if asked_target is not None:
        target = asked_target
    else:
        target = saved_target if fmt == saved_fmt else None
    errors, warnings = formats.validate(fmt, target, getattr(a, "allow_speed", None))
    if errors:
        sys.exit("format: " + "; ".join(errors))
    if target is not None:
        target = float(target)
    for w in warnings + [formats.aspect_warning(d, fmt)]:
        if w:
            print("format warning: " + w)
    if persist and (asked_fmt or asked_target is not None):
        save_fmt = fmt or formats.load()["default"]          # a target-only change is stored with the default format
        save_target = target if (save_fmt == "custom" or asked_target is not None) else None
        if (save_fmt, save_target) != (saved_fmt, saved_target):
            where = formats.save(d, save_fmt, save_target)
            print("format: %s%s saved in %s" % (save_fmt, " (%g s)" % save_target if save_target else "",
                                               os.path.basename(where) if where else "nowhere yet (no project.json or plan.json)"))
            if where:
                fmt = save_fmt
    return fmt, target


def cmd_voice(a):
    """Narration + prepared vo.wav + word timings, all-or-nothing (bounce/core/voicetxn.py): a failure leaves the clip as it was.
    Your own recording: --own-audio file.mp3 --rights "<what YOU say about who owns it>" (the words must be yours: the commercial
    gate refuses a recording that has no rights statement; previews still work)."""
    d = clip_dir(a.name)
    if not os.path.exists(os.path.join(d, "script.txt")):
        sys.exit("no script.txt in %s yet: run  python make_video.py new %s --script your_script.txt" % (d, a.name))
    sys.path.insert(0, ROOT)
    from bounce.core import joblock, voicetxn
    own = getattr(a, "own_audio", None)
    with joblock.JobLock(__import__("pathlib").Path(d) / ".job.lock", f"make_video.py voice {a.name}"):   # not during a render
        have = glob.glob(os.path.join(d, "audio", "vo_raw.*"))
        if own:
            sys.path.insert(0, os.path.join(ROOT, "audio_tools"))
            import make_voice as MV
            def make_raw(dest):
                MV.register_own_audio(own, str(dest), getattr(a, "rights", None))
        elif getattr(a, "google", None):
            sys.path.insert(0, os.path.join(ROOT, "audio_tools"))
            import make_voice as MV
            def make_raw(dest):
                MV.register_google(a.google, str(dest), getattr(a, "voice_name", None) or "Leda")
        elif not have or a.redo:
            def make_raw(dest):
                make_voice(d, dest=str(dest), provider=getattr(a, "provider", None), voice=getattr(a, "voice_name", None), speed=getattr(a, "speed", None))
        else:
            make_raw = None

        fmt, target = _format_choice(a, d)

        def prep(staging):
            cmd = [sys.executable, os.path.join(B, "tools", "vo_prep.py"), str(staging),
                   os.path.join(str(staging), "script.txt"), "--max-pause", str(a.max_pause)]
            if fmt:
                cmd += ["--format", fmt]
            if target:
                cmd += ["--target", str(target)]
            if getattr(a, "allow_speed", None):
                cmd += ["--allow-speed", str(a.allow_speed)]
            subprocess.run(cmd, check=True)
        voicetxn.transact(d, make_raw, prep)
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import voice_sfx                    # plan.json "voice_sfx": a character going "Ugh!"
        for line in voice_sfx.build(d):
            print(line)


def cmd_dub(a):
    from bounce.core import joblock
    d = clip_dir(a.name)
    cfg = glob.glob(os.path.join(d, "beats_*.json"))
    if not cfg:
        sys.exit("write " + os.path.join(d, "beats_es.json") + " first (see bounce/tools/dub.py)")
    with joblock.JobLock(__import__("pathlib").Path(d) / ".job.lock", f"make_video.py dub {a.name}"):
        with open(cfg[0], encoding="utf8") as f:
            c = json.load(f)
        with open(os.path.join(d, "script.txt"), "w", encoding="utf8") as f:
            f.write(" ".join(c["beats"]))
        os.makedirs(os.path.join(d, "audio"), exist_ok=True)
        if not glob.glob(os.path.join(d, "audio", "vo_raw.*")):
            make_voice(d)   # tip: pick a voice that speaks the language in settings.json first
        subprocess.run([sys.executable, os.path.join(B, "tools", "dub.py"), d], check=True)
        raws = sorted(glob.glob(os.path.join(d, "audio", "vo_raw*")))
        vo = os.path.join(d, "audio", "vo.wav")
        if len(raws) == 1 and os.path.isfile(vo):
            from bounce.core.provenance import sha256_file
            with open(os.path.join(d, "audio", "vo_attest.json"), "w", encoding="utf-8") as f:
                json.dump({"raw_sha256": sha256_file(raws[0]), "vo_sha256": sha256_file(vo)}, f)


def _story(d):
    import importlib.util
    spec = importlib.util.spec_from_file_location("story_" + os.path.basename(d), os.path.join(d, "story.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _prop_xyz(path, t):
    """Position of a moving prop at time t from its path [(t, x, y, yaw[, z]), ...] (clamped at the ends)."""
    keys = sorted(path, key=lambda k: k[0])
    pt = lambda k: (k[1], k[2], k[4] if len(k) > 4 else 0.0)
    if t <= keys[0][0]:
        return pt(keys[0])
    for k0, k1 in zip(keys, keys[1:]):
        if t <= k1[0]:
            u = (t - k0[0]) / max(1e-6, k1[0] - k0[0])
            return tuple(a + (b - a) * u for a, b in zip(pt(k0), pt(k1)))
    return pt(keys[-1])


def _hook_action(S, secs=1.0, fps=24):
    """Does something big happen in the hook's first second? Any of: a person moves 2.5+ studs (run, fall, launch,
    crowd surge; measured as the farthest point from where they started, so a fall-and-bounce counts), a moving
    prop travels 2.5+ studs (crash, thrown object, vehicle), or a body visibly changes size (girth 0.3+)."""
    fr = S.bake(fps)["frames"][:int(secs * fps)]
    people = size = 0.0
    for n in fr[0]["actors"]:
        p0, g0 = fr[0]["actors"][n]["loc"], fr[0]["actors"][n].get("girth", 0.0)
        for f in fr:
            people = max(people, math.dist(p0, f["actors"][n]["loc"]))
            size = max(size, abs(f["actors"][n].get("girth", 0.0) - g0))
    props = 0.0
    for p in S.props:
        if p.get("path") and len(p["path"]) > 1:
            q0 = _prop_xyz(p["path"], 0.0)
            props = max(props, max(math.dist(q0, _prop_xyz(p["path"], j / fps)) for j in range(len(fr))))
    ok = people >= 2.5 or props >= 2.5 or size >= 0.3
    return ok, "people move max %.1f studs, props %.1f, size change %.2f" % (people, props, size)


def cmd_check(a):
    """Build every beat without rendering. Problems: collisions, a hook with no motion in its first second,
    shots longer than 3 s, unknown sets."""
    d = clip_dir(a.name)
    _format_choice(a, d, persist=False)        # warns when the plan's aspect differs from the saved format's
    sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera")]
    import setinfo
    st = _story(d)
    bad = 0
    sys.path.insert(0, os.path.join(B, "tools"))
    pp = os.path.join(d, "plan.json")
    if os.path.exists(pp):                  # the picture shows what the line says (user rule 2026-11-19)
        sys.path.insert(0, os.path.join(B, "tools"))
        import picture_check
        for i, missing, waived, warn in picture_check.check_plan(json.load(open(pp, encoding="utf8"))):
            for word, need in missing:
                bad += 1
                print("beat %2d PICTURE: the line says %r but the beat stages none of: %s" % (i, word, need))
            for word, why in waived:
                print("beat %2d picture waiver %r: %s   <- show the user" % (i, word, why))
            for x in warn:
                print("beat %2d picture warning: %s" % (i, x))
        plan = json.load(open(pp, encoding="utf8"))
        for i, beat_ in enumerate(plan.get("beats", [])):      # held things in front of a face on purpose
            for who, why in (beat_.get("face_cover_ok") or {}).items():
                print("beat %2d face-cover waiver %r: %s   <- show the user" % (i, who, why))
        for x in picture_check.visual_coverage(plan):
            print("beat coverage warning:", x)
        for x in _story_bible().gate(d)[:8]:
            bad += 1
            print("STORY:", x)
        if os.path.exists(os.path.join(d, "bible", "production.json")):   # what the novelist wrote is still in the video
            sys.path.insert(0, os.path.join(ROOT, "tools"))
            import bible_plan
            lost, hints = bible_plan.gaps(d)
            for x in lost:
                bad += 1
                print("STORY:", x)
            for x in hints:
                print("story warning:", x)
    tp = os.path.join(d, "timings.json")
    if os.path.exists(pp) and os.path.exists(tp):    # the wall clock must agree with every clock time the narrator says
        import clock_audit
        for problem in clock_audit.audit(json.load(open(pp, encoding="utf8")), json.load(open(tp, encoding="utf8"))):
            bad += 1
            print("CLOCK:", problem)
    director = None
    if os.path.exists(pp):                  # is the camera on what the line is about? (bounce/tools/direct_check.py)
        import direct_check
        director = direct_check.Director(d)
        if len(director.p.get("beats", [])) != len(st.SEGMENTS):
            director = None
        else:
            for i in range(len(st.SEGMENTS)):
                for rule, why in director.waivers(i).items():
                    print("beat %2d direction waiver %s: %s   <- show the user" % (i, rule, why))
    for i, seg in enumerate(st.SEGMENTS):
        name, t0, t1, set_name = seg[:4]
        os.environ["SEG"] = str(i)
        S = st.build(i)
        msgs = []
        try:
            import face_state                 # Style 02 cast: record, face names and gaze must all be real
            face_state.validate(S)
        except ValueError as e:
            msgs.append("face/cast: %s" % e)
        if set_name.replace("_night", "") not in setinfo.SETS and set_name not in setinfo.SETS:
            msgs.append("unknown set %r: build it (render/setlib) first" % set_name)
        for t, x, y, ov in S.collisions():
            msgs.append("bodies overlap: %s + %s at %.2fs (%.2f studs)" % (x, y, t, ov))
        import shot_check                     # camera + extras/creature checks (OLD_VIDEO_ISSUES.md 10-18)
        msgs += shot_check.check(S)
        advice = director.check_beat(i, S) if director else []
        if director and director.strict:
            msgs += advice
            advice = []
        import overlay_check                  # System windows and hand-held items in front of faces
        msgs += overlay_check.check(S)
        cuts = sorted([c[0] for c in S.cuts] + [S.duration])
        for c0, c1 in zip(cuts, cuts[1:]):
            if c1 - c0 > 3.05:
                msgs.append("shot %.1f-%.1fs is %.1fs long (max 3 s)" % (c0, c1, c1 - c0))
        if i == 0:
            ok, what = _hook_action(S)
            if not ok:
                msgs.append("HOOK: nothing big happens in the first second (%s): stage this premise's own action "
                            "at w0 (a fall, crowd surge, crash, prop flying in, growing...)" % what)
        print("beat %2d %-14s %5.2f-%5.2f %-16s %s" % (i, name, t0, t1, set_name, "ok" if not msgs else ""))
        for m in msgs:
            print("    - " + m)
        bad += len(msgs)
        for m in advice:                      # a video staged before these rules: told, not blocked
            print("    ~ direction advice: " + m)
    try:                                   # asset clearance: advisory here; `final` enforces it (--mode commercial)
        from bounce.core import provenance
        from bounce import run as _run
        os.environ.pop("SEG", None)
        bakes = [_run.bake_scene(st.build(i), st.FPS, i, read_only=True) for i in range(len(st.SEGMENTS))]
        print("\n" + provenance.preflight(d, bakes, "diagnostic").text())
    except Exception as e:                 # noqa: BLE001  (never hide the staging result behind a clearance error)
        print("\nPROVENANCE: could not be checked (%s)" % e)
    if _sounds().declared(clip_dir(a.name)) and os.path.isfile(os.path.join(clip_dir(a.name), "timings.json")):
        print("SOUND:", flush=True)
        if subprocess.run([sys.executable, os.path.join(ROOT, "tools", "sounds.py"), clip_dir(a.name)]).returncode:
            bad += 1
    print("\n%d problem(s)" % bad)
    return bad


def _require_clean_check(name):
    """A full-size video is hours of drawing: it does not start while `check` still finds problems. Its own process, so
    nothing the check loads or sets leaks into the render."""
    print("checking the staging before the full-size render...", flush=True)
    if subprocess.run([sys.executable, os.path.abspath(__file__), "check", name]).returncode:
        sys.exit("final has not started: `check` found problems (listed above). Fix them in plan.json, run  "
                 "python make_video.py check %s  until it says 0 problem(s), then run final again." % name)


def _render(a, extra):
    from bounce.tools import story_render

    for name in ("force_segs", "segs", "grade", "music_db", "mode", "captions", "cap_placement"):
        value = getattr(a, name, None)
        if value is not None:
            extra += ["--" + name.replace("_", "-"), value]
    if getattr(a, "list_changes", False):
        extra += ["--list-changes"]
    ambience = getattr(a, "ambience", None)
    if ambience is not None:
        extra += ["--ambience" if ambience else "--no-ambience"]
    if getattr(a, "blender_reference", False):
        extra += ["--blender-reference"]
    if getattr(a, "allow_missing", False):
        extra += ["--allow-missing"]
    if getattr(a, "threejs_quality", None):
        extra += ["--threejs-quality", a.threejs_quality]
    if getattr(a, "threejs_effects", None):
        extra += ["--threejs-effects", a.threejs_effects]
    story_render.main([clip_dir(a.name)] + extra, command=f"make_video.py {a.cmd} {a.name}")


def cmd_status(name):
    from pathlib import Path
    from bounce.core import joblock

    print("GPU:", joblock.describe(joblock.status(joblock.GPU_LOCK)))
    if name:
        clip = Path(clip_dir(name))
        if not clip.is_dir():
            sys.exit(f"No clip named {name!r}. Check the name and rerun status.")
        print(f"Clip {name}:", joblock.describe(joblock.status(clip / ".job.lock")))
    else:
        active = False
        for clip in sorted(Path(CLIPS).iterdir()):
            if clip.is_dir():
                info = joblock.status(clip / ".job.lock")
                if info["state"] == "held":
                    active = True
                    print(f"Clip {clip.name}:", joblock.describe(info))
        if not active:
            print("No clip jobs running.")


def cmd_demo(a):
    """The test video: copies examples/demo into bounce/clips/demo, then voice, check and a quick render."""
    import shutil
    d = clip_dir("demo")
    os.makedirs(os.path.join(d, "audio"), exist_ok=True)
    for f in ("script.txt", "plan.json"):
        shutil.copy(os.path.join(ROOT, "examples", "demo", f), os.path.join(d, f))
    if not os.path.exists(os.path.join(d, "story.py")):
        open(os.path.join(d, "story.py"), "w").write(STUB)
    a.name, a.target, a.redo, a.format = "demo", 15.0, False, "custom"
    a.mode = "diagnostic"      # the demo uses the bundled Roblox-origin characters: a test video, never for publishing
    print("1/3 making the voice...")
    cmd_voice(a)
    print("2/3 checking the staging...")
    cmd_check(a)
    print("3/3 drawing the video (about 1-5 minutes)...")
    if a.final:
        _require_1080p_authorization(a)
        _render(a, ["--res", "1080x1920", "--samples", "24", "--quality", "final", "--jobs", a.jobs])
    else:
        _render(a, ["--res", "540x960", "--samples", "8", "--jobs", str(a.jobs)])
    print()
    print("YOUR TEST VIDEO IS READY: " + os.path.join(d, "out.mp4"))


PROFILES = {"draft": ("360x640", "4"), "preview": ("540x960", "8")}     # docs/phase_2/render_profiles.md


def plan_aspect(name):
    """"9:16" (default) or "16:9": plan.json -> "aspect" (see bounce/camera/aspect.py)."""
    try:
        with open(os.path.join(clip_dir(name), "plan.json"), encoding="utf8") as f:
            return json.load(f).get("aspect") or "9:16"
    except (OSError, ValueError):
        return "9:16"


def res_for(profile, name):
    sys.path.insert(0, os.path.join(B, "camera"))
    import aspect
    return aspect.RESOLUTIONS[profile][plan_aspect(name)]


def _require_1080p_authorization(a):
    """A full-size render takes hours on most computers: the user must ask for it."""
    if not getattr(a, "authorize_1080p", False):
        sys.exit("final draws the full size (1080x1920, or 1920x1080 for a 16:9 project). That can take hours, so it needs your say-so. "
                 "How long on this computer:  python tools/oddtown.py estimate %s --res 1080x1920\n"
                 "Use  preview  (360x640) or  preview --profile preview  (540x960) for now. When you have decided to draw the full size, "
                 "add  --authorize-1080p." % a.name)


def _story_bible():
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import story_bible
    return story_bible


def renderer_of(name):
    """The renderer a video is for: project.json and/or plan.json "renderer"; Blender when neither says (production/RULES.md
    R9). Malformed or conflicting metadata stops here (bounce/core/renderer_choice.py), never falls back to Blender."""
    from bounce.core import renderer_choice
    try:
        return renderer_choice.project_renderer(clip_dir(name))[0]
    except renderer_choice.RendererError as e:
        sys.exit(str(e))


def _require_blender_renderer(a, final=False):
    """Which renderer draws this video (bounce/core/renderer_choice.backend): Blender projects use Blender, Three.js projects
    use Three.js (previews only; finals stay blocked until Three.js has the same commercial safeguards), and a Blender
    reference preview of a Three.js video needs --blender-reference, given only when the user asked for one. Unknown or
    conflicting metadata stops here; nothing ever switches renderer by itself."""
    from bounce.core import renderer_choice
    try:
        used = renderer_choice.backend(clip_dir(a.name), a.name, reference=bool(getattr(a, "blender_reference", False)),
                                       final=final)
    except renderer_choice.RendererError as e:
        if getattr(a, "list_changes", False) and "finals stay blocked" in str(e):
            return "threejs"                                # listing changes draws nothing
        sys.exit(str(e))
    if used == "blender-reference":
        print("Blender reference preview of a Three.js video (asked for by the user).")
    elif used == "threejs" and not getattr(a, "list_changes", False):
        print("Three.js preview: diagnostic until it has been compared with Blender (docs/RENDERER_MATRIX.md).")
    return used


def _require_story_bible(name, final=True):
    """No video is drawn before the novelist has said what is on screen (production/workflows/story_bible.md), unless the
    user asked for a quick one. Videos from before this rule keep their old, looser gate, at full size only."""
    if name == "demo":
        return
    d = clip_dir(name)
    sb = _story_bible()
    if sb.required(d):
        problems = sb.gate(d)
        if problems:
            sys.exit("This video is not drawn yet:\n  - " + "\n  - ".join(problems[:8]))
        return
    if not final:
        return
    data = sb.load(d)[0]
    if data and isinstance(data.get("shots"), list) and data["shots"]:
        return
    plan = os.path.join(d, "plan.json")
    if os.path.exists(plan):
        with open(plan, encoding="utf8") as f:
            if json.load(f).get("quick"):
                return
    sys.exit("This video has no story bible, so the full-size video is not drawn. Run the story writer "
             "(production/workflows/story_bible.md). Only if the user asked for a quick one, put their words in plan.json "
             "as \"quick\": \"<what they said>\".")


def _require_project_approvals(a):
    """A clip that has a /oddtown project record (bounce/clips/<name>/project.json) may only be finalised when the user's look, audio and
    final approvals exist and still match the files as they are NOW. --authorize-1080p is permission to spend the render time, not
    approval of the video. Clips without a project record are the old workflow: unchanged."""
    if not os.path.isfile(os.path.join(clip_dir(a.name), "project.json")):
        return
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import oddtown
    problems = oddtown.final_gate(a.name)
    if problems:
        sys.exit("final is blocked until the user has approved this exact version:" + chr(10) + "  - " + (chr(10) + "  - ").join(problems) +
                 chr(10) + "(the assistant records an approval only from the user's own words: tools/oddtown.py project approve)")


def _sounds():
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import sounds
    return sounds


def _require_sound(name):
    """A final never falls back to the built-in synth bed: the script chooses music (tools/sounds.py) or the user supplies a file."""
    if not _sounds().declared(clip_dir(name)) and not glob.glob(os.path.join(clip_dir(name), "audio", "music.*")):
        sys.exit("no music is chosen for this video: set \"music\" in plan.json (see python tools/sounds.py list), or ask the user for a track")


def cmd_cast():
    """Every character you can put in a video (assets/avatars_classic/<name>)."""
    base = os.path.join(ROOT, "assets", "avatars_classic")
    names = sorted(n for n in os.listdir(base) if os.path.exists(os.path.join(base, n, "avatar.json")))
    roles = {}
    for n in names:
        spec = os.path.join(ROOT, "avatars_classic", n + ".json")
        if os.path.exists(spec):
            with open(spec, encoding="utf8") as f:
                roles[n] = json.load(f).get("role", "")
    print("%d characters (picture of all of them: assets/cast_lineup.jpg; after adding characters: python tools/cast_picture.py):" % len(names))
    for n in names:
        print("  %-12s %s" % (n, roles.get(n, "")))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["new", "voice", "check", "preview", "final", "post", "dub", "cast", "demo", "status"])
    ap.add_argument("name", nargs="?")
    ap.add_argument("--script")
    ap.add_argument("--text")
    ap.add_argument("--replace", action="store_true", help="new: replace the script of a video that already exists (keeps a backup)")
    ap.add_argument("--target", type=float, default=None,
                    help="voice: target length in seconds (default: the format's target, production/formats/lengths.json)")
    ap.add_argument("--format", default=None,
                    help="voice: micro_short, standard_short (default), extended_short, long_form, town_classic or custom")
    ap.add_argument("--allow-speed", type=float, default=None,
                    help="voice: allow the narration to be sped up, at most this much (e.g. 1.05). Off by default")
    ap.add_argument("--jobs", default=None)
    ap.add_argument("--max-pause", type=float, default=0.35,
                    help="voice: longest silence kept between phrases, seconds (0.35 keeps sentence stops; under 0.3 sounds choppy)")
    ap.add_argument("--redo", action="store_true", help="voice: make a new voice even if one exists")
    ap.add_argument("--provider", choices=["edge", "kokoro", "elevenlabs"], help="voice: pick the voice provider for this run (default: settings.json)")
    ap.add_argument("--voice-name", help="voice: pick the voice (e.g. am_michael, en-US-AndrewNeural)")
    ap.add_argument("--speed", type=float, help="voice: speaking speed for a made voice (1.0 normal, 0.9 slower; default settings.json)")
    ap.add_argument("--google", help="voice: the .wav you downloaded from Google AI Studio speech")
    ap.add_argument("--own-audio", help="voice: use YOUR recording of the script (mp3/wav/m4a...) instead of a made voice")
    ap.add_argument("--rights", help="voice --own-audio: your own words about who owns the recording (the commercial gate needs them)")
    ap.add_argument("--final", action="store_true", help="demo: full quality 1080x1920")
    ap.add_argument("--force-segs", help="preview/final: redraw these zero-based segments (e.g. 0,3)")
    ap.add_argument("--segs", help="preview/final: limit this run to these zero-based segments")
    ap.add_argument("--list-changes", action="store_true", help="preview/final/post: report changes, do not render")
    ap.add_argument("--grade", help="preview/final/post: grade preset, or none")
    ap.add_argument("--captions", choices=["word", "phrase", "hybrid"], help="preview/final/post: caption style (default word)")
    ap.add_argument("--cap-placement", choices=["auto", "fixed"], help="preview/final/post: caption placement")
    ap.add_argument("--music-db", help="preview/final/post: music level below voice, in dB")
    ap.add_argument("--blender-reference", action="store_true",
                    help="preview: draw a Blender reference preview of a Three.js video (only when the user asked for one)")
    ap.add_argument("--allow-missing", action="store_true",
                    help="preview of a Three.js video: draw a diagnostic preview even though features the Three.js renderer "
                         "lacks are listed as missing (only when the user accepted that)")
    ap.add_argument("--threejs-quality", choices=["fast", "balanced", "high", "preview"],
                    help="Three.js videos: render profile (default balanced; fixed for the whole render)")
    ap.add_argument("--threejs-effects", help="Three.js videos: e.g. bloom=off,dof=on (each effect can be switched off)")
    ap.add_argument("--profile", choices=sorted(PROFILES), help="preview: draft = 360x640 (default), preview = 540x960")
    ap.add_argument("--authorize-1080p", action="store_true", help="final/demo --final: you have decided to draw 1080x1920")
    ap.add_argument("--mode", choices=["commercial", "diagnostic"],
                    help="preview/final/post: commercial stops on any asset not cleared in assets/manifest.json "
                         "(default for final); diagnostic only reports and marks the video not publishable (default for preview)")
    ap.add_argument("--ambience", action=argparse.BooleanOptionalAction, default=None,
                    help="preview/final/post: add or disable per-set ambience")
    a = ap.parse_args()
    if a.cmd == "cast":
        return cmd_cast()
    if a.cmd == "status":
        return cmd_status(a.name)
    if a.list_changes:
        if a.cmd not in ("preview", "final", "post"):
            ap.error("--list-changes is only for preview, final or post.")
        sys.dont_write_bytecode = True
    if a.jobs is None:
        sys.path.insert(0, ROOT)
        import settings
        a.jobs = str(settings.load().get("render_jobs", 1))
    if a.cmd == "demo":
        return cmd_demo(a)
    if not a.name:
        ap.error("give the video's name, e.g.  python make_video.py %s my_video" % a.cmd)
    if a.cmd == "new":
        cmd_new(a)
    elif a.cmd == "voice":
        cmd_voice(a)
    elif a.cmd == "check":
        if cmd_check(a):
            sys.exit(1)
    elif a.cmd == "preview":
        _require_blender_renderer(a)
        if not a.list_changes:
            _require_story_bible(a.name, final=False)
        res, samples = PROFILES[a.profile or "draft"]
        res = res_for(a.profile or "draft", a.name)
        _render(a, ["--res", res, "--samples", samples, "--jobs", str(a.jobs)])   # --jobs 2 halves the memory (each Blender job holds about 1.3 GB)
        if not a.list_changes:
            subprocess.run([sys.executable, os.path.join(B, "tools", "frame_qc.py"), clip_dir(a.name)])
    elif a.cmd == "final":
        _require_blender_renderer(a, final=True)
        if a.mode == "diagnostic" and os.path.isfile(os.path.join(clip_dir(a.name), "project.json")):
            sys.exit("final on a /oddtown project cannot run in diagnostic mode (use `preview` for diagnostic renders).")
        _require_1080p_authorization(a)
        _require_project_approvals(a)
        _require_story_bible(a.name)
        _require_sound(a.name)
        if not a.list_changes:
            _require_clean_check(a.name)
        _render(a, ["--res", res_for("final", a.name), "--samples", "24", "--quality", "final", "--jobs", a.jobs])
    elif a.cmd == "dub":
        cmd_dub(a)
    elif a.cmd == "post":
        if a.mode is None:
            prov_p = os.path.join(clip_dir(a.name), "out.provenance.json")
            if os.path.isfile(prov_p):
                try:
                    with open(prov_p, encoding="utf8") as f:
                        a.mode = json.load(f).get("mode")
                except (OSError, ValueError):
                    pass
        _render(a, ["--only-post"])


if __name__ == "__main__":
    main()
