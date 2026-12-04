"""Rerunnable reliability demo on a tiny throwaway clip (2 beats of blackboard_1b, 180x320, 2 samples, Blender 3.6).

    python tools/reliability_demo.py            # about 10-20 minutes on the Intel HD 4600
    -> docs/phase_2/reliability_evidence.json   (what each step printed and measured)

Scenarios, each judged by the program's own output and by file hashes, not by what the demo expects to see:
  A cold render                  B repeat -> every segment and post step cached, Blender not started
  C lock collision               a second real process is refused while the first renders; the first is not disturbed
  D interruption                 the first process is killed mid-segment; the lock is free again; the rerun draws only
                                 the missing frames and the result matches a clean render
  E change one shot              only that segment re-renders; the other stays cached; the video is rebuilt
  F change only audio / captions segments stay cached, the 3D frames are byte-identical, only post steps re-run
The renderer is frozen first: any edit to blender_render.py, sets*.py or fx.py invalidates every cache by design.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLIP = ROOT / "bounce" / "clips" / "_rel_demo"
SRC = ROOT / "bounce" / "clips" / "blackboard_1b"
EVID = ROOT / "docs" / "phase_2" / "reliability_evidence.json"
BASE = [sys.executable, str(ROOT / "bounce" / "tools" / "story_render.py"), str(CLIP), "--res", "180x320", "--samples", "2",
        "--quality", "preview", "--mode", "diagnostic", "--jobs", "1"]
log = {}


def make_clip():
    if CLIP.exists():
        shutil.rmtree(CLIP)
    (CLIP / "audio").mkdir(parents=True)
    plan = json.loads((SRC / "plan.json").read_text(encoding="utf8"))
    tm = json.loads((SRC / "timings.json").read_text(encoding="utf8"))
    plan["beats"] = plan["beats"][:2]
    (CLIP / "plan.json").write_text(json.dumps(plan, indent=1), encoding="utf8")
    json.dump({"words": tm["words"][:33], "times": tm["times"][:33], "duration": 9.45}, open(CLIP / "timings.json", "w"))
    (CLIP / "script.txt").write_text(" ".join(b["text"] for b in plan["beats"]), encoding="utf8")
    for f in ("story.py", "sfx.json", "amb.json"):
        if (SRC / f).exists():
            shutil.copy(SRC / f, CLIP / f)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(SRC / "audio" / "vo.wav"), "-t", "9.45",
                    str(CLIP / "audio" / "vo.wav")], check=True)


def run(extra=(), env=None, check=False):
    t = time.time()
    p = subprocess.run(BASE + list(extra), capture_output=True, text=True, env=dict(os.environ, **(env or {})))
    return {"seconds": round(time.time() - t, 1), "code": p.returncode, "out": (p.stdout + p.stderr).strip()}


def states(out):
    s = {}
    for line in out.splitlines():
        if line.startswith("segment "):
            s[line.split()[1]] = "cached" if " cached" in line else "re-render"
        if line.startswith("post "):
            s[line.split(":")[0]] = "run" if "will run" in line else "cached"
    return s


def frames_hash(seg):
    h = hashlib.sha256()
    for f in sorted((CLIP / "segs" / str(seg) / "frames").glob("*.png")):
        h.update(f.read_bytes())
    return h.hexdigest()[:16]


def kill_tree(pid):
    subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)


def main():
    make_clip()
    # A
    a = run()
    log["A_cold"] = dict(states=states(a["out"]), seconds=a["seconds"], code=a["code"], out_mp4=(CLIP / "out.mp4").exists())
    clean = {i: frames_hash(i) for i in (0, 1)}
    # B
    b = run()
    log["B_repeat"] = dict(states=states(b["out"]), seconds=b["seconds"], code=b["code"],
                           blender_started="blender" in b["out"].lower() and "frames" in b["out"].lower())
    # C + D: force segment 1, collide, kill mid-way
    proc = subprocess.Popen(BASE + ["--force-segs", "1"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    lock = CLIP / ".job.lock"
    t0 = time.time()
    while time.time() - t0 < 60 and not (lock.exists() and lock.stat().st_size):
        time.sleep(0.5)
    time.sleep(10)
    second = run()
    log["C_collision"] = dict(second_code=second["code"], second_seconds=second["seconds"], second_said=second["out"][-300:],
                              first_still_running=proc.poll() is None)
    time.sleep(25)                       # let some frames of segment 1 land
    partial = len(list((CLIP / "segs" / "1").rglob("*.png")))
    kill_tree(proc.pid)
    proc.wait()
    time.sleep(2)
    after_kill = run(["--list-changes"])  # --list-changes takes no lock; real lock test is the rerun below
    r = run()
    log["D_interruption"] = dict(frames_on_disk_when_killed=partial, rerun_code=r["code"], rerun_seconds=r["seconds"],
                                 rerun_states=states(r["out"]), result_matches_clean_render=(
                                     {i: frames_hash(i) for i in (0, 1)} == clean), out_mp4=(CLIP / "out.mp4").exists())
    # E: change one shot in beat 1
    plan = json.loads((CLIP / "plan.json").read_text(encoding="utf8"))
    shots = plan["beats"][1]["shots"]
    shots[0]["az"] = shots[0].get("az", 0) + 12
    (CLIP / "plan.json").write_text(json.dumps(plan, indent=1), encoding="utf8")
    before0 = frames_hash(0)
    lc = run(["--list-changes"])
    e = run()
    log["E_one_shot_changed"] = dict(planned=states(lc["out"]), actual=states(e["out"]), seconds=e["seconds"],
                                     seg0_frames_unchanged=frames_hash(0) == before0, seg1_frames_changed=frames_hash(1) != clean[1])
    # F: audio / captions only
    f0, f1 = frames_hash(0), frames_hash(1)
    f = run(["--only-post", "--music-db", "17"])
    g = run(["--only-post", "--captions", "phrase"])
    log["F_audio_captions_only"] = dict(music_db=dict(states=states(f["out"]), code=f["code"], seconds=f["seconds"]),
                                        captions=dict(states=states(g["out"]), code=g["code"], seconds=g["seconds"]),
                                        frames_byte_identical=(frames_hash(0), frames_hash(1)) == (f0, f1))
    EVID.write_text(json.dumps(log, indent=1), encoding="utf8")
    print(json.dumps(log, indent=1))


if __name__ == "__main__":
    main()
