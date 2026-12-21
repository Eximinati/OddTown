"""Bob evaluation runner: times, memory, GLB checks and the comparison table. Plain Python 3, no extra packages.

Experiment only (docs/bob_eval/BOB_FEASIBILITY.md); nothing in the engine imports it. Steps (each writes JSON to --out):

    python3 tools/bob_eval/run_benchmark.py bob     --bob ~/.local/bin/bob-1.0.2 --out OUT      (Linux or WSL: Bob is Linux-only)
    python  tools/bob_eval/run_benchmark.py blender --blender "C:/.../blender.exe" --out OUT    (Windows or Linux)
    python  tools/bob_eval/run_benchmark.py render  --blender "C:/.../blender.exe" --out OUT [--engine EEVEE] [--copies 12]
    python  tools/bob_eval/run_benchmark.py analyze --out OUT                                   (GLB checks, tokens)
    python  tools/bob_eval/run_benchmark.py table   --out OUT                                   (prints the Markdown table)

Cold = a new process for one asset (start-up, build, GLB written). Warm = the modelling step again inside a process that is
already running (Bob: its own elapsed_ms over a batch run of all three scripts; Blender: builds 2..N of blender_assets.py).
Peak memory is the whole process's peak resident set (Linux: wait4; Windows: PeakWorkingSetSize).
"""
import argparse
import hashlib
import json
import os
import statistics
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ASSETS = ("townhouse", "hourglass", "park_set")
OUT = "."
BOB_SHA256 = "052839be3beac0a58e55f1e5ab971eaac10d49d6c1c9f2dffc4448f7409ce711"   # Bob 1.0.2, commit cdb2613


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run(cmd, cwd=None):
    """-> (seconds, peak resident MB, stdout). Peak memory of this one child process."""
    t0 = time.perf_counter()
    p = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if os.name == "nt":
        out = p.communicate()[0]
        dt = time.perf_counter() - t0
        peak = _win_peak(p)
    else:
        out = p.stdout.read()                          # read to the end first, so a full pipe cannot block the child
        _, status, ru = os.wait4(p.pid, 0)
        dt = time.perf_counter() - t0
        p.returncode = os.waitstatus_to_exitcode(status)
        peak = ru.ru_maxrss / 1024.0
    if p.returncode != 0:
        raise SystemExit("failed (%s): %s\n%s" % (p.returncode, " ".join(map(str, cmd)), out.decode("utf-8", "replace")[-3000:]))
    return dt, round(peak, 1), out.decode("utf-8", "replace")


def _win_peak(p):
    import ctypes
    from ctypes import wintypes

    class PMC(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t), ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPagedPoolUsage", ctypes.c_size_t), ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t),
                    ("PeakPagefileUsage", ctypes.c_size_t)]
    c = PMC()
    c.cb = ctypes.sizeof(PMC)
    ctypes.windll.psapi.GetProcessMemoryInfo(wintypes.HANDLE(int(p._handle)), ctypes.byref(c), c.cb)
    return c.PeakWorkingSetSize / 1048576.0


def save(out, name, data):
    Path(out).mkdir(parents=True, exist_ok=True)
    (Path(out) / name).write_text(json.dumps(data, indent=1), encoding="utf-8")
    print("wrote", Path(out) / name)


# ------------------------------------------------------------------ steps

def step_bob(a):
    bob = str(Path(a.bob).expanduser())
    got = sha256(bob)
    if got != BOB_SHA256:
        raise SystemExit("Bob binary checksum %s is not the reviewed 1.0.2 build %s: not running it" % (got, BOB_SHA256))
    out = Path(a.out) / "bob"
    out.mkdir(parents=True, exist_ok=True)
    res = dict(binary_sha256=got, version=run([bob, "version"])[2].strip(), machine=_machine(), assets={})
    (out / "spec.txt").write_text(run([bob, "spec"])[2], encoding="utf-8")      # what an agent reads first (token count)
    for name in ASSETS:
        script = HERE / "bob" / ("%s.pipe" % name)
        runs, hashes = [], set()
        for i in range(a.repeat):
            glb = out / ("%s.glb" % name)
            dt, peak, text = run([bob, "eval", "--json", "--full", "--scene", "--out", str(glb), str(script)])
            j = json.loads(text.strip().splitlines()[-1])
            runs.append(dict(wall_s=round(dt, 4), peak_mb=peak, model_ms=j.get("elapsed_ms")))
            hashes.add(sha256(glb))
        parts = j["parts"]
        res["assets"][name] = dict(
            runs=runs, glb_bytes=glb.stat().st_size, deterministic=len(hashes) == 1,
            parts=len(parts), watertight=sum(1 for p in parts.values() if p.get("watertight")),
            warnings=j.get("warnings", []))
    # warm: all three in one process (batch), repeated
    batch = []
    for i in range(a.repeat):
        dt, peak, text = run([bob, "eval", "--json", "--scene", "--out-dir", _mk(out / "batch")]
                             + [str(HERE / "bob" / ("%s.pipe" % n)) for n in ASSETS])
        lines = [json.loads(x) for x in text.strip().splitlines() if x.startswith("{")]
        batch.append(dict(wall_s=round(dt, 4), peak_mb=peak, model_ms=[x.get("elapsed_ms") for x in lines]))
    res["batch_all_three"] = batch
    # Bob's own path tracer on the same scripts (its built-in camera, lights and sky), for the picture and its time
    for name in ASSETS:
        dt, peak, _ = run([bob, "eval", "--render", str(out / ("%s_bob_render.png" % name)), "--spp", str(a.spp),
                           str(HERE / "bob" / ("%s.pipe" % name))])
        res["assets"][name]["bob_render"] = dict(wall_s=round(dt, 2), peak_mb=peak, spp=a.spp)
    save(a.out, "bob.json", res)


def _mk(p):
    Path(p).mkdir(parents=True, exist_ok=True)
    return str(p)


def step_blender(a):
    out = Path(a.out) / "blender"
    out.mkdir(parents=True, exist_ok=True)
    res = dict(machine=_machine(), assets={})
    script = str(HERE / "blender_assets.py")
    for name in ASSETS:
        cold = []
        for i in range(a.repeat):        # cold: one fresh Blender per asset, one build, one export
            dt, peak, text = run([a.blender, "-b", "--factory-startup", "--python", script, "--", "--out", str(out),
                                  "--assets", name, "--repeat", "1"])
            cold.append(dict(wall_s=round(dt, 3), peak_mb=peak))
        dt, peak, text = run([a.blender, "-b", "--factory-startup", "--python", script, "--", "--out", str(out),
                              "--assets", name, "--repeat", str(max(a.repeat, 3))])
        line = [x for x in text.splitlines() if x.startswith("BLENDER_REPORT ")][-1]
        rep = json.loads(line[len("BLENDER_REPORT "):])
        info = rep["assets"][name]
        res["blender"] = rep["blender"]
        hashes = {sha256(out / ("%s.glb" % name))}
        dt2, _, _ = run([a.blender, "-b", "--factory-startup", "--python", script, "--", "--out", str(out), "--assets", name, "--repeat", "1"])
        hashes.add(sha256(out / ("%s.glb" % name)))
        res["assets"][name] = dict(cold=cold, in_process=info["runs"], stats=info["stats"], glb_bytes=info["glb_bytes"],
                                   deterministic=len(hashes) == 1, warm_process_peak_mb=peak)
    save(a.out, "blender.json", res)


def step_render(a):
    res = dict(machine=_machine(), engine=a.engine, samples=a.samples, runs=[])
    script = str(HERE / "render_compare.py")
    pics = Path(a.out) / "renders"
    pics.mkdir(parents=True, exist_ok=True)
    for name in ASSETS:
        for src in ("bob", "blender"):
            glb = Path(a.out) / src / ("%s.glb" % name)
            for copies in sorted({1, a.copies}):
                png = pics / ("%s_%s_x%d.png" % (name, src, copies))
                dt, peak, text = run([a.blender, "-b", "--factory-startup", "--python", script, "--", "--glb", str(glb), "--asset", name,
                                      "--png", str(png), "--engine", a.engine, "--samples", str(a.samples), "--copies", str(copies)])
                line = [x for x in text.splitlines() if x.startswith("RENDER_REPORT ")][-1]
                rep = json.loads(line[len("RENDER_REPORT "):])
                rep.update(source=src, process_wall_s=round(dt, 2), process_peak_mb=peak, png=str(png))
                res["runs"].append(rep)
                print(name, src, copies, rep["render_s"], "s", peak, "MB")
    save(a.out, "render_%s.json" % a.engine.lower(), res)


def step_analyze(a):
    global OUT
    OUT = a.out
    sys.path.insert(0, str(ROOT / "bounce" / "core"))
    import glb_assets as G
    res = {}
    for src in ("bob", "blender"):
        for name in ASSETS:
            p = Path(a.out) / src / ("%s.glb" % name)
            if not p.exists():
                continue
            gltf, binary = G.read_glb(p)
            s = G.summarize(gltf, binary)
            mats = []
            for m in gltf.get("materials", []):
                pbr = m.get("pbrMetallicRoughness", {})
                mats.append(dict(name=m.get("name"), metallic=pbr.get("metallicFactor", 1.0), roughness=pbr.get("roughnessFactor", 1.0),
                                 emissive=m.get("emissiveFactor"), extensions=sorted(m.get("extensions", {})),
                                 texture=("baseColorTexture" in pbr), shader_extras=sorted((m.get("extras") or {}).keys())))
            roots = gltf["scenes"][gltf.get("scene", 0)]["nodes"]
            nodes = gltf.get("nodes", [])
            acc = gltf.get("accessors", [])
            verts = sum(acc[p_["attributes"]["POSITION"]]["count"] for me in gltf.get("meshes", []) for p_ in me["primitives"])
            res["%s/%s" % (src, name)] = dict(
                bytes=p.stat().st_size, triangles=s["triangles"], vertices=verts, nodes=len(nodes), meshes=len(gltf.get("meshes", [])),
                mesh_nodes=sum(1 for n in nodes if "mesh" in n), materials=mats, images=len(s["images"]),
                bounds_yup=s["bounds"], extensions=s["extensions"], has_uv=any("TEXCOORD_0" in p_["attributes"]
                                                                              for me in gltf.get("meshes", []) for p_ in me["primitives"]),
                root_nodes=[dict(name=nodes[r].get("name"), translation=nodes[r].get("translation", [0, 0, 0]),
                                 children=len(nodes[r].get("children", []))) for r in roots],
                index_types=sorted({acc[p_["indices"]]["componentType"] for me in gltf.get("meshes", []) for p_ in me["primitives"]
                                    if "indices" in p_}))
    res["tokens"] = token_counts()
    save(a.out, "analyze.json", res)


def token_counts():
    """Script and instruction sizes. Tokens are an estimate (bytes / 3.6, close to Claude's rate on code); exact counts
    need the model's own tokenizer. Instructions = what an agent must read before it can write the script."""
    def size(paths):
        b = sum(Path(p).stat().st_size for p in paths if Path(p).exists())
        return dict(bytes=b, est_tokens=round(b / 3.6))
    out = {}
    for name in ASSETS:
        out["bob_script/" + name] = size([HERE / "bob" / ("%s.pipe" % name)])
    src = (HERE / "blender_assets.py").read_text(encoding="utf-8")
    for name in ASSETS:
        start = src.index("def %s(" % name)
        end = src.find("\n# ----", start)
        b = len(src[start:end].encode("utf-8"))
        out["blender_script/" + name] = dict(bytes=b, est_tokens=round(b / 3.6))
    spec = Path(OUT) / "bob" / "spec.txt"
    if spec.exists():
        out["bob_instructions(spec core)"] = size([spec])
    out["oddtown_instructions(kits read to write props)"] = size([ROOT / "blender" / "set_kit.py", ROOT / "blender" / "hero_kit.py",
                                                                ROOT / "bounce" / "render" / "proplib.py"])
    return out


def _machine():
    import platform
    return dict(system=platform.system(), release=platform.release(), machine=platform.machine(), cpu=platform.processor(),
                cpus=os.cpu_count(), python=platform.python_version())


def step_table(a):
    o = Path(a.out)
    bob = json.loads((o / "bob.json").read_text())
    bl = json.loads((o / "blender.json").read_text())
    an = json.loads((o / "analyze.json").read_text()) if (o / "analyze.json").exists() else {}
    rend = {}
    for f in o.glob("render_*.json"):
        r = json.loads(f.read_text())
        for x in r["runs"]:
            rend[(r["engine"], x["asset"], x["source"], x["copies"])] = x
    med = lambda xs: round(statistics.median(xs), 3)  # noqa: E731
    print("| asset | measure | Bob | OddTown kits (Blender) |")
    print("|---|---|---|---|")
    for name in ASSETS:
        b, k = bob["assets"][name], bl["assets"][name]
        print("| %s | cold: new process, build, GLB (s) | %s | %s |" % (name, med([r["wall_s"] for r in b["runs"]]), med([r["wall_s"] for r in k["cold"]])))
        print("| | warm: modelling only (ms) | %s | %s |" % (med([r["model_ms"] for r in b["runs"]]), med([r["build_ms"] for r in k["in_process"][1:]])))
        print("| | warm: GLB export (ms) | in the above | %s |" % med([r["export_ms"] for r in k["in_process"][1:]]))
        print("| | peak RAM, cold run (MB) | %s | %s |" % (max(r["peak_mb"] for r in b["runs"]), max(r["peak_mb"] for r in k["cold"])))
        ab, ak = an.get("bob/" + name, {}), an.get("blender/" + name, {})
        print("| | triangles / vertices | %s / %s | %s / %s |" % (ab.get("triangles"), ab.get("vertices"), ak.get("triangles"), ak.get("vertices")))
        print("| | mesh nodes / materials | %s / %s | %s / %s |" % (ab.get("mesh_nodes"), len(ab.get("materials", [])), ak.get("mesh_nodes"), len(ak.get("materials", []))))
        print("| | GLB size (KB) | %s | %s |" % (round(b["glb_bytes"] / 1024), round(k["glb_bytes"] / 1024)))
        for (eng, asset, src, copies), x in sorted(rend.items()):
            if asset == name and src == "bob":
                y = rend.get((eng, asset, "blender", copies), {})
                print("| | %s render, %d cop%s (s / peak MB) | %s / %s | %s / %s |" % (eng.split("_")[-1].lower(), copies, "y" if copies == 1 else "ies",
                                                                               x["render_s"], x["process_peak_mb"], y.get("render_s"), y.get("process_peak_mb")))
    t = an.get("tokens", {})
    for name in ASSETS:
        print("| %s | script size (bytes / est. tokens) | %s / %s | %s / %s |" % (
            name, t.get("bob_script/" + name, {}).get("bytes"), t.get("bob_script/" + name, {}).get("est_tokens"),
            t.get("blender_script/" + name, {}).get("bytes"), t.get("blender_script/" + name, {}).get("est_tokens")))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=("bob", "blender", "render", "analyze", "table"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--bob", default="~/.local/bin/bob-1.0.2")
    ap.add_argument("--blender", default="blender")
    ap.add_argument("--repeat", type=int, default=5)
    ap.add_argument("--spp", type=int, default=32)
    ap.add_argument("--engine", default="EEVEE", choices=("EEVEE", "CYCLES"))
    ap.add_argument("--samples", type=int, default=32)
    ap.add_argument("--copies", type=int, default=12)
    a = ap.parse_args()
    dict(bob=step_bob, blender=step_blender, render=step_render, analyze=step_analyze, table=step_table)[a.step](a)


if __name__ == "__main__":
    main()
