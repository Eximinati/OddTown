"""Phase 3A: the three.js player and capture run for real in a headless browser (software WebGL is fine) on a tiny
synthetic scene, for every render profile, so a post-processing error is caught in CI before the owner's PC.

Skips when renderers/threejs/node_modules (npm ci) or an installed Chrome/Edge is missing; CI installs the packages and
GitHub's runners have Chrome. Nothing here needs Blender or a GPU.
"""
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bounce" / "core"))
sys.path.insert(0, str(ROOT))
import blender_look  # noqa: E402
import threejs_fx  # noqa: E402
import threejs_profiles  # noqa: E402
import threejs_scene  # noqa: E402
from tests.test_threejs_phase2 import write_glb  # noqa: E402

RENDERER = ROOT / "renderers" / "threejs"
CHROME = [Path(p) for p in ("/opt/google/chrome/chrome", "/usr/bin/google-chrome",
                            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe")]
EDGE = [Path(p) for p in (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                          r"C:\Program Files\Microsoft\Edge\Application\msedge.exe", "/opt/microsoft/msedge/msedge")]


def node():
    for cand in (os.environ.get("ODDTOWN_NODE"), shutil.which("node"), "/opt/node22/bin/node"):
        if cand and Path(cand).is_file():
            return cand
    return None


def browser():
    if any(p.is_file() for p in CHROME):
        return "chrome"
    if any(p.is_file() for p in EDGE):
        return "msedge"
    return None


def tiny_scene(folder, profile_name, frames=3):
    """A set made of one lit triangle, a glow and motes, three frames; the scene format threejs_scene.build writes."""
    glb = folder / "tri.glb"
    write_glb(glb, ["root"])
    profile = threejs_profiles.resolve(profile_name)
    grade = blender_look.grade(blender_look.look("classroom", None, "emotional_closeup"))
    fx = [dict(kind="glow", t=0.0, dur=0.2, pos=[0.4, 0.0, 0.4], scale=0.5, id="g"),
          dict(kind="motes", t=0.0, dur=0.2, pos=[0.4, 0.0, 0.4], n=6, mode="burst", id="m")]
    magic = [p for e in fx for p in threejs_fx.tracks(e, 24, frames)]
    out = []
    for i in range(frames):
        f = dict(frame=i + 1, t=i / 24, cut=0, actors={}, hide=[],
                 camera=dict(position=[0.35, 0.35, 1.4 - 0.05 * i], quaternion=[0, 0, 0, 1], fov=60, shift=[0, 0],
                             view_offset=[0, 0]),
                 shadow=dict(center=[0.3, 0.3, 0], half=5.0, radius=2.0))
        if profile["dof"]:
            f["dof"] = [1.4, 6.0]
        out.append(f)
    render = dict(profile, shadow_map=profile["shadow"])
    scene = dict(schema=threejs_scene.SCHEMA, version=5, width=90, height=160, fps=24, frame_count=frames,
                 shadow_map=profile["shadow"], render=render,
                 grade=dict(grade, bloom=grade["bloom"] if profile["bloom"] else None, enabled=bool(profile["grade"])),
                 magic=magic, source={}, characters={}, textures=[], props=[], chalk=[], effects=[], effect_frames=[],
                 missing=[], assets={}, asset_files={},
                 set=dict(name="test", glb=glb.relative_to(ROOT).as_posix(), key="test", lighting="emotional_closeup",
                          lights=[dict(name="sun", type="sun", position=[0, 5, 2], direction=[-0.3, -1.0, -0.4],
                                       color=[1.0, 0.9, 0.8], energy=3.0, size=0, size_y=0, angle=0.06, shadow=True)],
                          world=dict(color=[0.9, 0.8, 0.7], strength=0.6, exposure=0.2), groups=[], exposure_scale=1.0,
                          calibration=None),
                 frames=out)
    path = folder / ("scene_%s.json" % profile_name)
    path.write_text(json.dumps(scene), encoding="utf-8")
    return path


@unittest.skipUnless((RENDERER / "node_modules" / "three").is_dir() and (RENDERER / "node_modules" / "playwright-core").is_dir(),
                     "renderers/threejs packages are not installed (npm ci)")
@unittest.skipUnless(node(), "node is not installed")
@unittest.skipUnless(browser(), "no installed Chrome or Edge")
class PlayerInABrowser(unittest.TestCase):
    def setUp(self):
        base = RENDERER / "out"
        base.mkdir(parents=True, exist_ok=True)
        self.dir = Path(tempfile.mkdtemp(prefix="_browser_test_", dir=base))
        self.addCleanup(shutil.rmtree, self.dir, True)

    def capture(self, profile):
        scene = tiny_scene(self.dir, profile)
        frames, report = self.dir / ("frames_" + profile), self.dir / ("report_%s.json" % profile)
        r = subprocess.run([node(), str(RENDERER / "capture.mjs"), "--scene", str(scene), "--out", str(frames),
                            "--first", "1", "--last", "3", "--quality", profile, "--report", str(report),
                            "--browser", browser(), "--max-minutes", "3", "--min-free-gb", "0.2"],
                           cwd=str(ROOT), capture_output=True, text=True, timeout=240)
        rep = json.loads(report.read_text(encoding="utf-8")) if report.is_file() else {}
        self.assertEqual(r.returncode, 0, "%s profile failed: %s\n%s\nerrors: %s" % (
            profile, r.stdout[-1500:], r.stderr[-1500:], rep.get("errors")))
        self.assertTrue(rep.get("ok"), rep.get("errors"))
        self.assertEqual(sorted(p.name for p in frames.glob("*.png")), ["0001.png", "0002.png", "0003.png"])
        self.assertTrue(all(f.get("sha256") for f in rep["frames"]))
        return rep

    def test_every_profile_draws_its_frames(self):
        for profile in ("preview", "fast", "balanced", "high"):
            with self.subTest(profile=profile):
                rep = self.capture(profile)
                want = threejs_profiles.resolve(profile)
                got = rep["scene"]["render"]
                self.assertEqual((got["bloom"], got["grade"], got["dof"]), (want["bloom"], want["grade"], want["dof"]))
                self.assertEqual(got["post"], profile != "preview")
                self.assertEqual(rep["scene"]["magic"], 2)            # glow + motes: one drawn part each


if __name__ == "__main__":
    unittest.main()
