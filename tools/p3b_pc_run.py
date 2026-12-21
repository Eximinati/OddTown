"""Phase 3B run 3 on the owner's Windows PC (Blender 3.6, EEVEE): the shots the run-2 review changed, one Blender job
at a time, each stopped when free RAM falls below the floor. Diagnostic previews only; nothing here approves anything.

    python tools\\p3b_pc_run.py list                      the jobs, their output folders and whether each is done
    python tools\\p3b_pc_run.py hug --frames 1-3          a first look: three frames into the job's folder
    python tools\\p3b_pc_run.py hug                       one job (a finished job is skipped; --redo draws it again)
    python tools\\p3b_pc_run.py all                       every job not yet done, in the order listed

Options: --blender PATH (default: the Blender 3.6 that settings.json names, as every other tool finds it), --min-free-gb 1.5 (the floor; 0 turns the guard off), --redo, --frames A-B.
Outputs go under renders\\phase_3b\\run3\\<job>\\ (frames\\, contact_sheet.png, preview.mp4 when ffmpeg is on PATH,
timing.json, blender.log); a job is done when its done_r3.json exists. Skipped on purpose: the environment stills of
Rowan Lane, Rowan Home and Petal Square (unchanged since run 2).
"""
import argparse
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import p3b_ramguard  # noqa: E402

REV = "r3"
OUT = os.path.join("renders", "phase_3b", "run3")
SHOW, INTER = "bounce/scenes/p3b_showcase.py", "bounce/scenes/p3b_interactions.py"
FACES = "neutral,happy,sad@1.0,affectionate,shy,embarrassed,jealous,scared,surprised,heartbroken@1.0,relieved,nervous"


def jobs():
    j = [("characters", dict(kind="characters"))]
    for cid in ("elio", "iris"):
        for outfit in ("casual", "date", "fantasy"):
            j.append(("portrait_%s_%s" % (cid, outfit), dict(scene=SHOW, env={"SCENE": "portrait", "CHAR": cid, "OUTFIT": outfit},
                                                            res="1080x1350", only="30,92", quality="final", samples=32)))
    j += [("duo_stills", dict(scene=SHOW, env={"SCENE": "duo"}, res="1080x1350", only="34,110", quality="final", samples=32)),
          ("duo_clip", dict(scene=SHOW, env={"SCENE": "duo"}, res="540x960")),
          ("dialogue", dict(scene=SHOW, env={"SCENE": "dialogue"}, res="540x960"))]
    for look in ("day", "dusk_clear", "moonlit"):
        j.append(("env_lanternfall_" + look, dict(scene=SHOW, env={"SCENE": "env", "SET": "lanternfall", "LOOK": look},
                                                  res="720x1280", only="12", quality="final", samples=24)))
    for n in ("hug", "hands", "catch"):
        j.append((n, dict(scene=INTER, env={"SCENE": n}, res="540x960")))
    return j


def out_dir(name):
    return os.path.join(ROOT, OUT, name)


def is_done(name):
    p = os.path.join(out_dir(name), "done_%s.json" % REV)
    return os.path.isfile(p)


def run_job(name, spec, a):
    out = out_dir(name)
    env = dict(os.environ, ODDTOWN_PY=sys.executable, ODDTOWN_MODE="diagnostic", **spec.get("env", {}))
    env.setdefault("ODDTOWN_ENGINE", "eevee")
    t = time.time()
    if spec.get("kind") == "characters":
        cmd = [a.blender, "-b", "--factory-startup", "--python-exit-code", "1", "-P",
               os.path.join(ROOT, "tools", "render_phase3b_characters.py"), "--", "--views", "front,q34,side,rear,pose",
               "--faces", FACES, "--out", os.path.relpath(out, ROOT), "--res", "540x720"]
        code, so, se, low = p3b_ramguard.run(cmd, a.min_free_gb, env=env, cwd=ROOT)
        os.makedirs(out, exist_ok=True)
        with open(os.path.join(out, "blender.log"), "w", encoding="utf-8") as f:
            f.write(so + "\n--- stderr ---\n" + se)
        drawn = len([f for f in os.listdir(out) if f.endswith(".png")])
        if code != 0 or drawn < 54:
            sys.exit("characters FAILED: exit %d, %d of 54 pictures (log: %s)" % (code, drawn, os.path.join(out, "blender.log")))
        subprocess.run([sys.executable, os.path.join(ROOT, "tools", "p3b_sheets.py"), "characters", "--dir",
                        os.path.relpath(out, ROOT)], cwd=ROOT, check=True)
        info = dict(pictures=drawn, lowest_free_ram_gb=round(low, 2))
    else:
        cmd = [sys.executable, os.path.join(ROOT, "tools", "p3b_preview.py"), os.path.join(ROOT, spec["scene"]),
               "--out", out, "--res", spec["res"], "--blender", a.blender, "--min-free-gb", str(a.min_free_gb),
               "--quality", spec.get("quality", "preview"), "--samples", str(spec.get("samples", 16))]
        if spec.get("only") and not a.frames:
            cmd += ["--only", spec["only"]]
        elif a.frames:
            cmd += ["--frames", a.frames]
        r = subprocess.run(cmd, env=env, cwd=ROOT)
        if r.returncode != 0:
            sys.exit("%s FAILED (exit %d): see %s" % (name, r.returncode, os.path.join(out, "blender.log")))
        info = json.load(open(os.path.join(out, "timing.json"), encoding="utf-8"))
        need = len(spec["only"].split(",")) if spec.get("only") and not a.frames else (None if a.frames else info.get("frames"))
        if need is not None and info.get("drawn") != need:
            sys.exit("%s FAILED: %s of %s frames drawn (see %s)" % (name, info.get("drawn"), need, os.path.join(out, "blender.log")))
    if a.frames:                                            # a test slice is never marked done
        print("%s: test frames %s drawn in %s (not marked done)" % (name, a.frames, out))
        return
    with open(os.path.join(out, "done_%s.json" % REV), "w", encoding="utf-8") as f:
        json.dump(dict(job=name, rev=REV, seconds=round(time.time() - t), engine=env["ODDTOWN_ENGINE"], **info), f, indent=1)
    print("%s done in %.0f s -> %s" % (name, time.time() - t, out))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("what", nargs="+", help="list | all | job names")
    ap.add_argument("--blender", default="", help="default: settings.blender_exe() (settings.json, BLENDER, PATH, installs)")
    ap.add_argument("--min-free-gb", type=float, default=1.5)
    ap.add_argument("--redo", action="store_true")
    ap.add_argument("--frames")
    a = ap.parse_args(argv)
    if not a.blender and a.what != ["list"]:
        sys.path.insert(0, ROOT)
        import settings
        a.blender = settings.blender_exe()
    J = jobs()
    names = [n for n, _ in J]
    if a.what == ["list"]:
        for n, s in J:
            print("%-26s %-6s %s" % (n, "done" if is_done(n) else "-", os.path.join(OUT, n)))
        return 0
    want = names if a.what == ["all"] else a.what
    bad = [w for w in want if w not in names]
    if bad:
        sys.exit("unknown job(s): %s (see: list)" % ", ".join(bad))
    for n, s in J:
        if n not in want:
            continue
        if is_done(n) and not a.redo and not a.frames:
            print("%s: already done, skipped" % n)
            continue
        try:
            run_job(n, s, a)
        except p3b_ramguard.LowMemory as e:
            sys.exit("%s stopped: %s" % (n, e))
    return 0


if __name__ == "__main__":
    sys.exit(main())
