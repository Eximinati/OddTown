"""Commercial safeguards for Three.js finals (Phase 3A). Pure Python: no Blender, no browser.

A Three.js final is allowed only when every check below passes. Each check reuses the system that already guards Blender
finals where one exists, and adds what is specific to the exported GLB path:

    before drawing (static_problems, scene_problems, asset_problems)
      1. original approved characters: each Style 02 record's status is "production-approved" (written only on the owner's
         words, like every approval) and provenance.check_actor clears the record and everything it depends on
      2. GLB and texture provenance: each export's provenance ids and the files Blender loaded while exporting are cleared
         in assets/manifest.json, its textures are embedded, its GLB bytes match its sidecar
      3. current source fingerprints: each export is the one glb_select chooses (today's sources, the bake's preset)
      4. renderer selection: the project's renderer is "threejs" and the profile is a final profile (balanced or high)
      5. no unauthorized missing features: the scene's missing list is empty and --allow-missing was not given
      6. brightness: the lighting preset has a calibration measured on the same picture path as this render
    after drawing (frame_problems)
      7. frame completeness and integrity: every frame of every segment exists at the right size and its bytes match the
         sha256 the capture wrote while drawing; the capture finished without errors on a real GPU
    after post (output_problems)
      8. audio, captions and encoding: ffprobe finds one H.264 video stream at the expected size, frame rate and duration,
         one audio stream, and the caption step's record
    and, by the existing final path (make_video.py final): approved narration and look (tools/oddtown.py final_gate),
    commercial voice and music clearance (provenance.preflight), 1080p render authorisation, the story bible gate.

Diagnostic previews are never certified: certify() refuses any mode but "commercial". The certificate
(<clip>/out.threejs_certificate.json) names every check; provenance.stamp's "publishable_assets" stays false for a Three.js
video without a certificate that matches out.mp4.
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
sys.path.insert(0, str(HERE))
import glb_assets  # noqa: E402
import glb_select  # noqa: E402
import provenance  # noqa: E402
import styles  # noqa: E402
import threejs_profiles  # noqa: E402

APPROVED_CHARACTER_STATUSES = ("production-approved",)
CERTIFICATE = "out.threejs_certificate.json"


def _plan(clip):
    p = Path(clip) / "plan.json"
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def character_problems(avatars, man=None, root=ROOT):
    """1. Original approved characters (status + provenance of the record and its dependencies)."""
    man = man or provenance.Manifest()
    out = []
    for avatar in sorted(set(avatars)):
        parsed = styles.parse(avatar)
        if not parsed or parsed[0] != "s02":
            out.append("character %s: only original Style 02 characters are drawn by Three.js" % avatar)
            continue
        path = Path(styles.record_path(avatar, str(root)))
        try:
            rec = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            out.append("character %s: no readable identity record" % avatar)
            continue
        if rec.get("status") not in APPROVED_CHARACTER_STATUSES:
            out.append("character %s is %r, not approved by the owner for production" % (avatar, rec.get("status")))
        why = provenance.check_actor(man, avatar)
        if why:
            out.append(why)
    return out


def static_problems(clip, root=ROOT):
    """What can be checked from plan.json before anything is baked (renderer_choice.backend calls this for a final)."""
    from renderer_choice import project_renderer
    out = []
    renderer, _ = project_renderer(clip)
    if renderer != "threejs":
        out.append("the project's renderer is %r, not threejs" % renderer)
    cast = (_plan(clip).get("cast") or {}).values()
    if not cast:
        out.append("plan.json names no cast, so the characters cannot be checked")
    out += character_problems(cast, root=root)
    return out


def asset_problems(scene_assets, man=None, root=ROOT):
    """2 + 3. scene_assets: {asset_id: (glb, sidecar)} as the scene was built."""
    man = man or provenance.Manifest()
    out = []
    for asset_id, (glb, side) in sorted(scene_assets.items()):
        g = Path(root) / glb
        side_path = g.with_name(g.name[:-len(".glb")] + ".asset.json")
        _, why = glb_select.judge(asset_id, side_path, side.get("params") or {}, root)
        out += ["%s: %s" % (asset_id, w) for w in why]
        for pid in side.get("provenance") or []:
            e = man.by_id.get(pid)
            if e is None or not man.usable(e) or provenance._blocking(e):
                out.append("%s: provenance %s is %s" % (asset_id, pid, e.get("commercial_usage_status") if e else
                                                        "not in the manifest"))
        if glb_assets.ASSETS.get(asset_id, {}).get("kind") in ("character", "set") and not side.get("provenance"):
            out.append("%s: the sidecar lists no provenance ids" % asset_id)
        for f in side.get("loaded_files") or []:
            why = provenance.check_path(man, Path(root) / f) if not os.path.isabs(f) else \
                "%s was loaded from outside the project" % f
            if why:
                out.append("%s: %s" % (asset_id, why))
    return out


def scene_problems(scene, allow_missing=False, man=None, root=ROOT):
    """4 + 5 + 6 and the files the player loads besides the GLBs (face pictures, the chalk font)."""
    man = man or provenance.Manifest()
    out = []
    prof = (scene.get("render") or {}).get("name")
    if prof not in threejs_profiles.FINAL_PROFILES:
        out.append("profile %r is not a final profile (%s)" % (prof, ", ".join(threejs_profiles.FINAL_PROFILES)))
    if allow_missing:
        out.append("--allow-missing is a diagnostic acceptance: a final draws everything the story asks for")
    for m in scene.get("missing") or []:
        out.append("missing feature: %s" % m)
    cal = (scene.get("set") or {}).get("calibration")
    if not cal:
        out.append("lighting preset %r has no measured brightness calibration" % (scene.get("set") or {}).get("lighting"))
    elif not cal.get("pipeline_match"):
        out.append("lighting preset %r was calibrated on the %r picture path, not this render's"
                   % ((scene.get("set") or {}).get("lighting"), cal.get("pipeline")))
    elif not cal.get("model_match"):
        out.append("lighting preset %r was calibrated under an older three.js lighting model; measure it again"
                   % (scene.get("set") or {}).get("lighting"))
    for ref in scene.get("textures") or []:
        face = Path(root) / ref
        why = provenance.check_path(man, face) or provenance.check_generated_face(str(face))
        if why:
            out.append("face picture: %s" % why)
    if scene.get("chalk"):
        font = scene.get("chalk_font") or "assets/fonts/Montserrat-800.ttf"
        if not font.startswith("assets/fonts/"):
            out.append("chalk font: %s is not a cleared font in assets/fonts" % font)
        else:
            why = provenance.check_path(man, Path(root) / font)
            if why:
                out.append("chalk font: %s" % why)
    return out


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def frame_problems(seg_dir, first, last, size):
    """7. seg_dir: clip/segs/<i>. Uses render_record.json written by threejs_render.draw."""
    seg_dir = Path(seg_dir)
    try:
        rec = json.loads((seg_dir / "render_record.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ["%s: no three.js render record" % seg_dir.name]
    out = []
    if rec.get("renderer") != "threejs":
        out.append("%s: drawn by %r" % (seg_dir.name, rec.get("renderer")))
    if rec.get("production_mode") != "commercial":
        out.append("%s: drawn in %r mode, not commercial" % (seg_dir.name, rec.get("production_mode")))
    if rec.get("allow_missing") or rec.get("missing"):
        out.append("%s: drawn with features missing" % seg_dir.name)
    if rec.get("software"):
        out.append("%s: drawn by a software renderer (%s), not the GPU" % (seg_dir.name, rec.get("gpu")))
    if rec.get("errors"):
        out.append("%s: the capture reported errors" % seg_dir.name)
    want = rec.get("frame_sha256") or {}
    for n in range(first, last + 1):
        name = "%04d.png" % n
        f = seg_dir / "frames" / name
        if not f.is_file():
            out.append("%s: frame %s is missing" % (seg_dir.name, name))
            continue
        import segcache
        if segcache.png_size(f) != tuple(size):
            out.append("%s: frame %s is not a complete %dx%d PNG" % (seg_dir.name, name, size[0], size[1]))
        elif want.get(name) != sha256(f):
            out.append("%s: frame %s differs from the one the capture wrote" % (seg_dir.name, name))
        if len(out) > 8:
            break
    return out


def probe(path):
    ff = shutil.which("ffprobe")
    if not ff:
        raise RuntimeError("ffprobe is not installed (it comes with FFmpeg)")
    r = subprocess.run([ff, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
                       capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError("ffprobe could not read %s: %s" % (path, r.stderr.strip()[:200]))
    return json.loads(r.stdout)


def output_problems(clip, size, fps, duration, info=None):
    """8. The encoded video: one H.264 stream at size and fps, one audio stream, the right length, captions drawn."""
    clip = Path(clip)
    out = clip / "out.mp4"
    if not out.is_file():
        return ["there is no out.mp4"]
    try:
        info = info or probe(out)
    except RuntimeError as e:
        return [str(e)]
    v = [s for s in info.get("streams", []) if s.get("codec_type") == "video"]
    a = [s for s in info.get("streams", []) if s.get("codec_type") == "audio"]
    P = []
    if len(v) != 1:
        P.append("out.mp4 has %d video streams" % len(v))
    else:
        s = v[0]
        if s.get("codec_name") != "h264":
            P.append("video codec is %s, expected h264" % s.get("codec_name"))
        if (s.get("width"), s.get("height")) != tuple(size):
            P.append("video is %sx%s, expected %dx%d" % (s.get("width"), s.get("height"), size[0], size[1]))
        num, _, den = str(s.get("avg_frame_rate", "0/1")).partition("/")
        rate = float(num) / float(den or 1) if float(den or 1) else 0.0
        if abs(rate - fps) > 0.01:
            P.append("video runs at %.3f fps, expected %s" % (rate, fps))
        if s.get("pix_fmt") not in ("yuv420p", None):
            P.append("pixel format %s will not play everywhere (yuv420p expected)" % s.get("pix_fmt"))
    if len(a) != 1:
        P.append("out.mp4 has %d audio streams, expected 1" % len(a))
    length = float((info.get("format") or {}).get("duration") or 0)
    if abs(length - float(duration)) > max(0.15, 2.0 / fps):
        P.append("out.mp4 lasts %.2f s, the narration %.2f s" % (length, float(duration)))
    if not (clip / ".post-cache" / "captions.json").is_file():
        P.append("the caption step has no record, so captions were not verified")
    return P


def certify(clip, mode, checks):
    """checks: {name: [problems]}. Writes the certificate only when every list is empty and mode is commercial."""
    clip = Path(clip)
    bad = {k: v for k, v in checks.items() if v}
    if mode != "commercial":
        bad["mode"] = ["%s output: diagnostic previews are never certified for production" % mode]
    cert = clip / CERTIFICATE
    if bad:
        cert.unlink(missing_ok=True)
        return dict(certified=False, problems=bad)
    rec = dict(certified=True, renderer="threejs", checks=sorted(checks), out_sha256=sha256(clip / "out.mp4"),
               note="Production checks only. Publishing still needs the owner's explicit approval.")
    cert.write_text(json.dumps(rec, indent=1), encoding="utf-8")
    return rec


def certified(clip):
    """True only for a certificate that matches the out.mp4 in the clip now."""
    clip = Path(clip)
    try:
        rec = json.loads((clip / CERTIFICATE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return bool(rec.get("certified")) and (clip / "out.mp4").is_file() and rec.get("out_sha256") == sha256(clip / "out.mp4")
