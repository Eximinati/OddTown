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


def write_bloom_glb(path):
    """A grey card (base colour 0.5) and, in front of it, a small emissive patch (strength 4): under a uniform world of
    radiance 1.1 the card and the background stay below the bloom threshold once calibrated (x 0.6), the patch is far
    above it."""
    import struct

    def quad(x0, y0, x1, y1, z):
        return [x0, y0, z, x1, y0, z, x1, y1, z, x0, y0, z, x1, y1, z, x0, y1, z]

    pos = struct.pack("<36f", *(quad(-0.6, -0.6, 0.6, 0.6, 0.0) + quad(0.18, 0.1, 0.33, 0.25, 0.02)))
    acc = [dict(bufferView=0, byteOffset=0, componentType=5126, count=6, type="VEC3", min=[-0.6, -0.6, 0], max=[0.6, 0.6, 0]),
           dict(bufferView=0, byteOffset=72, componentType=5126, count=6, type="VEC3", min=[0.18, 0.1, 0.02],
                max=[0.33, 0.25, 0.02])]
    gltf = dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=[0])],
                nodes=[dict(name="root", children=[1, 2]), dict(name="card", mesh=0), dict(name="patch", mesh=1)],
                meshes=[dict(primitives=[dict(attributes=dict(POSITION=0), material=0)]),
                        dict(primitives=[dict(attributes=dict(POSITION=1), material=1)])],
                accessors=acc, bufferViews=[dict(buffer=0, byteLength=len(pos))], buffers=[dict(byteLength=len(pos))],
                materials=[dict(name="card", doubleSided=True, pbrMetallicRoughness=dict(
                               baseColorFactor=[0.5, 0.5, 0.5, 1], metallicFactor=0.0, roughnessFactor=1.0)),
                           dict(name="patch", doubleSided=True, emissiveFactor=[1, 1, 1],
                                extensions=dict(KHR_materials_emissive_strength=dict(emissiveStrength=4.0)),
                                pbrMetallicRoughness=dict(baseColorFactor=[0, 0, 0, 1], metallicFactor=0.0))],
                extensionsUsed=["KHR_materials_emissive_strength"])
    js = json.dumps(gltf).encode()
    js += b" " * (-len(js) % 4)
    body = struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(pos), 0x004E4942) + pos
    Path(path).write_bytes(b"glTF" + struct.pack("<II", 2, 12 + len(body)) + body)


def tiny_scene(folder, profile_name, frames=3, overrides=None, bloom_test=False, neutral_grade=False, size=(90, 160),
               busy=False, ambient=None, chalk_color=None):
    """A set made of one lit triangle, a glow and motes, three frames; the scene format threejs_scene.build writes.
    bloom_test: the grey card and emissive patch under a uniform world, no effects, calibration 0.6."""
    glb = folder / ("bloom.glb" if bloom_test else "tri.glb")
    if bloom_test:
        write_bloom_glb(glb)
    else:
        write_glb(glb, ["root"])
    profile = threejs_profiles.resolve(profile_name, overrides)
    grade = blender_look.grade(blender_look.look("classroom", None, "emotional_closeup"))
    if neutral_grade:                     # the post path with a grade that changes nothing: the reference for the grade
        grade.update(sat=1.0, contrast=0.0, lift=[0.0, 0.0, 0.0])
    fx = [dict(kind="glow", t=0.0, dur=0.2, pos=[0.4, 0.0, 0.4], scale=0.5, id="g"),
          dict(kind="motes", t=0.0, dur=0.2, pos=[0.4, 0.0, 0.4], n=6, mode="burst", id="m")]
    if busy:                              # the benchmark's per-frame work: a glyph burst over many frames, chalk letters
        fx.append(dict(kind="glyph_burst", t=0.2, dur=1.6, region=[0.4, -0.1, 0.0, 0.6, 0.3], id="gb"))
    magic = [] if bloom_test else [p for e in fx for p in threejs_fx.tracks(e, 24, frames)]
    out = []
    for i in range(frames):
        f = dict(frame=i + 1, t=i / 24, cut=0, actors={}, hide=[],
                 camera=dict(position=[0.35, 0.35, 1.4 - 0.4 * i / max(1, frames)], quaternion=[0, 0, 0, 1], fov=60, shift=[0, 0],
                             view_offset=[0, 0]),
                 shadow=dict(center=[0.3, 0.3, 0], half=5.0, radius=2.0))
        if profile["dof"]:
            f["dof"] = [1.4, 6.0]
        out.append(f)
    render = dict(profile, shadow_map=profile["shadow"])
    lights = [] if bloom_test else [dict(name="sun", type="sun", position=[0, 5, 2], direction=[-0.3, -1.0, -0.4],
                                         color=[1.0, 0.9, 0.8], energy=3.0, size=0, size_y=0, angle=0.06, shadow=True)]
    world = (dict(color=[1.0, 1.0, 1.0], strength=1.1, exposure=0.0) if bloom_test
             else dict(color=[0.9, 0.8, 0.7], strength=0.6, exposure=0.2))
    if ambient is not None:               # blender_look.world_light: the look's ambient lights the room, the world is backdrop
        world = dict(color=[0.03, 0.05, 0.1], strength=0.4, exposure=0.2, ambient=ambient)
    chalk = [dict(text="PIZZA", position=[0.4, 0.5, -0.2], size=0.3, max_width=1.0, color="#fde68a",
                  letters=[min(5, i // 6) for i in range(frames)])] if busy else []
    if chalk_color:                       # the whole word from frame 1, large, for a colour check
        chalk = [dict(text="PIZZA", position=[0.35, 0.35, 2.4], size=0.5, max_width=1.2, color=chalk_color,
                      letters=[5] * frames)]
        for f in out:                     # chalk faces -Z (into a room), so look at it from -Z: camera turned to +Z
            f["camera"].update(position=[0.35, 0.35, 1.4], quaternion=[0, 1, 0, 0])
    scene = dict(schema=threejs_scene.SCHEMA, version=5, width=size[0], height=size[1], fps=24, frame_count=frames,
                 shadow_map=profile["shadow"], render=render,
                 grade=dict(grade, bloom=grade["bloom"] if profile["bloom"] else None, enabled=bool(profile["grade"])),
                 magic=magic, source={}, characters={}, textures=[], props=[], chalk=chalk, effects=[], effect_frames=[],
                 missing=[], assets={}, asset_files={},
                 set=dict(name="test", glb=glb.relative_to(ROOT).as_posix(), key="test", lighting="emotional_closeup",
                          lights=lights, world=world, groups=[], exposure_scale=0.6 if bloom_test else 1.0,
                          calibration=None),
                 frames=out)
    tag = ("busy_" if busy else "") + ("amb%s_" % len(str(ambient)) if ambient is not None else "") + \
        ("chalk_" if chalk_color else "") + profile_name + "".join("_%s%s" % (k, "on" if v else "off") for k, v in sorted((overrides or {}).items()))
    path = folder / ("scene_%s%s%s.json" % (tag, "_bloomtest" if bloom_test else "", "_neutral" if neutral_grade else ""))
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

    def capture(self, profile, overrides=None, bloom_test=False, neutral_grade=False, count=3, size=(90, 160), busy=False,
                ambient=None, chalk_color=None):
        scene = tiny_scene(self.dir, profile, frames=count, overrides=overrides, bloom_test=bloom_test,
                           neutral_grade=neutral_grade, size=size, busy=busy, ambient=ambient, chalk_color=chalk_color)
        frames, report = self.dir / ("frames_" + scene.stem), self.dir / ("report_%s.json" % scene.stem)
        r = subprocess.run([node(), str(RENDERER / "capture.mjs"), "--scene", str(scene), "--out", str(frames),
                            "--first", "1", "--last", str(count), "--quality", profile, "--report", str(report),
                            "--browser", browser(), "--max-minutes", "3", "--min-free-gb", "0.2"],
                           cwd=str(ROOT), capture_output=True, text=True, timeout=240)
        rep = json.loads(report.read_text(encoding="utf-8")) if report.is_file() else {}
        self.assertEqual(r.returncode, 0, "%s profile failed: %s\n%s\nerrors: %s" % (
            profile, r.stdout[-1500:], r.stderr[-1500:], rep.get("errors")))
        self.assertTrue(rep.get("ok"), rep.get("errors"))
        self.assertEqual(sorted(p.name for p in frames.glob("*.png")), ["%04d.png" % n for n in range(1, count + 1)])
        self.assertTrue(all(f.get("sha256") for f in rep["frames"]))
        rep["_frames"] = frames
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

    def test_chalk_keeps_its_colour(self):
        """sets._chalk: emission 0.9 x the chalk colour. The direct path draws it unexposed, so its sRGB pixels are the
        sRGB of 0.9 x the linear colour: for #ffd36e blue about 106. Encoding to sRGB twice (Phase 2 to 3A) gave about 174."""
        import numpy as np
        from PIL import Image
        if type(self) is not PlayerInABrowser:
            self.skipTest("once is enough")
        rep = self.capture("preview", chalk_color="#ffd36e", size=(270, 480), count=1)
        c = np.asarray(Image.open(rep["_frames"] / "0001.png").convert("RGB")).reshape(-1, 3).astype(int)
        letters = c[(c[:, 0] >= 230) & (c[:, 1] >= 180) & (c[:, 1] <= 222) & (c[:, 2] < 200)]
        print("chalk pixels %d, median RGB %s" % (len(letters), np.median(letters, axis=0) if len(letters) else None))
        self.assertGreater(len(letters), 50)
        self.assertLess(abs(np.median(letters[:, 2]) - 106), 25)

    def test_the_ambient_not_the_backdrop_lights_the_room(self):
        dim = self.capture("balanced", ambient=[0.02, 0.02, 0.02])
        lit = self.capture("balanced", ambient=[0.5, 0.48, 0.5])
        (l_dim, _), (l_lit, _) = light_stats(dim["_frames"]), light_stats(lit["_frames"])
        print("ambient 0.02: mean linear luminance %.4f; ambient 0.5: %.4f" % (l_dim, l_lit))
        self.assertGreater(l_lit, 1.3 * l_dim)


def light_stats(folder):
    """Mean linear luminance (sRGB decoded) and the share of clipped pixels (a channel at 254 or more) over a run's PNGs."""
    import numpy as np
    from PIL import Image
    lum, clip = [], []
    for f in sorted(Path(folder).glob("*.png")):
        c = np.asarray(Image.open(f).convert("RGB"), dtype=np.float64)
        lin = np.where(c / 255 <= 0.04045, c / 255 / 12.92, ((c / 255 + 0.055) / 1.055) ** 2.4)
        lum.append(float((lin @ np.array([0.2126, 0.7152, 0.0722])).mean()))
        clip.append(float((c.max(axis=2) >= 254).mean()))
    return sum(lum) / len(lum), sum(clip) / len(clip)


@unittest.skipUnless((RENDERER / "node_modules" / "three").is_dir() and (RENDERER / "node_modules" / "playwright-core").is_dir(),
                     "renderers/threejs packages are not installed (npm ci)")
@unittest.skipUnless(node(), "node is not installed")
@unittest.skipUnless(browser(), "no installed Chrome or Edge")
class PostLightBudget(PlayerInABrowser):
    """The post path must not wash a frame out: bloom adds a halo around light above the threshold only, and the grade
    shifts colour, not exposure (compared on the post path with a neutral grade: the direct "preview" path does not
    apply the exposure to the world background, so it is no reference here). Margins: bloom may raise mean linear luminance by 8 % and the clipped share by 2 points;
    the grade may move mean luminance by 15 %."""

    def test_every_profile_draws_its_frames(self):
        self.skipTest("covered by PlayerInABrowser")

    def test_bloom_and_grade_stay_within_the_light_budget(self):
        on = self.capture("balanced", bloom_test=True)
        off = self.capture("balanced", {"bloom": False}, bloom_test=True)
        bare = self.capture("balanced", {"bloom": False}, bloom_test=True, neutral_grade=True)
        radius = blender_look.grade(blender_look.look("classroom", None, "emotional_closeup"))["bloom"]["radius"]
        want = max(1, int(math.floor((radius - 8) + math.log2(min(90 // 2, 160 // 2)))))    # EEVEE: the smaller side
        self.assertEqual(on["scene"]["render"]["bloom_levels"], want)
        (l_on, c_on), (l_off, c_off), (l_bare, c_bare) = (light_stats(r["_frames"]) for r in (on, off, bare))
        msg = "bloom on %.4f/%.4f, off %.4f/%.4f, neutral grade %.4f/%.4f (mean linear luminance / clipped share)" % (
            l_on, c_on, l_off, c_off, l_bare, c_bare)
        print(msg)
        self.assertGreater(l_on, l_off, "bloom added no light at all: " + msg)          # the patch must glow
        self.assertLessEqual(l_on / l_off, 1.08, "bloom washes the frame out: " + msg)
        self.assertLessEqual(c_on - c_off, 0.02, "bloom clips highlights: " + msg)
        self.assertTrue(0.85 <= l_off / l_bare <= 1.15, "the grade changes exposure: " + msg)



@unittest.skipUnless((RENDERER / "node_modules" / "three").is_dir() and (RENDERER / "node_modules" / "playwright-core").is_dir(),
                     "renderers/threejs packages are not installed (npm ci)")
@unittest.skipUnless(node(), "node is not installed")
@unittest.skipUnless(browser(), "no installed Chrome or Edge")
class MemoryAcrossFrames(PlayerInABrowser):
    """Drawing frame after frame must not keep taking memory: three.js's own GPU object counts stay flat, the page's JS
    heap stays flat, and (Linux) the browser's process tree, which holds software-WebGL "GPU" memory, stops growing once
    warm. The owner's PC first saw free memory fall about 25 MB per frame at 540x960 (balanced, 2026-12-20); the full rerun at e257661 fell 1.4 GB over 111 frames (high) and never went below 5.7 GB free."""

    COUNT = 60

    def test_every_profile_draws_its_frames(self):
        self.skipTest("covered by PlayerInABrowser")

    def growth(self, rep):
        fr = rep["frames"]
        gpu = [(f["gpu"]["geometries"], f["gpu"]["textures"], f["gpu"]["programs"]) for f in fr if f.get("gpu")]
        rss = [(f["n"], f["tree_rss_mb"]) for f in fr if f.get("tree_rss_mb")]
        heap = [f["heap_mb"] for f in fr if f.get("heap_mb")]
        late = [r for r in rss if r[0] >= 20]
        slope = (late[-1][1] - late[0][1]) / max(1, late[-1][0] - late[0][0]) if len(late) >= 2 else None
        return gpu, rss, heap, slope

    def test_memory_stays_flat(self):
        for profile in ("preview", "balanced"):
            with self.subTest(profile=profile):
                rep = self.capture(profile, count=self.COUNT, size=(540, 960), busy=True)
                gpu, rss, heap, slope = self.growth(rep)
                msg = "%s: gpu objects first %s last %s; tree RSS MB %s; heap MB %s..%s; RSS slope %s MB/frame" % (
                    profile, gpu[0], gpu[-1], rss, heap[0] if heap else None, heap[-1] if heap else None, slope)
                print(msg)
                self.assertEqual(gpu[30], gpu[-1], "three.js keeps creating GPU objects: " + msg)
                if heap:
                    self.assertLess(heap[-1] - heap[10], 40, "the page heap keeps growing: " + msg)
                if slope is not None:
                    self.assertLess(slope, 3.0, "the browser keeps taking memory: " + msg)


if __name__ == "__main__":
    unittest.main()
