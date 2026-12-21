"""Draw one baked segment with the three.js renderer: Bake v2 -> scene data (Python) -> PNG frames (headless browser).

Called by bounce/run.py for segments of a project whose renderer is "threejs" (make_video.py preview); the frames land in
the same place and names as Blender's, so the cache, captions, sheet and FFmpeg steps are the existing ones.

    python bounce/tools/threejs_render.py <bake.json> <frames dir> [--res 540x960] [--frames a-b] [--allow-missing]
                                          [--report report.json] [--browser auto|chrome|msedge|bundled]
                                          [--quality preview|fast|balanced|high] [--effects bloom=off,dof=on]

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
import bake_v2  # noqa: E402
import glb_assets  # noqa: E402
import glb_select  # noqa: E402
import threejs_profiles  # noqa: E402
import threejs_scene  # noqa: E402

SCENE_VERSION = 5                    # threejs_scene.build(...)["version"]; a test keeps the two equal

CODE = ["renderers/threejs/player.html", "renderers/threejs/player.js", "renderers/threejs/capture.mjs",
        "renderers/threejs/package-lock.json", "bounce/core/threejs_scene.py", "bounce/core/bake_v2.py",
        "bounce/core/glb_assets.py", "bounce/core/glb_select.py", "bounce/core/blender_look.py",
        "bounce/core/threejs_fx.py", "bounce/core/threejs_profiles.py", "bounce/tools/threejs_render.py",
        "bounce/render/sets.py", "bounce/render/lighting_presets.py"]       # the last two: the look tables blender_look reads
QUALITIES = tuple(sorted(threejs_profiles.PROFILES))
BROWSERS = ("auto", "chrome", "msedge", "bundled")


def bake_assets(data, root=ROOT):
    """-> {asset_id: sidecar digest} of the exact exports this bake would be drawn with (glb_select), or
    {asset_id: "unresolved: <why>"} so the key still exists and the draw step stops with that reason."""
    v2 = data if "schema" in data else bake_v2.from_v1(data, root)
    lighting = v2["scene"].get("lighting")
    wanted = sorted({c["asset_ref"] for c in v2["characters"].values()} | {"set:%s" % v2["scene"]["set"]} |
                    {"prop:%s" % p["prop"] for p in v2["props"] if p.get("kind") == "lib"
                     and "prop:%s" % p.get("prop") in glb_assets.ASSETS})
    out = {}
    for asset_id in wanted:
        if asset_id not in glb_assets.ASSETS:
            out[asset_id] = "unresolved: not an exportable asset"
            continue
        try:
            params = glb_select.expected_params(glb_assets.ASSETS[asset_id]["kind"], lighting)
            out[asset_id] = glb_select.sidecar_digest(*glb_select.select(asset_id, params, root))
        except glb_assets.AssetError as e:
            out[asset_id] = "unresolved: %s" % e
    return out


def build_id(bake=None, quality="preview", browser="auto", root=ROOT, effects=None):
    """Part of a three.js segment's cache key: the renderer code, the brightness calibrations, the renderer configuration
    (quality level, browser choice, scene format) and, for a bake, the whole sidecar and GLB hash of each export that bake
    is drawn with (so another lighting preset's lights, a re-export or an edited sidecar never reuse old frames)."""
    if quality not in QUALITIES or browser not in BROWSERS:
        raise ValueError("three.js quality must be %s and browser %s" % ("|".join(QUALITIES), "|".join(BROWSERS)))
    h = hashlib.sha256()
    for rel in CODE:
        p = Path(root) / rel
        h.update(rel.encode() + b"\0" + (glb_assets.sha256_bytes(p).encode() if p.is_file() else b"missing"))
    for cal in sorted((Path(root) / "renderers" / "threejs" / "calibration").glob("*.json")):
        h.update(cal.name.encode() + b"\0" + glb_assets.sha256_bytes(cal).encode())
    profile = threejs_profiles.resolve(quality, effects)
    import provenance
    font = threejs_scene.chalk_font(root)                     # the chalk font Blender would use on this machine and mode
    h.update(json.dumps(dict(profile=profile, browser=browser, scene=[threejs_scene.SCHEMA, SCENE_VERSION],
                             chalk_font=font, mode=provenance.mode_from_env()), sort_keys=True).encode())
    if bake is not None:
        data = json.loads(bake) if isinstance(bake, (bytes, str)) else bake
        h.update(json.dumps(bake_assets(data, root), sort_keys=True).encode())
    return h.hexdigest()[:20]


def node_exe():
    for cand in (os.environ.get("ODDTOWN_NODE"), str(RENDERER / ".node" / "node.exe"), str(RENDERER / ".node" / "bin" / "node"),
                 shutil.which("node")):
        if cand and Path(cand).is_file():
            return cand
    raise RuntimeError("Node is not installed for the three.js renderer: see docs/THREEJS_RENDERER.md (setup)")


def draw(bake, folder, res, first=1, last=None, allow_missing=False, report=None, browser="auto", quality="preview",
         expect_build=None, effects=None, look=None, blur=0.0):
    """expect_build: the segment's cache-key build id (bounce/run.py); the draw stops if the code, the calibrations or the
    exports it would use changed after the key was made, so frames are never filed under a key they were not drawn with."""
    bake, folder = Path(bake), Path(folder)
    data = json.loads(bake.read_bytes())
    if expect_build is not None and build_id(data, quality, browser, effects=effects) != expect_build:
        raise RuntimeError("three.js inputs changed since this segment's cache key was made (renderer code, calibration or "
                           "GLB exports). Rerun the story render.")
    if not (RENDERER / "node_modules" / "three").is_dir() or not (RENDERER / "node_modules" / "playwright-core").is_dir():
        raise RuntimeError("the three.js renderer's packages are not installed: run  npm ci  in renderers/threejs")
    try:
        scene = threejs_scene.build(data, res, ROOT, allow_missing=allow_missing,
                                    profile=threejs_profiles.resolve(quality, effects), look_override=look, blur=blur)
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
    write_record(folder.parent / "render_record.json", scene, Path(report or work / "capture_report.json"), allow_missing,
                 res)
    return scene


def write_record(path, scene, report_file, allow_missing, res):
    """The segment's evidence (bounce/run.py moves it next to the frames): which renderer, profile, exports, browser and
    GPU drew it, in which mode, and the sha256 of every PNG as the capture wrote it. Draws of several frame ranges add
    their frames to one record; a draw with other settings starts a new one."""
    rep = json.loads(report_file.read_text(encoding="utf-8")) if report_file.is_file() else {}
    gl = rep.get("gl") or {}
    head = dict(renderer="threejs", profile=scene.get("render"), assets=scene.get("assets"), missing=scene.get("missing"),
                allow_missing=bool(allow_missing), calibration=(scene.get("set") or {}).get("calibration"),
                production_mode=os.environ.get("ODDTOWN_MODE", "diagnostic"),
                resolution=[int(v) for v in str(res).lower().split("x")], fps=scene.get("fps"))
    old = {}
    if path.is_file():
        try:
            old = json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            old = {}
    frames = dict(old.get("frame_sha256") or {}) if all(old.get(k) == v for k, v in head.items()) else {}
    for f in rep.get("frames") or []:
        frames["%04d.png" % f["n"]] = f.get("sha256")
    rec = dict(head, frame_sha256=dict(sorted(frames.items())), browser=rep.get("browser"), gpu=gl.get("renderer"),
               software=bool(gl.get("software")), errors=list(rep.get("errors") or []) + list(old.get("errors") or []))
    path.write_text(json.dumps(rec, indent=1), encoding="utf-8")
    return rec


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
    ap.add_argument("--quality", default="preview", choices=list(QUALITIES))
    ap.add_argument("--effects", help="switch effects on or off for this render: bloom=off,dof=on (grade, bloom, dof)")
    a = ap.parse_args(argv)
    first, last = (int(v) for v in a.range.split("-")) if a.range else (1, None)
    try:
        draw(a.bake, a.frames, a.res, first, last, a.allow_missing, a.report, a.browser, a.quality,
             effects=threejs_profiles.parse_overrides(a.effects))
    except (RuntimeError, threejs_profiles.ProfileError) as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
