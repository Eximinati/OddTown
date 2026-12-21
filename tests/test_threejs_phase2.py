"""Phase 2: GLB asset contract, the three.js scene data, renderer selection. Pure Python: no Blender, no browser."""
import argparse
import io
import json
import math
import os
import random
import struct
import subprocess
import shutil
import sys
import tempfile
import types
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bounce" / "core"))
sys.path.insert(0, str(ROOT))
import bake_v2  # noqa: E402
import glb_assets  # noqa: E402
import renderer_choice  # noqa: E402
import threejs_scene  # noqa: E402

GOLDEN = ROOT / "tests" / "fixtures" / "bake_v2" / "blackboard_1b_seg0.v2.json"


def write_glb(path, node_names, materials=("m",), extensions=(), image_uri=None):
    """A tiny valid GLB: one triangle mesh on the first node, the given node names, materials and extensions."""
    pos = struct.pack("<9f", 0, 0, 0, 1, 0, 0, 0, 1, 0)
    gltf = dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=[0])],
                nodes=[dict(name=node_names[0], mesh=0, children=list(range(1, len(node_names))))] +
                      [dict(name=n, translation=[0, 1, 0]) for n in node_names[1:]],
                meshes=[dict(primitives=[dict(attributes=dict(POSITION=0), material=0)])],
                accessors=[dict(bufferView=0, componentType=5126, count=3, type="VEC3", min=[0, 0, 0], max=[1, 1, 0])],
                bufferViews=[dict(buffer=0, byteLength=len(pos))], buffers=[dict(byteLength=len(pos))],
                materials=[dict(name=m) for m in materials])
    if extensions:
        gltf["extensionsUsed"] = list(extensions)
    if image_uri:
        gltf["images"] = [dict(name="img", uri=image_uri)]
    js = json.dumps(gltf).encode()
    js += b" " * (-len(js) % 4)
    body = struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(pos), 0x004E4942) + pos
    Path(path).write_bytes(b"glTF" + struct.pack("<II", 2, 12 + len(body)) + body)


def sidecar(path, asset_id, **extra):
    s = glb_assets.summarize(*glb_assets.read_glb(path))
    return dict(schema=glb_assets.SCHEMA, id=asset_id, key="k" + asset_id[-3:], glb_sha256=glb_assets.sha256_bytes(path),
                triangles=s["triangles"], sources={"bounce/core/glb_assets.py": "x"}, **extra)


CHAR_NODES = glb_assets.required_nodes("character")


def fake_assets(tmp, cutaways=None, occluders=None):
    tmp = Path(tmp)
    out = {}
    for cid in ("kai", "nora"):
        g = tmp / ("%s.glb" % cid)
        write_glb(g, CHAR_NODES + ["hair_x_1"], materials=("face", "cloth"))
        out["character:s02:" + cid] = (str(g), sidecar(g, "character:s02:" + cid, skin="#C98C66"))
    g = tmp / "classroom.glb"
    write_glb(g, ["root", "wall_a", "wall_b", "desk"])
    out["set:classroom"] = (str(g), sidecar(g, "set:classroom", params=dict(lighting="bright_everyday"),
                                            lighting="bright_everyday", lights=[dict(type="sun", direction=[0.68, -0.70, -0.22])], world=dict(exposure=0.45),
                                            cutaways=cutaways if cutaways is not None else
                                            [dict(nodes=["wall_a"], p=[0, -9.74, 5], n=[0, 1, 0], margin=0.25)],
                                            occluders=occluders if occluders is not None else
                                            [dict(nodes=["desk"], lo=[-1, -1, 0], hi=[1, 1, 3], body=False)]))
    g = tmp / "pizza.glb"
    write_glb(g, ["root"])
    out["prop:pizza_box"] = (str(g), sidecar(g, "prop:pizza_box"))
    return out


class GlbAssets(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_only_the_listed_assets_can_be_exported(self):
        for bad in ("character:rbx:noob", "avatar:roblox", "../etc"):
            with self.assertRaisesRegex(glb_assets.AssetError, "never exported"):
                glb_assets.sources(bad)
        self.assertTrue({"character:s02:kai", "character:s02:nora", "set:classroom", "prop:pizza_box"} <= set(glb_assets.ASSETS))
        self.assertEqual(glb_assets.DEFAULT_EXPORT, ["character:s02:kai", "character:s02:nora", "set:classroom", "prop:pizza_box"])
        for asset_id, spec in glb_assets.ASSETS.items():                    # Phase 3A: every Style 02 R6 record, nothing else
            # Phase 3B: R6-10joint leads also export once per outfit variant (character:s02:<id>@<variant>)
            self.assertRegex(asset_id, r"^(character:s02:[a-z0-9_]+(@[a-z0-9_]+)?|set:[a-z0-9_]+|prop:[a-z0-9_]+)$")
            self.assertFalse(any("rbx" in f or "avatars" in f for f in spec["sources"]), asset_id)

    def test_cache_keys_are_stable_and_follow_their_inputs(self):
        a = glb_assets.key("prop:pizza_box", "3.6.23")
        self.assertEqual(a, glb_assets.key("prop:pizza_box", "3.6.23"))
        self.assertNotEqual(a, glb_assets.key("prop:pizza_box", "5.3.1"))
        self.assertNotEqual(glb_assets.key("set:classroom", "3.6.23", {"lighting": "bright_everyday"}),
                            glb_assets.key("set:classroom", "3.6.23", {"lighting": "suspense"}))
        for p in glb_assets.sources("character:s02:kai"):
            self.assertFalse(p.startswith("/") or ":" in p or ".." in p.split("/"), p)
        root = self.tmp / "repo"
        for rel in glb_assets.ASSETS["prop:pizza_box"]["sources"] + glb_assets.ALWAYS:
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_bytes(b"x = 1\n")
        k1 = glb_assets.key("prop:pizza_box", "3.6.23", root=root)
        (root / "bounce/render/proplib.py").write_bytes(b"x = 1\r\n")             # a Windows checkout: same key
        self.assertEqual(glb_assets.key("prop:pizza_box", "3.6.23", root=root), k1)
        (root / "bounce/render/proplib.py").write_bytes(b"x = 2\n")
        self.assertNotEqual(glb_assets.key("prop:pizza_box", "3.6.23", root=root), k1)

    def test_a_good_character_glb_passes_and_bad_ones_are_named(self):
        g = self.tmp / "c.glb"
        write_glb(g, CHAR_NODES, materials=("face",))
        side = sidecar(g, "character:s02:kai")
        self.assertEqual(glb_assets.check(g, side), [])
        s = glb_assets.summarize(*glb_assets.read_glb(g))
        self.assertEqual((s["triangles"], s["bounds"]), (1, [[0, 0, 0], [1, 1, 0]]))
        cases = [(dict(node_names=["root", "joint Torso"]), "missing"),
                 (dict(node_names=CHAR_NODES, materials=("skin",)), "no material named face"),
                 (dict(node_names=CHAR_NODES + ["bad name"], materials=("face",)), "would rewrite"),
                 (dict(node_names=CHAR_NODES + ["root"], materials=("face",)), "unique"),
                 (dict(node_names=CHAR_NODES, materials=("face",), image_uri="C:/Users/x/face.png"), "not embedded"),
                 (dict(node_names=CHAR_NODES, materials=("face",), extensions=("KHR_lights_punctual",)), "lights")]
        for kw, words in cases:
            write_glb(g, **kw)
            side = sidecar(g, "character:s02:kai")
            self.assertTrue(any(words in p for p in glb_assets.check(g, side)), (kw, glb_assets.check(g, side)))
        write_glb(g, CHAR_NODES, materials=("face",))
        side = sidecar(g, "character:s02:kai")
        g.write_bytes(g.read_bytes() + b"")
        side["glb_sha256"] = "0" * 64
        self.assertTrue(any("sha256" in p for p in glb_assets.check(g, side)))
        g.write_bytes(b"not a glb")
        self.assertTrue(glb_assets.check(g, side)[0].endswith("is not a GLB file"))

    def test_the_exporter_script_has_no_syntax_errors_and_names_its_contract(self):
        src = (ROOT / "tools" / "export_glb.py").read_text(encoding="utf-8")
        compile(src, "export_glb.py", "exec")
        for words in ("export_yup=True", "export_lights=False", "read_factory_settings", "face", "never exported"):
            self.assertIn(words, src)


def _stub_sets():
    """bounce/render/sets.py with bpy stubbed out, to compare its visibility rules with threejs_scene's copy."""
    fake = types.ModuleType("bpy")
    mu = types.ModuleType("mathutils")
    mu.Vector = tuple
    with mock.patch.dict(sys.modules, {"bpy": fake, "mathutils": mu}):
        import importlib.util
        spec = importlib.util.spec_from_file_location("sets_stub", ROOT / "bounce" / "render" / "sets.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    return mod


class SceneData(unittest.TestCase):
    def setUp(self):
        cache = ROOT / glb_assets.CACHE_DIR
        cache.mkdir(parents=True, exist_ok=True)            # the player reads files inside the repository only
        self.tmp = Path(tempfile.mkdtemp(prefix="_test_", dir=cache))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.v2 = json.loads(GOLDEN.read_text(encoding="utf-8"))

    def test_visibility_rules_match_the_blender_set_code(self):
        sets = _stub_sets()
        rng = random.Random(11)
        for _ in range(400):
            a = [rng.uniform(-15, 15) for _ in range(3)]
            b = [rng.uniform(-15, 15) for _ in range(3)]
            lo = [rng.uniform(-6, 2) for _ in range(3)]
            hi = [v + rng.uniform(0.1, 6) for v in lo]
            self.assertEqual(threejs_scene.seg_hits_box(a, b, lo, hi), sets._seg_hits_box(a, b, lo, hi))
            g = dict(lo=lo, hi=hi, body=rng.random() < 0.5)
            self.assertEqual(threejs_scene.occluder_blocks(g, a, b), sets.occluder_blocks(g, a, b))

    def test_chalk_letters_follow_the_blender_reveal(self):
        sign = next(p for p in self.v2["props"] if p.get("style") == "chalk")
        n = threejs_scene.chalk_letters(sign, 24, 114)
        self.assertEqual(n[:20], [0] * 4 + [1] * 3 + [2] * 4 + [3] * 3 + [4] * 3 + [5] * 3)
        self.assertEqual(set(n[17:]), {5})

    def test_the_pizza_box_follows_its_keys(self):
        p = next(p for p in self.v2["props"] if p.get("prop") == "pizza_box")
        tr = threejs_scene.prop_track(p, 24, 114)
        self.assertEqual(len(tr), 114)
        self.assertEqual(tr[0]["position"], [8.0, 13.0, 4.4])                     # (x, z, -y)
        self.assertEqual(tr[55]["position"], [8.0, 11.0, 4.4])                    # key at t=2.3 -> frame 56
        self.assertEqual(tr[72]["position"], [8.0, 2.55, 4.4])                    # key at t=2.98 -> frame 73
        self.assertEqual(tr[113]["position"], [8.0, 2.55, 4.4])
        self.assertAlmostEqual(tr[63]["position"][1], 11.0 + (2.55 - 11.0) * (64 - 56) / (73 - 56), places=5)
        q = tr[0]["quaternion"]
        self.assertAlmostEqual(q[1], math.sin(math.radians(-35) / 2), places=6)  # yaw about three.js +Y

    def test_missing_features_are_refused_unless_the_user_accepted_a_diagnostic_preview(self):
        assets = fake_assets(self.tmp)
        with self.assertRaisesRegex(threejs_scene.SceneError, "held item chalk.*--allow-missing"):
            threejs_scene.build(self.v2, "540x960", assets=assets)
        s = threejs_scene.build(self.v2, "540x960", allow_missing=True, assets=assets)
        text = "\n".join(s["missing"])
        for words in ("held item chalk", "depth of field", "bloom"):           # the "preview" profile: Phase 2's picture
            self.assertIn(words, text)
        for drawn in ("pizza", "light_pulse", "shockwave", "glyph_burst"):     # glyph_burst: drawn since Phase 3A
            self.assertNotIn(drawn, text)
        self.assertEqual([e["kind"] for e in s["effects"]], ["light_pulse", "shockwave"])
        self.assertEqual(s["effect_frames"], threejs_scene.effect_frames(self.v2))
        self.assertEqual((s["frame_count"], len(s["frames"]), s["width"], s["height"]), (114, 114, 540, 960))
        self.assertEqual(s["frames"][0]["camera"]["view_offset"],
                         [round(v, 4) for v in bake_v2.threejs_view_offset(s["frames"][0]["camera"]["shift"], 540, 960)])
        self.assertEqual(s["set"]["groups"], [["wall_a"], ["desk"]])
        self.assertEqual((s["version"], s["shadow_map"]), (5, threejs_scene.SHADOW_MAP))
        self.assertEqual(set(s["frames"][0]["shadow"]), {"center", "half", "radius"})
        self.assertIn(s["set"]["exposure_scale"], (1.0,) + tuple(
            [threejs_scene.calibration_for("bright_everyday")[0]]))
        self.assertEqual(len(s["chalk"]), 1)
        self.assertEqual(len(s["props"]), 1)
        again = threejs_scene.build(json.loads(GOLDEN.read_text(encoding="utf-8")), "540x960", allow_missing=True,
                                    assets=assets)
        self.assertEqual(json.dumps(s, sort_keys=True), json.dumps(again, sort_keys=True))

    def test_the_sun_shadow_box_covers_each_view_on_whole_texels(self):
        sun = dict(type="sun", direction=[0.68, -0.70, -0.22], angle=0.06)    # three.js axes
        boxes = threejs_scene.shadow_boxes(self.v2["frames"], sun, 540, 960)
        self.assertEqual(len(boxes), 114)
        f = threejs_scene._norm(sun["direction"])
        right = threejs_scene._norm(threejs_scene._cross(f, [0.0, 1.0, 0.0]))
        up = threejs_scene._cross(right, f)
        by_cut = {}
        for fr, b in zip(self.v2["frames"], boxes):
            by_cut.setdefault(fr["cut"], set()).add(b["half"])
            self.assertTrue(5.0 <= b["half"] <= 18.0)
            texel = 2 * b["half"] / threejs_scene.SHADOW_MAP
            for axis in (right, up):                                       # on the light's texel grid
                k = sum(a * c for a, c in zip(b["center"], axis)) / texel
                self.assertAlmostEqual(k, round(k), places=3)
            if b["half"] < 18.0:                                           # an unclamped box holds the whole view
                for p in threejs_scene.view_corners(fr["cam"], 540, 960) + [bake_v2.to_threejs_vec(fr["cam"]["target"])]:
                    for axis in (right, up):
                        off = sum((pi - ci) * a for pi, ci, a in zip(p, b["center"], axis))
                        self.assertLessEqual(abs(off), b["half"] + 1e-6)
            self.assertAlmostEqual(b["radius"], min(24.0, max(1.0, 0.18 / texel)), places=2)
        self.assertTrue(all(len(h) == 1 for h in by_cut.values()))          # one size per shot: no edge pumping
        f80 = boxes[79]                                                     # the PC's frame 80: camera floor in the box
        cam = bake_v2.to_threejs_vec(self.v2["frames"][79]["cam"]["pos"])
        floor = [cam[0], 0.0, cam[2]]
        for axis in (right, up):
            self.assertLessEqual(abs(sum((p - c) * a for p, c, a in zip(floor, f80["center"], axis))), f80["half"])
        self.assertEqual(threejs_scene.shadow_boxes(self.v2["frames"], None, 540, 960), [None] * 114)

    def test_the_pizza_box_light_flash_and_floor_ring_follow_the_blender_effect_code(self):
        fx_src = (ROOT / "bounce" / "render" / "fx.py").read_text(encoding="utf-8")
        for kind, dur in threejs_scene.FX_DEFAULT_DUR.items():             # same default lengths as the Blender code
            body = fx_src[fx_src.index("def %s(e, fps" % kind):][:800]
            self.assertIn("fps, %s)" % dur, body, kind)
        light, ring = threejs_scene.effect_tracks(self.v2)
        # light_pulse at 2.98 s, 24 fps: first key frame 73, rise 3 frames, 22 frames long, peak 1400 W
        self.assertEqual((light["kind"], len(light["energy"])), ("light_pulse", 114))
        e = {n: light["energy"][n - 1] for n in range(1, 115)}
        self.assertEqual((e[71], e[72], e[73]), (0.0, 0.0, 0.0))
        self.assertAlmostEqual(e[74], 1400 / 3, places=3)
        self.assertAlmostEqual(e[76], 1400.0, places=3)
        self.assertTrue(e[76] > e[85] > e[94] > 0.0)
        self.assertEqual((e[95], e[96], e[114]), (0.0, 0.0, 0.0))
        self.assertEqual(light["position"], [8.0, 2.8, 4.4])                 # Blender (8, -4.4, 2.8) in three.js axes
        # shockwave: visible frames 73-90, grows to radius 5.5 while its glow falls from 2.5 to 0
        r = {n: ring["ring"][n - 1] for n in range(1, 115)}
        self.assertEqual([n for n in r if r[n]], list(range(73, 91)))
        self.assertEqual(r[73], [0.05, 2.5])
        self.assertEqual(r[90], [5.5, 0.0])
        self.assertEqual(ring["position"], [8.0, 0.07, 4.4])
        self.assertEqual(ring["inner"], 0.86)

    def test_calibration_leaves_out_frames_with_an_effect_on_screen(self):
        frames = threejs_scene.effect_frames(self.v2)
        self.assertTrue(set(range(73, 91)) <= set(frames))                  # the pizza-box flash and ring
        self.assertTrue(set(range(11, 37)) <= set(frames))                  # the chalk glyph burst
        for plain in (1, 5, 50, 60, 105, 114):
            self.assertNotIn(plain, frames)
        sys.path.insert(0, str(ROOT / "tools"))
        import phase2_benchmark as pb
        from PIL import Image
        out, root = self.tmp / "out", self.tmp / "repo"
        for d in ("blender", "threejs_t"):
            (out / d / "frames").mkdir(parents=True)
        for n in range(1, 115):                                             # Blender 2x brighter in effect frames only
            Image.new("RGB", (4, 4), (188,) * 3 if n in frames else (137,) * 3).save(out / "blender" / "frames" / ("%04d.png" % n))
            Image.new("RGB", (4, 4), (137,) * 3).save(out / "threejs_t" / "frames" / ("%04d.png" % n))
        (out / "bake.v2.json").write_text(json.dumps(self.v2), encoding="utf-8")
        (out / "render_threejs_t.json").write_text(json.dumps(dict(runs=[dict(scene_exposure_scale=0.64)])))
        with mock.patch.object(pb, "OUT", out), mock.patch.object(pb, "ROOT", root), \
                mock.patch.object(pb, "git_head", lambda: "abc"), redirect_stdout(io.StringIO()):
            b = pb.brightness("threejs_t")
            pb.cmd_calibrate(argparse.Namespace(threejs_run="t"))
        self.assertGreater(b["median_ratio"], b["plain"]["median_ratio"])   # all frames: pulled up by the effects
        self.assertAlmostEqual(b["effect"]["median_ratio"], 2.0, delta=0.05)
        self.assertEqual((b["plain"]["count"], b["plain"]["median_ratio"]), (114 - len(frames), 1.0))
        cal = json.loads((root / threejs_scene.CALIBRATION_DIR / "bright_everyday.json").read_text(encoding="utf-8"))
        self.assertEqual(cal["exposure_scale"], 0.64)                       # the effect frames did not move it
        self.assertEqual(cal["measured"]["excluded_effect_frames"], len(frames))

    def test_the_benchmark_keeps_each_frames_shadow_record(self):
        sys.path.insert(0, str(ROOT / "tools"))
        import phase2_benchmark as pb
        folder = self.tmp / "threejs_x" / "frames"
        folder.mkdir(parents=True)
        sh = dict(half=9.5, radius=3.2)

        def draw(*a, report=None, **k):
            report.write_text(json.dumps(dict(ok=True, completed=1, frames=[dict(n=1, render_ms=9.0, wall_ms=90.0, calls=40,
                                                                            triangles=1000, heap_mb=50.0, shadow=sh)])))
        with mock.patch("bounce.tools.threejs_render.draw", draw):
            rec = pb._render_threejs(folder, 1, 1, 60, "msedge")
        self.assertEqual(rec["per_frame"][0]["shadow"], sh)

    def test_brightness_calibration_is_measured_never_guessed(self):
        root = self.tmp / "repo"
        self.assertEqual(threejs_scene.calibration_for("bright_everyday", root), (1.0, None))
        d = root / threejs_scene.CALIBRATION_DIR
        d.mkdir(parents=True)
        (d / "bright_everyday.json").write_text(json.dumps(dict(exposure_scale=0.8, measured={"frames": 114})))
        scale, src = threejs_scene.calibration_for("bright_everyday", root)
        self.assertEqual((scale, src["measured"]["frames"]), (0.8, 114))
        (d / "bright_everyday.json").write_text(json.dumps(dict(exposure_scale=3.0)))
        with self.assertRaisesRegex(threejs_scene.SceneError, "outside 0.5-2.0"):
            threejs_scene.calibration_for("bright_everyday", root)

    def test_the_brightness_check_uses_linear_light(self):
        sys.path.insert(0, str(ROOT / "tools"))
        import phase2_benchmark
        from PIL import Image
        a, b = self.tmp / "a.png", self.tmp / "b.png"
        Image.new("RGB", (4, 4), (188, 188, 188)).save(a)                  # sRGB 188 ~ linear 0.5
        Image.new("RGB", (4, 4), (137, 137, 137)).save(b)                  # sRGB 137 ~ linear 0.25
        self.assertAlmostEqual(phase2_benchmark.linear_luminance(a) / phase2_benchmark.linear_luminance(b), 2.0, delta=0.03)

    def test_the_player_lights_metal_with_the_world_and_uses_the_shadow_boxes(self):
        js = (ROOT / "renderers" / "threejs" / "player.js").read_text(encoding="utf-8")
        self.assertIn("scene.environment = pmrem.fromScene(envScene).texture", js)
        self.assertNotIn("new THREE.AmbientLight", js)                     # the environment replaces it (no double light)
        self.assertIn("THREE.VSMShadowMap", js)
        for words in ("f.shadow.half", "sun.shadow.radius = f.shadow.radius", "data.set.exposure_scale", "data.version !== 5",
                      "e.energy[i] / (4 * Math.PI)", "new THREE.RingGeometry(e.inner, 1, 48, 1)", "e.show(i)"):
            self.assertIn(words, js)

    def test_hidden_walls_follow_the_camera(self):
        frames = [dict(cut=0, cam=dict(pos=[0, y, 5], target=[0, 0, 3])) for y in (5.0, -12.0)]
        cut = [dict(nodes=["w"], p=[0, -9.74, 5], n=[0, 1, 0], margin=0.25)]
        self.assertEqual(threejs_scene.hidden_groups(frames, 24, cut, []), [[], [0]])
        occ = [dict(nodes=["d"], lo=[-1, 1, 0], hi=[1, 2, 6], body=False)]       # between camera (y=5) and target
        frames = [dict(cut=0, cam=dict(pos=[0, 5, 3], target=[0, 0, 3])), dict(cut=0, cam=dict(pos=[9, 9, 3], target=[9, 8, 3])),
                  dict(cut=1, cam=dict(pos=[9, 9, 3], target=[9, 8, 3]))]
        self.assertEqual(threejs_scene.hidden_groups(frames, 24, [], occ), [[0], [0], []])   # whole shot, then shown

    def test_unsupported_rigs_and_sets_are_refused_outright(self):
        bad = json.loads(GOLDEN.read_text(encoding="utf-8"))
        bad["characters"]["kai"]["rig"] = "jointed-10"
        with self.assertRaisesRegex(threejs_scene.SceneError, "jointed-10"):
            threejs_scene.build(bad, "540x960", allow_missing=True, assets=fake_assets(self.tmp))

    def test_no_export_yet_says_what_to_run(self):
        import glb_select
        with mock.patch.object(glb_select, "_sidecars", return_value=[]):        # whatever this machine has cached
            with self.assertRaisesRegex(threejs_scene.SceneError, "export_glb.py"):
                threejs_scene.build(self.v2, "540x960", allow_missing=True)


class RendererBackend(unittest.TestCase):
    def clip(self, project=None):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        if project is not None:
            (d / "project.json").write_text(json.dumps(project))
        return d

    def test_each_project_gets_its_own_renderer_and_never_another(self):
        self.assertEqual(renderer_choice.backend(self.clip()), "blender")
        self.assertEqual(renderer_choice.backend(self.clip({"renderer": "blender"}), final=True), "blender")
        three = self.clip({"renderer": "threejs"})
        self.assertEqual(renderer_choice.backend(three), "threejs")
        self.assertEqual(renderer_choice.backend(three, reference=True), "blender-reference")
        with self.assertRaisesRegex(renderer_choice.RendererError, "commercial safeguards"):
            renderer_choice.backend(three, final=True)
        with self.assertRaisesRegex(renderer_choice.RendererError, "Blender final"):
            renderer_choice.backend(three, final=True, reference=True)
        with self.assertRaisesRegex(renderer_choice.RendererError, "only for a Three.js video"):
            renderer_choice.backend(self.clip({"renderer": "blender"}), reference=True)
        with self.assertRaisesRegex(renderer_choice.RendererError, "must be"):
            renderer_choice.backend(self.clip({"renderer": "unity"}))

    def test_threejs_segments_get_their_own_cache_keys_and_blender_keys_do_not_change(self):
        from bounce import run
        args = types.SimpleNamespace(frames=None, res="540x960", samples=8, quality=None, look=None, blur=0.0, dof=0.0, fps=24)
        blender = run.render_settings(args, 114, None)
        self.assertNotIn("renderer", blender)                                       # old cache keys stay valid
        three = run.render_settings(args, 114, None, renderer="threejs")
        self.assertEqual(three["renderer"], "threejs")
        self.assertTrue(three["threejs_build"])

    def test_capture_failures_name_their_address(self):
        html = (ROOT / "renderers" / "threejs" / "player.html").read_text(encoding="utf-8")
        self.assertIn('rel="icon" href="data:,"', html)                     # no automatic favicon request
        cap = (ROOT / "renderers" / "threejs" / "capture.mjs").read_text(encoding="utf-8")
        self.assertIn("'HTTP ' + r.status() + ': ' + r.url()", cap)         # every HTTP error still stops, with its URL
        self.assertIn("startsWith('Failed to load resource')", cap)
        self.assertIn("errors.slice(0, 5)", cap)

    def test_the_player_files_parse(self):
        node = shutil.which("node") or "/opt/node22/bin/node"
        if not os.path.exists(node):
            self.skipTest("node is not installed")
        for f in ("player.js", "capture.mjs"):
            r = subprocess.run([node, "--check", str(ROOT / "renderers" / "threejs" / f)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
