"""Phase 2 controlled comparison on the owner's machine: one GLB export session, then one 114-frame 540x960 preview of
blackboard_1b segment 0 with each renderer, measured. Every step is separate so the person (or the AI on their PC) can
stop between them; nothing here installs anything globally or renders more than the approved budget.

    python tools/phase2_benchmark.py machine                      hardware, OS, GPU, versions -> out/phase2/machine.json
    python tools/phase2_benchmark.py bake                         the benchmark bake (faces composed), checked against the golden v2
    python tools/phase2_benchmark.py install                      npm ci in renderers/threejs, timed and sized (no browser download
                                                                  on Windows: Edge is reused; --browser bundled downloads one there)
    python tools/phase2_benchmark.py export                       the one Blender export session (no frames)
    python tools/phase2_benchmark.py render blender --frames 1-3  look at out/phase2/blender/frames, then:
    python tools/phase2_benchmark.py render blender --frames 4-114
    python tools/phase2_benchmark.py render threejs --frames 1-3  look, then:
    python tools/phase2_benchmark.py render threejs --frames 4-114
    python tools/phase2_benchmark.py compare                      side by side at 1/40/80/114, MP4 previews, results.json

Stops (owner's budget): 30 minutes per renderer, one job at a time, free memory below 1.5 GB, any render error, a lost
WebGL context or a blank frame. A render never starts while the other renderer's job lock is held.
Outputs: out/phase2/ (not committed). Send back out/phase2/results.json, machine.json, the comparison PNGs and both MP4s.
"""
import argparse
import ctypes
import json
import os
import platform
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "bounce" / "core"))
OUT = ROOT / "out" / "phase2"
CLIP = ROOT / "bounce" / "clips" / "blackboard_1b"
GOLDEN = ROOT / "tests" / "fixtures" / "bake_v2" / "blackboard_1b_seg0.v2.json"
RES, SAMPLES, FPS, COUNT = "540x960", 8, 24, 114
BUDGET_S, MIN_FREE_GB = 30 * 60, 1.5
BLENDER_DOF = "0"                           # blender_render --dof: 0 = the look's automatic focus blur, -1 = off
COMPARE_FRAMES = (1, 40, 80, 114)
MIN_PLAIN_FRAMES = 24                       # one second of frames with no effect on screen, at least, to calibrate
RENDERER_DIR = ROOT / "renderers" / "threejs"


def save(name, data):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(data, indent=1), encoding="utf-8")


def load(name, default=None):
    p = OUT / name
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else default


def free_gb():
    if sys.platform == "win32":
        class MS(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong), ("ullTotalPhys", ctypes.c_ulonglong),
                        ("ullAvailPhys", ctypes.c_ulonglong), ("ullTotalPageFile", ctypes.c_ulonglong),
                        ("ullAvailPageFile", ctypes.c_ulonglong), ("ullTotalVirtual", ctypes.c_ulonglong),
                        ("ullAvailVirtual", ctypes.c_ulonglong), ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
        m = MS()
        m.dwLength = ctypes.sizeof(MS)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return m.ullAvailPhys / 2 ** 30
    try:
        for line in open("/proc/meminfo"):
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) / 2 ** 20
    except OSError:
        pass
    return float("nan")


def peak_mb(pid):
    """Peak working set of a process (Windows) or its high-water mark (Linux); None where it cannot be read."""
    try:
        if sys.platform == "win32":
            class PMC(ctypes.Structure):
                _fields_ = [("cb", ctypes.c_ulong), ("PageFaultCount", ctypes.c_ulong)] + [
                    (n, ctypes.c_size_t) for n in ("PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
                                                   "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage",
                                                   "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage")]
            h = ctypes.windll.kernel32.OpenProcess(0x0410, False, pid)
            if not h:
                return None
            c = PMC()
            c.cb = ctypes.sizeof(PMC)
            ok = ctypes.windll.psapi.GetProcessMemoryInfo(h, ctypes.byref(c), c.cb)
            ctypes.windll.kernel32.CloseHandle(h)
            return round(c.PeakWorkingSetSize / 2 ** 20) if ok else None
        for line in open("/proc/%d/status" % pid):
            if line.startswith("VmHWM:"):
                return round(int(line.split()[1]) / 1024)
    except (OSError, AttributeError):
        return None
    return None


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def git_head():
    return run(["git", "-C", str(ROOT), "rev-parse", "HEAD"]).stdout.strip()


# ------------------------------------------------------------------ steps

def cmd_machine(a):
    info = dict(when=time.strftime("%Y-%m-%d %H:%M:%S"), commit=git_head(), os=platform.platform(),
                python=sys.version.split()[0], cpu=platform.processor(), cores=os.cpu_count(), free_ram_gb=round(free_gb(), 2))
    if sys.platform == "win32":
        ps = ("Get-CimInstance Win32_VideoController | Select-Object Name,DriverVersion,AdapterRAM | ConvertTo-Json; "
              "Get-CimInstance Win32_Processor | Select-Object Name | ConvertTo-Json; "
              "(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory")
        r = run(["powershell", "-NoProfile", "-Command", ps])
        info["windows_cim"] = r.stdout.strip()[-3000:]
    else:
        info["gpu"] = run(["sh", "-c", "lspci 2>/dev/null | grep -i -E 'vga|3d' || echo none"]).stdout.strip()
    import settings
    exe = settings.blender_exe(required=False)
    info["blender"] = exe
    info["blender_version"] = run([exe, "-b", "--version"]).stdout.splitlines()[0] if exe else None
    node = shutil.which("node") or os.environ.get("ODDTOWN_NODE")
    info["node"] = run([node, "--version"]).stdout.strip() if node else None
    info["gentle_gpu_pause"] = settings.gpu_pause()
    save("machine.json", info)
    print(json.dumps(info, indent=1))


def cmd_bake(a):
    import importlib.util
    from bounce import run as brun
    import bake_v2
    spec = importlib.util.spec_from_file_location("bench_story", CLIP / "story.py")
    story = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(story)
    t0 = time.perf_counter()
    v1 = brun.bake_scene(story.build(0), story.FPS, 0)                 # composes the face pictures it needs
    secs = time.perf_counter() - t0
    v2 = bake_v2.from_v1(json.loads(v1), ROOT, clip="blackboard_1b", segment=0, first_frame=0)
    golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
    counts, same = bake_v2.verify_against_v1(golden, json.loads(v1), ROOT, tol=2e-5)
    problems = bake_v2.validate(v2, ROOT, check_files=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "bake.v1.json").write_bytes(v1)
    (OUT / "bake.v2.json").write_text(json.dumps(v2, separators=(",", ":")), encoding="utf-8")
    save("bake.json", dict(seconds=round(secs, 3), frames=len(v2["frames"]), compared=counts, golden_mismatches=same,
                           problems=problems))
    if problems or same:
        sys.exit("the benchmark bake differs from the golden data or is invalid: %s" % (problems or same)[:5])
    print("bake ok: 114 frames, identical to the golden Bake v2, every face picture on disk (%.2f s)" % secs)


def cmd_install(a):
    npm = shutil.which("npm") or shutil.which("npm.cmd")
    if not npm:
        sys.exit("npm not found: install Node 22 LTS (docs/PHASE2_PC_RUN.md step 2)")
    t0 = time.perf_counter()
    r = subprocess.run([npm, "ci", "--no-audit", "--no-fund", "--ignore-scripts"], cwd=str(RENDERER_DIR))
    secs = time.perf_counter() - t0
    if r.returncode:
        sys.exit("npm ci failed")
    size = sum(f.stat().st_size for f in (RENDERER_DIR / "node_modules").rglob("*") if f.is_file())
    info = dict(npm_ci_s=round(secs, 2), node_modules_mb=round(size / 2 ** 20, 1),
                lockfile=json.loads((RENDERER_DIR / "package-lock.json").read_text())["packages"][""]["dependencies"])
    if a.browser == "bundled":
        t1 = time.perf_counter()
        env = dict(os.environ, PLAYWRIGHT_BROWSERS_PATH=str(RENDERER_DIR / ".browsers"))
        r = subprocess.run([shutil.which("node"), str(RENDERER_DIR / "node_modules" / "playwright-core" / "cli.js"), "install",
                            "chromium-headless-shell"], cwd=str(RENDERER_DIR), env=env)
        if r.returncode:
            sys.exit("browser download failed")
        info["browser_download_s"] = round(time.perf_counter() - t1, 2)
        info["browser_mb"] = round(sum(f.stat().st_size for f in (RENDERER_DIR / ".browsers").rglob("*") if f.is_file()) / 2 ** 20, 1)
    else:
        info["browser"] = "system %s reused, nothing downloaded" % a.browser
    save("install.json", info)
    print(json.dumps(info, indent=1))


def cmd_export(a):
    import settings
    exe = settings.blender_exe()
    report = OUT / "export_report.json"
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    p = subprocess.Popen([exe, "-b", "--factory-startup", "--python", str(ROOT / "tools" / "export_glb.py"), "--",
                          "--lighting", "bright_everyday", "--report", str(report)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    out, peak = [], None
    while p.poll() is None:
        line = p.stdout.readline()
        if line:
            out.append(line)
            print(line, end="")
        peak = max(filter(None, [peak, peak_mb(p.pid)]), default=None)
        if free_gb() < MIN_FREE_GB:
            p.kill()
            sys.exit("stopped: free memory below %.1f GB" % MIN_FREE_GB)
    out += p.stdout.readlines()
    secs = time.perf_counter() - t0
    if p.returncode:
        (OUT / "export_log.txt").write_text("".join(out), encoding="utf-8")
        sys.exit("the Blender export failed (out/phase2/export_log.txt)")
    rep = json.loads(report.read_text(encoding="utf-8"))
    cache = ROOT / "renderers" / "threejs" / "assets" / "cache"
    rep.update(wall_s=round(secs, 2), blender_peak_ram_mb=peak,
               cache_mb=round(sum(f.stat().st_size for f in cache.glob("*") if f.is_file()) / 2 ** 20, 2))
    save("export.json", rep)
    print(json.dumps(rep, indent=1))


def _frames_range(text):
    a, b = (int(v) for v in text.split("-"))
    if not 1 <= a <= b <= COUNT:
        sys.exit("frames must be within 1-%d" % COUNT)
    return a, b


def cmd_render(a):
    first, last = _frames_range(a.frames)
    from bounce.core import joblock
    tag = a.renderer + ("_" + a.run if a.run else "")
    folder = OUT / tag / "frames"
    folder.mkdir(parents=True, exist_ok=True)
    rec = load("render_%s.json" % tag, dict(runs=[]))
    spent = sum(r["wall_s"] for r in rec["runs"])
    if spent >= BUDGET_S:
        sys.exit("the %s budget of 30 minutes is already used (%.0f s)" % (a.renderer, spent))
    done = sorted(int(p.stem) for p in folder.glob("*.png"))
    if any(first <= n <= last for n in done):
        sys.exit("frames in %d-%d already exist in %s: the budget allows one render of each frame" % (first, last, folder))
    with joblock.JobLock(joblock.GPU_LOCK, "phase2_benchmark render %s" % a.renderer):       # one rendering job at a time
        t0 = time.perf_counter()
        if a.renderer == "blender":
            run_info = _render_blender(folder, first, last, BUDGET_S - spent)
        else:
            run_info = _render_threejs(folder, first, last, BUDGET_S - spent, a.browser)
        run_info.update(frames=[first, last], wall_s=round(time.perf_counter() - t0, 2))
    rec["runs"].append(run_info)
    save("render_%s.json" % tag, rec)
    print(json.dumps(run_info, indent=1))
    if not run_info.get("ok"):
        sys.exit("render stopped: %s" % run_info.get("stopped"))


def _render_blender(folder, first, last, budget):
    import settings
    exe = settings.blender_exe()
    cmd = [exe, "-b", "--python", str(ROOT / "bounce" / "render" / "blender_render.py"), "--", str(OUT / "bake.v1.json"),
           str(folder), "--res", RES, "--samples", str(SAMPLES), "--blur", "0", "--dof", BLENDER_DOF, "--frames", "%d-%d" % (first, last)]
    pause = settings.gpu_pause()
    if pause is not None:
        cmd += ["--gentle", str(pause)]
    t0 = time.perf_counter()
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    stamps, peak, low, log, stopped = {}, None, free_gb(), [], None
    import threading
    reader = threading.Thread(target=lambda: log.extend(p.stdout), daemon=True)
    reader.start()
    while p.poll() is None:
        time.sleep(0.25)
        for f in folder.glob("*.png"):
            n = int(f.stem)
            if first <= n <= last and n not in stamps and f.stat().st_size:
                stamps[n] = time.perf_counter() - t0
        peak = max(filter(None, [peak, peak_mb(p.pid)]), default=None)
        low = min(low, free_gb())
        if low < MIN_FREE_GB:
            stopped = "free memory below %.1f GB" % MIN_FREE_GB
        elif time.perf_counter() - t0 > budget:
            stopped = "the 30-minute budget ran out"
        if stopped:
            p.kill()
            break
    reader.join(timeout=5)
    for f in folder.glob("*.png"):
        n = int(f.stem)
        if first <= n <= last and n not in stamps:
            stamps[n] = time.perf_counter() - t0
    text = "".join(log)
    (folder.parent / ("log_%d-%d.txt" % (first, last))).write_text(text, encoding="utf-8")
    ok = not stopped and p.returncode == 0 and "RENDERED" in text and len(stamps) == last - first + 1
    order = sorted(stamps)
    per = [stamps[n] - (stamps[order[i - 1]] if i else 0.0) for i, n in enumerate(order)]
    record = (folder.parent / "render_record.json")
    return dict(ok=ok, stopped=stopped or (None if ok else "Blender exit %s; see log" % p.returncode),
                completed=len(stamps), first_frame_s=round(stamps[order[0]], 2) if order else None,
                frame_s=dict(median=round(statistics.median(per[1:] or per), 3) if per else None,
                             p90=round(sorted(per[1:] or per)[int(0.9 * (len(per[1:] or per) - 1))], 3) if per else None,
                             each=[round(v, 3) for v in per]),
                blender_peak_ram_mb=peak, min_free_ram_gb=round(low, 2),
                record=json.loads(record.read_text(encoding="utf-8")) if record.is_file() else None)


def _render_threejs(folder, first, last, budget, browser):
    from bounce.tools import threejs_render
    report = folder.parent / ("capture_%d-%d.json" % (first, last))
    low = free_gb()
    try:
        threejs_render.draw(OUT / "bake.v2.json", folder, RES, first, last, allow_missing=True, report=report, browser=browser)
        ok, stopped = True, None
    except RuntimeError as e:
        ok, stopped = False, str(e)
    rep = json.loads(report.read_text(encoding="utf-8")) if report.is_file() else {}
    return dict(ok=ok and rep.get("ok", False), stopped=stopped or ("; ".join(rep.get("errors", [])) or None),
                completed=rep.get("completed", 0), ready_s=rep.get("ready_s"), first_frame_s=rep.get("first_frame_s"),
                render_ms=rep.get("render_ms"), frame_wall_ms=rep.get("frame_wall_ms"), gl=rep.get("gl"),
                browser=rep.get("browser"), warnings=rep.get("warnings"), missing=rep.get("missing"),
                scene_exposure_scale=_scene_scale(folder),
                min_free_ram_gb=min(low, rep.get("min_free_ram_gb", low)), node_rss_peak_mb=rep.get("node_rss_peak_mb"),
                per_frame=[dict(n=f["n"], render_ms=f["render_ms"], wall_ms=f["wall_ms"], calls=f["calls"],
                                triangles=f["triangles"], heap_mb=f["heap_mb"], shadow=f.get("shadow"))
                           for f in rep.get("frames", [])],
                max_minutes=budget / 60)


def linear_luminance(path):
    """Mean luminance of a frame in linear light (sRGB decoded), 0-1: what an exposure change scales."""
    import numpy as np
    from PIL import Image
    c = np.asarray(Image.open(path).convert("RGB"), dtype=np.float64) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return float((lin @ np.array([0.2126, 0.7152, 0.0722])).mean())


def _effect_frames():
    """Frames where a picture effect lights or covers the image (threejs_scene.effect_frames), from the benchmark bake."""
    sys.path.insert(0, str(ROOT / "bounce" / "core"))
    import threejs_scene
    bake = OUT / "bake.v2.json"
    return set(threejs_scene.effect_frames(json.loads(bake.read_text(encoding="utf-8")))) if bake.is_file() else set()


def _quantiles(ratios):
    ratios = sorted(r for r in ratios if r)
    q = lambda p: ratios[min(len(ratios) - 1, int(p * (len(ratios) - 1)))] if ratios else None   # noqa: E731
    return dict(count=len(ratios), median_ratio=q(0.5), p10_ratio=q(0.1), p90_ratio=q(0.9))


def brightness(three_dir, effect=None):
    """Per frame: Blender's and three.js's mean linear luminance, their ratio and whether a picture effect is on screen.
    The summary covers every frame; `plain` covers only frames without an effect (what calibration uses)."""
    effect = _effect_frames() if effect is None else set(effect)
    rows = []
    for n in range(1, COUNT + 1):
        b, t = OUT / "blender" / "frames" / ("%04d.png" % n), OUT / three_dir / "frames" / ("%04d.png" % n)
        if b.is_file() and t.is_file():
            lb, lt = linear_luminance(b), linear_luminance(t)
            rows.append(dict(n=n, blender=round(lb, 5), threejs=round(lt, 5), ratio=round(lb / lt, 4) if lt else None,
                             effect=n in effect))
    res = dict(frames=rows, **_quantiles(r["ratio"] for r in rows))
    res["plain"] = _quantiles(r["ratio"] for r in rows if not r["effect"])
    res["effect"] = dict(_quantiles(r["ratio"] for r in rows if r["effect"]), frames=sorted(effect))
    return res


def cmd_calibrate(a):
    """Measure the exposure that matches three.js's overall brightness to Blender's for the benchmark's lighting preset,
    from the 114 frames both renderers already drew (no rendering). Writes renderers/threejs/calibration/<preset>.json."""
    three = "threejs" + ("_" + a.threejs_run if a.threejs_run else "")
    rec = load("render_%s.json" % three)
    if not rec:
        sys.exit("no %s run recorded" % three)
    b = brightness(three)
    if b["count"] != COUNT:
        sys.exit("calibration needs all %d frames from both renderers; found %d pairs" % (COUNT, b["count"]))
    plain = b["plain"]
    if plain["count"] < MIN_PLAIN_FRAMES:
        sys.exit("only %d of %d frames have no effect on screen; calibration needs %d" % (plain["count"], COUNT,
                                                                                           MIN_PLAIN_FRAMES))
    used = ((rec.get("runs") or [{}])[-1].get("scene_exposure_scale") or 1.0)
    scale = round(plain["median_ratio"] * used, 4)                   # relative to the scale that run already used
    if not 0.5 <= scale <= 2.0:
        sys.exit("measured exposure scale %.3f is outside 0.5-2.0: a lighting bug, not a calibration" % scale)
    preset = json.loads((OUT / "bake.v2.json").read_text(encoding="utf-8"))["scene"]["lighting"]
    cal = dict(schema="oddtown.threejs_calibration/1", lighting=preset, exposure_scale=scale,
               measured=dict(when=time.strftime("%Y-%m-%d"), commit=git_head(), against="Blender 3.6 preview, %s seg 0" % CLIP.name,
                             threejs_run=three, frames=plain["count"], excluded_effect_frames=len(b["effect"]["frames"]),
                             median_ratio=plain["median_ratio"], p10_ratio=plain["p10_ratio"],
                             p90_ratio=plain["p90_ratio"], scale_in_that_run=used))
    path = ROOT / "renderers" / "threejs" / "calibration" / ("%s.json" % preset)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cal, indent=1) + "\n", encoding="utf-8")
    save("calibration_%s.json" % three, dict(cal, brightness=b))
    print("exposure scale %.4f for %s (median Blender/three.js linear luminance %.4f over the %d frames with no effect "
          "on screen) -> %s" % (scale, preset, plain["median_ratio"], plain["count"], path.relative_to(ROOT)))


def _scene_scale(folder):
    p = folder.parent / "threejs" / "scene.json"
    return json.loads(p.read_text(encoding="utf-8"))["set"].get("exposure_scale", 1.0) if p.is_file() else None


def cmd_compare(a):
    three = "threejs" + ("_" + a.threejs_run if a.threejs_run else "")
    from PIL import Image, ImageChops, ImageDraw, ImageStat
    sys.path.insert(0, str(ROOT / "bounce" / "tools"))
    import post
    res = dict(machine=load("machine.json"), bake=load("bake.json"), install=load("install.json"), export=load("export.json"),
               blender=load("render_blender.json"), threejs=load("render_%s.json" % three), threejs_run=three,
               frames={}, videos={})
    comp = OUT / ("compare" + ("_" + a.threejs_run if a.threejs_run else ""))
    comp.mkdir(parents=True, exist_ok=True)
    for n in COMPARE_FRAMES:
        b, t = OUT / "blender" / "frames" / ("%04d.png" % n), OUT / three / "frames" / ("%04d.png" % n)
        if not (b.is_file() and t.is_file()):
            res["frames"][n] = "missing: %s" % ", ".join(str(p.relative_to(ROOT)) for p in (b, t) if not p.is_file())
            continue
        ib, it = Image.open(b).convert("RGB"), Image.open(t).convert("RGB")
        side = Image.new("RGB", (ib.width * 2 + 12, ib.height + 40), "#111111")
        side.paste(ib, (0, 40))
        side.paste(it, (ib.width + 12, 40))
        d = ImageDraw.Draw(side)
        d.text((8, 12), "Blender (frame %d)" % n, fill="#ffffff")
        d.text((ib.width + 20, 12), "three.js (frame %d, diagnostic)" % n, fill="#ffffff")
        side.save(comp / ("frame_%03d.png" % n))
        diff = ImageChops.difference(ib, it)
        from PIL import ImageFilter
        eb, et = [g.convert("L").resize((135, 240)).filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 40 else 0)
                  for g in (ib, it)]
        inter = ImageStat.Stat(ImageChops.multiply(eb, et)).sum[0] / 255
        union = ImageStat.Stat(ImageChops.lighter(eb, et)).sum[0] / 255
        res["frames"][n] = dict(mean_abs_diff=round(sum(ImageStat.Stat(diff).mean) / 3, 2),
                                edge_iou=round(inter / union, 3) if union else None,
                                blender_mean=[round(v, 1) for v in ImageStat.Stat(ib).mean],
                                threejs_mean=[round(v, 1) for v in ImageStat.Stat(it).mean])
    for r in ("blender", three):
        folder = OUT / r / "frames"
        if len(list(folder.glob("*.png"))) == COUNT:
            mp4 = OUT / ("phase2_%s_preview.mp4" % r)
            post.encode(str(folder), str(mp4), FPS)                 # the existing FFmpeg step
            res["videos"][r] = dict(file=str(mp4.relative_to(ROOT)), bytes=mp4.stat().st_size,
                                    frames_bytes=sum(f.stat().st_size for f in folder.glob("*.png")))
        else:
            res["videos"][r] = "not encoded: %d of %d frames" % (len(list(folder.glob("*.png"))), COUNT)
    res["brightness"] = brightness(three)
    bt = res["brightness"]
    for label, part in (("all frames", bt), ("no effect on screen", bt["plain"]), ("effect on screen", bt["effect"])):
        if part["count"]:
            print("mean brightness Blender/three.js (linear), %s: median %.3f, p10 %.3f, p90 %.3f over %d frames "
                  "(1.0 = equal)" % (label, part["median_ratio"], part["p10_ratio"], part["p90_ratio"], part["count"]))
    save("results%s.json" % ("_" + a.threejs_run if a.threejs_run else ""), res)
    print(json.dumps(dict(frames=res["frames"], videos=res["videos"]), indent=1))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("machine")
    sub.add_parser("bake")
    i = sub.add_parser("install")
    i.add_argument("--browser", default="msedge" if sys.platform == "win32" else "bundled",
                   choices=["msedge", "chrome", "bundled"])
    sub.add_parser("export")
    r = sub.add_parser("render")
    r.add_argument("renderer", choices=["blender", "threejs"])
    r.add_argument("--frames", required=True)
    r.add_argument("--browser", default="auto", choices=["auto", "msedge", "chrome", "bundled"])
    r.add_argument("--run", help="a named later run (its own folder, e.g. fix1); every frame of a run is drawn once")
    c = sub.add_parser("compare")
    c.add_argument("--threejs-run", help="compare Blender with this named Three.js run")
    k = sub.add_parser("calibrate")
    k.add_argument("--threejs-run", help="measure from this named Three.js run (no rendering)")
    a = ap.parse_args(argv)
    {"machine": cmd_machine, "bake": cmd_bake, "install": cmd_install, "export": cmd_export, "render": cmd_render,
     "compare": cmd_compare, "calibrate": cmd_calibrate}[a.cmd](a)


if __name__ == "__main__":
    main()
