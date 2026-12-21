"""Bake v2 (bounce/core/bake_v2.py): the portable contract shared by Blender and Three.js, its v1 compatibility, validation,
determinism on the benchmark scene, path portability, the documented three.js conversion and the strict renderer choice.
No Blender, no renders, no network."""
import copy
import importlib.util
import json
import math
import os
import random
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "bounce" / "core"), str(ROOT / "bounce" / "tools")]
import bake_v2  # noqa: E402
import renderer_choice  # noqa: E402
import provenance  # noqa: E402

GOLDEN = ROOT / "tests" / "fixtures" / "bake_v2" / "blackboard_1b_seg0.v2.json"
_CACHE = {}


def bake_benchmark():
    """bounce/clips/blackboard_1b segment 0, baked exactly as story_render.py does (read-only: no face pictures drawn)."""
    if "v1" not in _CACHE:
        from bounce import run
        os.environ["SEG"] = "0"
        spec = importlib.util.spec_from_file_location("bench_story", ROOT / "bounce" / "clips" / "blackboard_1b" / "story.py")
        story = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(story)
        _CACHE["story"] = story
        _CACHE["bytes"] = run.bake_scene(story.build(0), story.FPS, 0, read_only=True)
        _CACHE["v1"] = json.loads(_CACHE["bytes"])
    return copy.deepcopy(_CACHE["v1"])


def export(v1=None):
    return bake_v2.from_v1(v1 if v1 is not None else bake_benchmark(), ROOT, clip="blackboard_1b", segment=0, first_frame=0)


def close(a, b, tol, path="$"):
    """-> None or the first place two JSON values differ (numbers within tol)."""
    if isinstance(a, dict) and isinstance(b, dict):
        if list(a) != list(b):
            return "%s: keys %s vs %s" % (path, list(a), list(b))
        for k in a:
            d = close(a[k], b[k], tol, "%s.%s" % (path, k))
            if d:
                return d
        return None
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return "%s: length %d vs %d" % (path, len(a), len(b))
        for i, (x, y) in enumerate(zip(a, b)):
            d = close(x, y, tol, "%s[%d]" % (path, i))
            if d:
                return d
        return None
    if isinstance(a, float) or isinstance(b, float):
        return None if isinstance(a, (int, float)) and isinstance(b, (int, float)) and abs(a - b) <= tol else "%s: %r vs %r" % (path, a, b)
    return None if a == b else "%s: %r vs %r" % (path, a, b)


class BenchmarkScene(unittest.TestCase):
    """The owner's benchmark: blackboard_1b segment 0, Style 02, Kai and Nora, classroom, 114 frames at 24 fps."""

    def test_the_scene_is_what_the_benchmark_plan_says(self):
        v2 = export()
        self.assertEqual(v2["timing"]["fps"], 24)
        self.assertEqual(v2["timing"]["frame_count"], 114)
        self.assertAlmostEqual(v2["timing"]["duration_s"], 4.75)
        self.assertEqual(v2["scene"]["set"], "classroom")
        self.assertEqual({n: (c["asset"], c["style"], c["rig"]) for n, c in v2["characters"].items()},
                         {"kai": ("s02:kai", "style_02", "R6-6joint"), "nora": ("s02:nora", "style_02", "R6-6joint")})

    def test_every_frame_matches_the_existing_animation_data(self):
        v1 = bake_benchmark()
        counts, bad = bake_v2.verify_against_v1(export(), v1, ROOT)
        self.assertEqual(bad, [])
        self.assertEqual(counts, dict(frames=114, timing=114, presence=114, transforms=228, joints=1368, expressions=228,
                                      camera=114, cuts=114))

    def test_same_input_gives_the_same_animation_data(self):
        from bounce import run
        story = (bake_benchmark(), _CACHE["story"])[1]
        again = run.bake_scene(story.build(0), story.FPS, 0, read_only=True)
        self.assertEqual(again, _CACHE["bytes"], "baking the same scene twice gave different bytes")
        self.assertEqual(bake_v2._dump(export()), bake_v2._dump(export()))

    def test_matches_the_recorded_golden_bake(self):
        """If this fails after an INTENDED animation change, regenerate the golden file:
        python bounce/core/bake_v2.py export <segs/0/bake.json> tests/fixtures/bake_v2/blackboard_1b_seg0.v2.json
        --clip blackboard_1b --segment 0 --first-frame 0. An unintended failure means animation changed by accident."""
        golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
        self.assertIsNone(close(export(), golden, 2e-5))     # 2e-5: joints are rounded to 5 places; libm may differ by an ulp

    def test_the_golden_bake_is_portable_and_valid(self):
        text = GOLDEN.read_text(encoding="utf-8")
        for bad in ("/home/", "/Users/", ":\\\\", "C:/", "\\\\"):
            self.assertNotIn(bad, text)
        golden = json.loads(text)
        self.assertEqual(bake_v2.validate(golden, ROOT), [])
        self.assertEqual(len(golden["textures"]), 11)


class BackwardCompatibility(unittest.TestCase):
    def test_a_v1_bake_is_read_untouched(self):
        v1 = bake_benchmark()
        self.assertIs(bake_v2.load(v1), v1)
        self.assertEqual(bake_v2.load(_CACHE["bytes"]), v1)

    def test_v2_converts_back_to_the_identical_v1_bake(self):
        v1 = bake_benchmark()
        v2 = json.loads(bake_v2._dump(export(v1)))
        self.assertEqual(json.dumps(bake_v2.load(v2)), json.dumps(v1))
        self.assertEqual(json.dumps(bake_v2.load(bake_v2._dump(v2).encode())), json.dumps(v1))

    def test_optional_v1_data_survives_the_round_trip(self):
        """Body scale, girth, cooties stage, a look override, a legacy avatar with named faces, elbows and knees."""
        v1 = bake_benchmark()
        v1["look"] = {"sat": 1.1}
        v1["actors"]["rex"] = "Builderman"
        for i, fr in enumerate(v1["frames"]):
            fr["actors"]["kai"].update(scale=0.8, girth=round(i / 113, 4), bug=1.5)
            fr["actors"]["rex"] = dict(loc=[1.0, 2.0, 0.0], yaw=0.5, joints={"Torso": [0.0, 0.0, 0.0], "Left Knee": [0.3, 0.0, 0.0]},
                                       face="smile" if i % 2 else None, vis=i > 10)
        v2 = export(v1)
        self.assertEqual(v2["characters"]["rex"]["rig"], "legacy-r6")
        back = bake_v2.to_v1(json.loads(bake_v2._dump(v2)), ROOT)          # (a real bake writes look before lighting)
        self.assertEqual(json.dumps(back, sort_keys=True), json.dumps(v1, sort_keys=True))
        self.assertEqual(bake_v2.verify_against_v1(v2, v1, ROOT)[1], [])

    def test_blender_reads_bakes_through_the_compatible_loader(self):
        src = (ROOT / "bounce" / "render" / "blender_render.py").read_text(encoding="utf-8")
        self.assertIn("bake_v2.load(", src)
        self.assertNotIn("json.load(open(bake_path))", src)

    def test_existing_v1_writers_are_unchanged(self):
        """run.py still writes v1 (the segment cache hashes those bytes, so no clip is re-rendered by this phase)."""
        self.assertNotIn("schema", bake_benchmark())


class Validation(unittest.TestCase):
    def setUp(self):
        self.v2 = json.loads(bake_v2._dump(export()))

    def problems(self, change):
        v2 = copy.deepcopy(self.v2)
        change(v2)
        return " | ".join(bake_v2.validate(v2, ROOT))

    def test_the_export_is_valid(self):
        self.assertEqual(bake_v2.validate(self.v2, ROOT), [])

    def test_structural_errors_are_refused_with_a_reason(self):
        cases = {
            "unsupported field": lambda v: v.update(shaders={}),
            "frame_count": lambda v: v["timing"].update(frame_count=200),
            "evenly spaced": lambda v: v["frames"][5].update(t=0.3),
            "never goes down": lambda v: v["frames"][50].update(cut=0),
            "finite numbers": lambda v: v["frames"][3]["cam"].update(fov=float("nan")),
            "1-170 degrees": lambda v: v["frames"][3]["cam"].update(fov=0.5),
            "equals its target": lambda v: v["frames"][3]["cam"].update(target=list(v["frames"][3]["cam"]["pos"])),
            "characters present": lambda v: v["frames"][7]["actors"].pop("nora"),
            "loc (3 numbers)": lambda v: v["frames"][7]["actors"]["kai"].update(loc=[0, 0]),
            "joints must map": lambda v: v["frames"][7]["actors"]["kai"]["joints"].update(Tail=[0, 0, 0]),
            "not an index": lambda v: v["frames"][7]["actors"]["kai"].update(face=999),
            "belongs to": lambda v: v["frames"][7]["actors"]["kai"].update(face=next(
                i for i, t in enumerate(v["textures"]) if t["character"] == "nora")),
            "unsupported field(s) wings": lambda v: v["frames"][7]["actors"]["kai"].update(wings=1),
            "scale must be": lambda v: v["frames"][7]["actors"]["kai"].update(scale=0),
            "blink": lambda v: v["textures"][0]["state"].update(blink="wink"),
            "Blender euler modes": lambda v: v["joint_order"].update(Torso="QXZ"),
        }
        for words, change in cases.items():
            self.assertIn(words, self.problems(change), words)

    def test_unknown_assets_are_refused_not_dropped(self):
        self.assertIn("not a set", self.problems(lambda v: v["scene"].update(set="moon_base")))
        self.assertIn("lighting_presets", self.problems(lambda v: v["scene"].update(lighting="neon_party")))
        self.assertIn("prop library", self.problems(lambda v: v["props"].append({"kind": "lib", "prop": "laser_sword"})))
        self.assertIn("effect 0", self.problems(lambda v: v["effects"].insert(0, {"kind": "fireworks", "t": 1.0})))
        self.assertIn("studio style", self.problems(lambda v: v["characters"]["kai"].update(asset="s99:kai")))

    def test_machine_specific_paths_are_refused(self):
        for ref in ("/home/me/OddTown/assets/x.png", "C:\\Users\\me\\x.png", "C:/Users/me/x.png", "assets/../../etc/x.png",
                    "assets\\style02\\x.png"):
            self.assertTrue(self.problems(lambda v: v["textures"][0].update(ref=ref)), ref)

    def test_missing_files_are_named_when_files_are_required(self):
        v2 = copy.deepcopy(self.v2)
        v2["characters"]["kai"]["record"] = "assets/style02/cast/nobody.json"
        self.assertIn("identity record assets/style02/cast/nobody.json is missing",
                      " | ".join(bake_v2.validate(v2, ROOT, check_files=True)))

    def test_unknown_versions_and_v1_fields_are_refused(self):
        with self.assertRaisesRegex(bake_v2.BakeError, "not supported"):
            bake_v2.load(dict(self.v2, version=3))
        with self.assertRaisesRegex(bake_v2.BakeError, "unknown bake schema"):
            bake_v2.load(dict(self.v2, schema="other"))
        v1 = bake_benchmark()
        v1["physics"] = {}
        with self.assertRaisesRegex(bake_v2.BakeError, "physics"):
            bake_v2.from_v1(v1, ROOT)
        v1 = bake_benchmark()
        v1["frames"][2]["actors"]["kai"]["glow"] = 1
        with self.assertRaisesRegex(bake_v2.BakeError, "glow"):
            bake_v2.from_v1(v1, ROOT)
        v1 = bake_benchmark()
        del v1["joint_order"]
        with self.assertRaisesRegex(bake_v2.BakeError, "bake it again"):
            bake_v2.from_v1(v1, ROOT)


class PathPortability(unittest.TestCase):
    def test_windows_and_linux_paths_become_the_same_ref(self):
        ref = "assets/style02/face_cache/kai/happy.png"
        self.assertEqual(bake_v2.portable_ref("/home/u/OddTown/" + ref, "/home/u/OddTown"), ref)
        self.assertEqual(bake_v2.portable_ref("C:\\Users\\u\\OddTown\\" + ref.replace("/", "\\"), "C:\\Users\\u\\OddTown"), ref)
        self.assertEqual(bake_v2.portable_ref("c:/users/u/oddtown/" + ref, "C:\\Users\\u\\OddTown"), ref)
        self.assertEqual(bake_v2.portable_ref(ref, "/anywhere"), ref)

    def test_paths_outside_the_project_are_refused(self):
        for path, root in (("/tmp/kai.png", "/home/u/OddTown"), ("D:\\faces\\kai.png", "C:\\OddTown"),
                           ("/home/u/OddTown2/x.png", "/home/u/OddTown"), ("../x.png", "/home/u/OddTown")):
            with self.assertRaises(bake_v2.BakeError):
                bake_v2.portable_ref(path, root)

    def test_refs_resolve_under_this_machines_checkout(self):
        other = Path(tempfile.mkdtemp())
        self.addCleanup(__import__("shutil").rmtree, other, True)
        v2 = json.loads(GOLDEN.read_text(encoding="utf-8"))
        with mock.patch.object(bake_v2, "validate", return_value=[]):
            v1 = bake_v2.to_v1(v2, other)
        face = v1["frames"][0]["actors"]["kai"]["face"]
        self.assertTrue(os.path.isabs(face))
        self.assertEqual(Path(face), other.joinpath(*v2["textures"][0]["ref"].split("/")))

    def test_converted_faces_still_meet_the_commercial_face_rule(self):
        """v2 -> v1 puts every face back under assets/style02/face_cache, where provenance.check_generated_face and the
        renderer's commercial gate still verify each picture (Phase 0 safeguard)."""
        v1 = bake_v2.to_v1(json.loads(GOLDEN.read_text(encoding="utf-8")), ROOT)
        cache = (ROOT / "assets" / "style02" / "face_cache").resolve()
        faces = {st["face"] for fr in v1["frames"] for st in fr["actors"].values()}
        self.assertTrue(all(cache in Path(f).resolve().parents for f in faces))
        man = provenance.Manifest()
        self.assertEqual([provenance.check_actor(man, a) for a in v1["actors"].values()],
                         [provenance.check_actor(man, a) for a in bake_benchmark()["actors"].values()])


class ThreeJsConversion(unittest.TestCase):
    """The documented Blender (Z-up) -> three.js (Y-up) conversion, checked numerically."""

    @staticmethod
    def rot(q, v):
        w, x, y, z = q
        p = (0.0,) + tuple(v)
        r = bake_v2._qmul(bake_v2._qmul(q, p), (w, -x, -y, -z))
        return r[1:]

    @staticmethod
    def three_euler(e, order):
        """three.js Euler(order): matrix = R_order[0] * R_order[1] * R_order[2] (three.js Matrix4.makeRotationFromEuler)."""
        q = (1.0, 0.0, 0.0, 0.0)
        for axis in order:
            q = bake_v2._qmul(q, bake_v2._qaxis(axis, e["XYZ".index(axis)]))
        return q

    def test_euler_orders_map_as_documented(self):
        rng = random.Random(7)
        for _ in range(200):
            e = [rng.uniform(-3, 3) for _ in range(3)]
            for blender, three in bake_v2.THREEJS["euler_order"].items():
                a, b = bake_v2.euler_quat(e, blender), self.three_euler(e, three)
                v = (0.3, -1.2, 2.0)
                for x, y in zip(self.rot(a, v), self.rot(b, v)):
                    self.assertAlmostEqual(x, y, places=9)

    def test_rotations_and_positions_convert_consistently(self):
        rng = random.Random(3)
        for _ in range(100):
            q = bake_v2.euler_quat([rng.uniform(-3, 3) for _ in range(3)], "XZY")
            v = [rng.uniform(-5, 5) for _ in range(3)]
            left = bake_v2.to_threejs_vec(self.rot(q, v))
            right = self.rot(bake_v2.to_threejs_quat(q), bake_v2.to_threejs_vec(v))
            for x, y in zip(left, right):
                self.assertAlmostEqual(x, y, places=9)
        self.assertEqual(bake_v2.to_threejs_vec((1, 2, 3)), (1, 3, -2))

    def test_the_camera_looks_at_its_target_upright(self):
        v2 = json.loads(GOLDEN.read_text(encoding="utf-8"))
        for fr in v2["frames"]:
            c = fr["cam"]
            q = bake_v2.camera_quat(c["pos"], c["target"], 0.0)
            look = self.rot(q, (0, 0, -1))
            d = [t - p for p, t in zip(c["pos"], c["target"])]
            n = math.sqrt(sum(x * x for x in d))
            for x, y in zip(look, d):
                self.assertAlmostEqual(x, y / n, places=9)
            self.assertGreater(self.rot(q, (0, 1, 0))[2], 0.0)          # the picture's up points up in the world
            self.assertAlmostEqual(self.rot(q, (1, 0, 0))[2], 0.0, places=9)   # no roll

    def test_the_threejs_camera_aims_at_the_converted_target_with_roll_kept(self):
        """A three.js PerspectiveCamera looks along its local -Z with local +Y up, like Blender's camera, so its quaternion
        is C q (not C q C^-1). Checked on all 114 benchmark frames from the converted frame records themselves."""
        v2 = json.loads(GOLDEN.read_text(encoding="utf-8"))
        rolls = set()
        for i, fr in enumerate(v2["frames"]):
            c = fr["cam"]
            f = bake_v2.threejs_frame(v2, i)["camera"]
            x, y, z, w = f["quaternion"]
            q = (w, x, y, z)
            d = [t - p for p, t in zip(bake_v2.to_threejs_vec(c["target"]), f["position"])]
            d = [-v for v in d]
            n = math.sqrt(sum(v * v for v in d))
            for a, b in zip(self.rot(q, (0, 0, -1)), d):                 # local -Z points at the converted target
                self.assertAlmostEqual(a, b / n, places=6)
            bq = bake_v2.camera_quat(c["pos"], c["target"], c["roll"])
            for local in ((0, 1, 0), (1, 0, 0)):                          # picture up and right = Blender's, converted
                for a, b in zip(self.rot(q, local), bake_v2.to_threejs_vec(self.rot(bq, local))):
                    self.assertAlmostEqual(a, b, places=6)
            flat = bake_v2.to_threejs_camera_quat(bake_v2.camera_quat(c["pos"], c["target"], 0.0))
            up0, right0, up = self.rot(flat, (0, 1, 0)), self.rot(flat, (1, 0, 0)), self.rot(q, (0, 1, 0))
            roll = math.degrees(math.atan2(-sum(a * b for a, b in zip(up, right0)), sum(a * b for a, b in zip(up, up0))))
            self.assertAlmostEqual(roll, c["roll"], places=4)              # roll about the view axis is preserved
            if c["roll"] == 0:
                self.assertGreater(up[1], 0.0)                              # upright picture: local +Y points up (+Y)
                self.assertAlmostEqual(self.rot(q, (1, 0, 0))[1], 0.0, places=6)
            rolls.add(round(c["roll"], 3))
        self.assertEqual(len(v2["frames"]), 114)
        self.assertGreater(len(rolls), 1)                                   # the benchmark really exercises roll

    def test_the_old_camera_conversion_was_wrong(self):
        c = json.loads(GOLDEN.read_text(encoding="utf-8"))["frames"][0]["cam"]
        q = bake_v2.camera_quat(c["pos"], c["target"], c["roll"])
        d = bake_v2.to_threejs_vec([t - p for p, t in zip(c["pos"], c["target"])])
        n = math.sqrt(sum(v * v for v in d))
        wrong = self.rot(bake_v2.to_threejs_quat(q), (0, 0, -1))
        self.assertGreater(max(abs(a - b / n) for a, b in zip(wrong, d)), 0.1)

    def test_actor_and_joint_conversion_is_unchanged(self):
        """Actors and joints keep C q C^-1; pinned against the Phase 1B values for frames 1, 57 and 114."""
        v2 = json.loads(GOLDEN.read_text(encoding="utf-8"))
        for i in (0, 56, 113):
            f = bake_v2.threejs_frame(v2, i)
            fr = v2["frames"][i]
            for n, st in fr["actors"].items():
                self.assertEqual(f["actors"][n]["quaternion"],
                                 bake_v2._xyzw(bake_v2.to_threejs_quat(bake_v2._qaxis("Z", st["yaw"]))))
                for part, e in st["joints"].items():
                    key = "joint_" + part.replace(" ", "_")
                    if key in f["actors"][n]["joints"]:
                        self.assertEqual(f["actors"][n]["joints"][key], bake_v2._xyzw(bake_v2.to_threejs_quat(
                            bake_v2.euler_quat(e, v2["joint_order"].get(part, "XYZ")))))
        pinned = json.loads((ROOT / "tests" / "fixtures" / "bake_v2" / "threejs_actor_pins.json").read_text(encoding="utf-8"))
        for i, actors in pinned.items():
            self.assertEqual(bake_v2.threejs_frame(v2, int(i))["actors"], actors)

    def test_lens_shift_maps_to_set_view_offset(self):
        """Blender's view window (sensor_fit VERTICAL, BKE_camera_params_compute_viewplane) and three.js's
        PerspectiveCamera.updateProjectionMatrix with setViewOffset give the same window for every benchmark shift."""
        v2 = json.loads(GOLDEN.read_text(encoding="utf-8"))
        shifts = {(f["cam"]["sx"], f["cam"]["sy"]) for f in v2["frames"]} | {(0.13, -0.2), (-0.31, 0.07)}
        for (sx, sy), (w, h) in [(s, r) for s in shifts for r in ((540, 960), (1080, 1920), (1920, 1080))]:
            fov, near = 45.0, 0.1
            # Blender: window height in clip units = 2 near tan(fov/2) (vertical fit); shift moves it by shift * viewfac
            height = 2 * near * math.tan(math.radians(fov) / 2)
            pix = height / h                                  # one pixel; viewfac = winy (VERTICAL)
            b_left, b_bottom = -0.5 * w * pix + sx * h * pix, -0.5 * h * pix + sy * h * pix
            # three.js (r187 updateProjectionMatrix): top = near tan(fov/2); left = -0.5 width; view offset in pixels
            x, y = bake_v2.threejs_view_offset((sx, sy), w, h)
            top = near * math.tan(math.radians(fov) / 2)
            t_h, t_w = 2 * top, 2 * top * (w / h)
            left = -0.5 * t_w + x * t_w / w
            top -= y * t_h / h
            self.assertAlmostEqual(left, b_left, places=12)
            self.assertAlmostEqual(top - t_h, b_bottom, places=12)
        self.assertEqual(bake_v2.threejs_view_offset((0.0, 0.0), 540, 960), [0.0, -0.0])

    def test_the_threejs_command_writes_every_frame(self):
        out = Path(tempfile.mkdtemp()) / "frames.json"
        self.addCleanup(__import__("shutil").rmtree, out.parent, True)
        self.assertEqual(bake_v2.main(["threejs", str(GOLDEN), str(out)]), 0)
        data = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual((data["frame_count"], len(data["frames"]), data["fps"]), (114, 114, 24))
        v2 = json.loads(GOLDEN.read_text(encoding="utf-8"))
        for i in (0, 39, 79, 113):
            self.assertEqual(data["frames"][i], json.loads(json.dumps(bake_v2.threejs_frame(v2, i))))
        a = out.read_bytes()
        self.assertEqual(bake_v2.main(["threejs", str(GOLDEN), str(out)]), 0)
        self.assertEqual(out.read_bytes(), a)                               # deterministic

    def test_threejs_frames_are_converted_one_at_a_time(self):
        v2 = json.loads(GOLDEN.read_text(encoding="utf-8"))
        f = bake_v2.threejs_frame(v2, 0)
        self.assertEqual(f["frame"], 1)
        self.assertEqual(set(f["actors"]["kai"]["joints"]), {"joint_Torso", "joint_Head", "joint_Left_Arm", "joint_Right_Arm",
                                                            "joint_Left_Leg", "joint_Right_Leg"})
        kai = v2["frames"][0]["actors"]["kai"]["loc"]
        self.assertEqual(f["actors"]["kai"]["position"], [round(kai[0], 7), round(kai[2], 7), round(-kai[1], 7)])
        self.assertEqual(f["camera"]["fov"], v2["frames"][0]["cam"]["fov"])


class RendererChoice(unittest.TestCase):
    def clip(self, project=None, plan=None, raw_project=None):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(__import__("shutil").rmtree, d, True)
        if raw_project is not None:
            (d / "project.json").write_text(raw_project, encoding="utf-8")
        elif project is not None:
            (d / "project.json").write_text(json.dumps(project), encoding="utf-8")
        if plan is not None:
            (d / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
        (d / "story.py").write_text("raise SystemExit('story must not be built')\n", encoding="utf-8")
        return d

    def test_default_named_and_plan_only(self):
        self.assertEqual(renderer_choice.project_renderer(self.clip())[0], "blender")
        self.assertEqual(renderer_choice.project_renderer(self.clip({"renderer": "ThreeJS "}))[0], "threejs")
        self.assertEqual(renderer_choice.project_renderer(self.clip(plan={"renderer": "threejs"}))[0], "threejs")
        self.assertEqual(renderer_choice.project_renderer(self.clip({"renderer": "blender"}, {"renderer": "blender"}))[0], "blender")

    def test_malformed_or_conflicting_metadata_never_picks_a_renderer(self):
        for kw, words in ((dict(project={"renderer": "threejs"}, plan={"renderer": "blender"}), "make both files agree"),
                          (dict(project={"renderer": "blender"}, plan={"renderer": "threejs"}), "make both files agree"),
                          (dict(raw_project='{"renderer": "threejs",'), "cannot be read"),
                          (dict(raw_project='["threejs"]'), "not a JSON object"),
                          (dict(project={"renderer": ["threejs"]}), "must be"),
                          (dict(project={"renderer": ""}), "must be"),
                          (dict(project={"renderer": "unity"}), "must be")):
            with self.assertRaisesRegex(renderer_choice.RendererError, words):
                renderer_choice.project_renderer(self.clip(**kw))

    def test_make_video_stops_on_bad_metadata_instead_of_using_blender(self):
        import make_video
        clip = self.clip(raw_project="{oops")
        args = mock.Mock(name="x", list_changes=False, blender_reference=False)
        args.name = "x"
        with mock.patch.object(make_video, "clip_dir", return_value=str(clip)):
            with self.assertRaisesRegex(SystemExit, "cannot be read"):
                make_video._require_blender_renderer(args)
            args.list_changes = True
            with self.assertRaisesRegex(SystemExit, "cannot be read"):
                make_video._require_blender_renderer(args)

    def test_story_render_refuses_a_threejs_video_without_the_users_reference_ask(self):
        from bounce.tools import story_render
        clip = self.clip({"renderer": "threejs"})
        with mock.patch("sys.stderr"), self.assertRaises(SystemExit):
            story_render.main([str(clip), "--res", "540x960"])
        with self.assertRaisesRegex(renderer_choice.RendererError, "Blender final"):
            renderer_choice.require_blender(clip, final=True, reference=True)
        self.assertEqual(renderer_choice.require_blender(clip, reference=True), "blender-reference")
        bad = self.clip({"renderer": "blender"}, {"renderer": "threejs"})
        with mock.patch("sys.stderr"), self.assertRaises(SystemExit):
            story_render.main([str(bad), "--list-changes"])

    def test_bounce_run_refuses_a_threejs_scene(self):
        from bounce import run
        clip = self.clip({"renderer": "threejs"})
        with mock.patch.object(sys, "argv", ["run.py", str(clip / "story.py")]):
            with self.assertRaisesRegex(SystemExit, "Three.js video"):
                run.main()

    def test_every_existing_clip_still_renders_with_blender(self):
        for clip in sorted((ROOT / "bounce" / "clips").iterdir()):
            meta = clip / "project.json"
            if meta.is_file() and json.loads(meta.read_text(encoding="utf-8")).get("benchmark"):
                continue                     # a renderer benchmark (Phase 3A romance close-up), never a video for publishing
            if clip.is_dir():
                self.assertEqual(renderer_choice.project_renderer(clip)[0], "blender", clip.name)


if __name__ == "__main__":
    unittest.main()
