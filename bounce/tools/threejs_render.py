"""Draw one baked segment with the three.js renderer: Bake v2 -> scene data (Python) -> PNG frames (headless browser).

Called by bounce/run.py for segments of a project whose renderer is "threejs" (make_video.py preview); the frames land in
the same place and names as Blender's, so the cache, captions, sheet and FFmpeg steps are the existing ones.

    python bounce/tools/threejs_render.py <bake.json> <frames dir> [--res 540x960] [--frames a-b] [--allow-missing]
                                          [--report report.json] [--browser auto|chrome|msedge|bundled]

Node and the browser come from renderers/threejs (npm ci there; nothing global). ODDTOWN_NODE may name node.exe.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RENDERER = ROOT / "renderers" / "threejs"
sys.path.insert(0, str(ROOT / "bounce" / "core"))
import glb_assets  # noqa: E402
import threejs_scene  # noqa: E402

CODE = ["renderers/threejs/player.html", "renderers/threejs/player.js", "renderers/threejs/capture.mjs",
        "renderers/threejs/package-lock.json", "bounce/core/threejs_scene.py", "bounce/core/bake_v2.py",
        "bounce/core/glb_assets.py", "bounce/tools/threejs_render.py"]


def build_id():
    """Part of a three.js segment's cache key: the renderer code and the GLB exports it would use."""
    h = hashlib.sha256()
    for rel in CODE:
        p = ROOT / rel
        h.update(rel.encode() + b"\0" + (glb_assets.sha256_bytes(p).encode() if p.is_file() else b"missing"))
    for cal in sorted((ROOT / "renderers" / "threejs" / "calibration").glob("*.json")):
        h.update(cal.name.encode() + b"\0" + glb_assets.sha256_bytes(cal).encode())
    for asset_id in sorted(glb_assets.ASSETS):
        found = glb_assets.latest(asset_id, ROOT)
        h.update(asset_id.encode() + b"\0" + (found[1].get("glb_sha256", "").encode() if found else b"none"))
    return h.hexdigest()[:20]


def node_exe():
    for cand in (os.environ.get("ODDTOWN_NODE"), str(RENDERER / ".node" / "node.exe"), str(RENDERER / ".node" / "bin" / "node"),
                 shutil.which("node")):
        if cand and Path(cand).is_file():
            return cand
    raise RuntimeError("Node is not installed for the three.js renderer: see docs/THREEJS_RENDERER.md (setup)")


def draw(bake, folder, res, first=1, last=None, allow_missing=False, report=None, browser="auto", quality="preview"):
    bake, folder = Path(bake), Path(folder)
    if not (RENDERER / "node_modules" / "three").is_dir() or not (RENDERER / "node_modules" / "playwright-core").is_dir():
        raise RuntimeError("the three.js renderer's packages are not installed: run  npm ci  in renderers/threejs")
    data = json.loads(bake.read_bytes())
    try:
        scene = threejs_scene.build(data, res, ROOT, allow_missing=allow_missing)
    except (threejs_scene.SceneError, glb_assets.AssetError) as e:
        raise RuntimeError("three.js: %s" % e) from None
    work = folder.parent / "threejs"
    work.mkdir(parents=True, exist_ok=True)
    try:
        work.resolve().relative_to(ROOT.resolve())
    except ValueError:
        raise RuntimeError("three.js renders must be written inside the repository (the page can only read files there)")
    scene_file = work / "scene.json"
    scene_file.write_text(json.dumps(scene, separators=(",", ":")), encoding="utf-8", newline="\n")
    for m in scene["missing"]:
        print("three.js preview is missing:", m, flush=True)
    cmd = [node_exe(), str(RENDERER / "capture.mjs"), "--scene", str(scene_file), "--out", str(folder),
           "--first", str(first), "--last", str(last or scene["frame_count"]), "--quality", quality,
           "--report", str(report or work / "capture_report.json"), "--browser", browser]
    result = subprocess.run(cmd, cwd=str(ROOT))
    if result.returncode:
        raise RuntimeError("three.js render failed (report: %s). Partial frames kept; rerun to resume." % (report or work / "capture_report.json"))
    return scene


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("bake")
    ap.add_argument("frames")
    ap.add_argument("--res", default="540x960")
    ap.add_argument("--frames", dest="range")
    ap.add_argument("--allow-missing", action="store_true")
    ap.add_argument("--report")
    ap.add_argument("--browser", default="auto", choices=["auto", "chrome", "msedge", "bundled"])
    ap.add_argument("--quality", default="preview", choices=["preview", "fast"])
    a = ap.parse_args(argv)
    first, last = (int(v) for v in a.range.split("-")) if a.range else (1, None)
    try:
        draw(a.bake, a.frames, a.res, first, last, a.allow_missing, a.report, a.browser, a.quality)
    except RuntimeError as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
