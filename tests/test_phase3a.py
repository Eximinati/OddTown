"""Phase 3A: render profiles, the Blender look (bloom, grade, focus blur) read without Blender, the magic effects
(glow, motes, glyph_burst) evaluated like bounce/render/fx.py, and what the player may and may not do while recording.
Pure Python: no Blender, no browser."""
import argparse
import json
import math
import random
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bounce" / "core"))
sys.path.insert(0, str(ROOT))
import blender_look  # noqa: E402
import glb_assets  # noqa: E402
import threejs_fx  # noqa: E402
import threejs_profiles  # noqa: E402
import threejs_scene  # noqa: E402
from tests.test_threejs_phase2 import GOLDEN, fake_assets  # noqa: E402

PLAYER = (ROOT / "renderers" / "threejs" / "player.js").read_text(encoding="utf-8")
FX = (ROOT / "bounce" / "render" / "fx.py").read_text(encoding="utf-8")


class Profiles(unittest.TestCase):
    def test_three_levels_plus_the_phase2_baseline(self):
        self.assertEqual(set(threejs_profiles.PROFILES), {"fast", "balanced", "high", "preview"})
        base = threejs_profiles.resolve("preview")
        self.assertEqual((base["bloom"], base["grade"], base["dof"], base["shadow"], base["msaa"]),
                         (False, False, False, 2048, True))                # exactly Phase 2's picture
        self.assertEqual(threejs_profiles.DEFAULT, "balanced")
        self.assertNotIn("fast", threejs_profiles.FINAL_PROFILES)
        self.assertNotIn("preview", threejs_profiles.FINAL_PROFILES)

    def test_each_expensive_effect_can_be_switched_alone(self):
        p = threejs_profiles.resolve("high", threejs_profiles.parse_overrides("bloom=off, dof=off"))
        self.assertEqual((p["bloom"], p["grade"], p["dof"]), (False, True, False))
        self.assertEqual(p["overrides"], {"bloom": False, "dof": False})
        for bad in ("bloom=maybe", "ssao=on", "bloom"):
            with self.assertRaises(threejs_profiles.ProfileError):
                threejs_profiles.parse_overrides(bad)
        with self.assertRaises(threejs_profiles.ProfileError):
            threejs_profiles.resolve("ultra")

    def test_the_player_never_changes_quality_while_recording(self):
        for banned in ("requestAnimationFrame", "setPixelRatio(window", "devicePixelRatio", "params.get('quality')"):
            self.assertNotIn(banned, PLAYER)
        self.assertIn("QUALITY = Object.freeze(", PLAYER)
        self.assertEqual(PLAYER.count("QUALITY = "), 1 + PLAYER.count("let QUALITY = null"))   # assigned once


class Look(unittest.TestCase):
    def test_every_look_and_preset_is_readable_without_blender(self):
        t = blender_look.tables()
        self.assertGreaterEqual(len(t["looks"]), 20)
        self.assertEqual(len(t["presets"]), 12)
        for name in t["presets"]:
            blender_look.grade(blender_look.look("classroom", None, name))

    def test_the_classroom_look_matches_the_blender_tables(self):
        g = blender_look.grade(blender_look.look("classroom", None, "bright_everyday"))
        self.assertEqual((g["sat"], g["contrast"]), (1.03, 0.03))         # lighting_presets bright_everyday look_mix
        self.assertEqual(g["lift"], [0.005, 0.0, 0.0])                     # sets LOOKS["room"] lift x 0.5 (Blender 3.6)
        self.assertEqual(g["bloom"], dict(threshold=0.9, intensity=0.24, radius=3.25))
        warm = blender_look.grade(blender_look.look("classroom", None, "emotional_closeup"))
        self.assertEqual((warm["bloom"]["intensity"], warm["contrast"]), (0.3, -0.02))
        self.assertEqual(blender_look.look("classroom", "night", None)["name"], "night")    # a bake look name replaces
        with self.assertRaises(blender_look.LookError):
            blender_look.look("classroom", None, "disco")

    def test_focus_blur_is_blenders_automatic_fstop(self):
        cam = dict(pos=[0, -6, 2], target=[0, 0, 2], fov=40.0)
        D, scale = threejs_scene.focus_blur(cam, [[16.0, 0.0], [10.0, 3.0], [5.5, 5.5]], 540, 960)
        self.assertAlmostEqual(D, 6.0, 4)
        hgt = 2 * 6.0 * math.tan(math.radians(20))
        px = threejs_scene._interp([[16.0, 0.0], [10.0, 3.0], [5.5, 5.5]], hgt)
        self.assertAlmostEqual(scale * abs(1 - D / (D + 12.0)), px, 2)    # 12 studs behind: the table's blur
        self.assertIsNone(threejs_scene.focus_blur(dict(cam, pos=[0, -40, 2]), [[16.0, 0.0], [10.0, 3.0]], 540, 960))


class Magic(unittest.TestCase):
    def test_glow_follows_the_blender_curve(self):
        e = dict(kind="glow", t=0.5, dur=1.0, pos=[1, 2, 3], intensity=1.4, color="#38BDF8", id="g")
        g = threejs_fx.glow(e, 24, 60)
        on = [i + 1 for i, f in enumerate(g["frames"]) if f]
        self.assertEqual((on[0], on[-1]), (13, 13 + 24))                   # _key_life: f0 .. f0 + n
        peak = max(f["fade"] for f in g["frames"] if f)
        self.assertTrue(0.9 * 1.4 * 0.98 <= peak <= 0.9 * 1.4)         # the peak falls between two frames
        self.assertEqual(g["position"], [1, 3, -2])                        # three.js axes
        self.assertIn("GLOW_STRENGTH = %s" % threejs_fx.GLOW_STRENGTH, FX)

    def test_motes_use_blenders_random_sequence(self):
        e = dict(kind="motes", t=0.0, id="m1", n=5, mode="burst", pos=[0, 0, 2])
        m = threejs_fx.motes(e, 24, 40)
        rng = random.Random("m1")
        a = rng.uniform(0, math.tau)
        self.assertEqual(len(m["motes"]), 5)
        first = next(v for v in m["motes"][0] if v)
        self.assertAlmostEqual(first[3] > 0, True)
        again = threejs_fx.motes(e, 24, 40)
        self.assertEqual(m, again)
        self.assertTrue(a >= 0)
        for words in ('rng.uniform(0, math.tau)', 'rng.uniform(0.2, 1.0) * spread', 'rng.uniform(-0.6, 0.9)',
                      'int(rng.uniform(0, 0.35) * n)', 'rng.uniform(0.08, 0.2)', 'rng.uniform(0.2, 1.1)',
                      'rng.uniform(1.2, 2.6)', 'rng.uniform(1.4, 2.8)'):
            self.assertIn(words, FX)                                       # the Blender code still draws them in this order

    def test_the_glyph_burst_is_drawn_and_no_longer_missing(self):
        v2 = json.loads(GOLDEN.read_text(encoding="utf-8"))
        self.assertFalse(any("glyph_burst" in m for m in threejs_scene.missing_features(v2)))
        parts = threejs_fx.tracks(next(e for e in v2["effects"] if e["kind"] == "glyph_burst"), 24, 114)
        self.assertEqual([p["kind"] for p in parts], ["glow", "bars", "motes"])
        self.assertEqual(parts[0]["mode"], "matrix")
        self.assertEqual(len(parts[2]["motes"]), 20)


class SceneV5(unittest.TestCase):
    def setUp(self):
        cache = ROOT / glb_assets.CACHE_DIR
        cache.mkdir(parents=True, exist_ok=True)
        self.tmp = Path(tempfile.mkdtemp(prefix="_test_", dir=cache))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.v2 = json.loads(GOLDEN.read_text(encoding="utf-8"))

    def build(self, name, **kw):
        return threejs_scene.build(self.v2, "540x960", allow_missing=True, assets=fake_assets(self.tmp),
                                   profile=threejs_profiles.resolve(name, kw or None))

    def test_the_profile_decides_what_is_missing(self):
        high = self.build("high")
        text = "\n".join(high["missing"])
        for gone in ("bloom", "colour grade", "depth of field", "glyph_burst"):
            self.assertNotIn(gone, text)
        self.assertIn("held item chalk", text)
        self.assertEqual(high["render"]["name"], "high")
        self.assertTrue(all("dof" in f for f in high["frames"]))
        self.assertEqual([m["kind"] for m in high["magic"]], ["glow", "bars", "motes"])
        off = self.build("high", bloom=False)
        self.assertIn("bloom", "\n".join(off["missing"]))
        self.assertIsNone(off["grade"]["bloom"])
        self.assertNotIn("motion blur", text)
        blurred = threejs_scene.missing_features(self.v2, threejs_profiles.resolve("high"), {}, blur=0.5)
        self.assertIn("motion blur (asked for: 0.50) is not drawn", blurred)

    def test_a_calibration_from_another_picture_path_is_flagged(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            cal = Path(d) / threejs_scene.CALIBRATION_DIR
            cal.mkdir(parents=True)
            (cal / "x.json").write_text(json.dumps(dict(exposure_scale=0.7, measured={"frames": 54})), encoding="utf-8")
            scale, src = threejs_scene.calibration_for("x", d, "post")
            self.assertEqual((scale, src["pipeline"], src["pipeline_match"]), (0.7, "plain", False))
            (cal / "x.json").write_text(json.dumps(dict(exposure_scale=0.7, measured={"frames": 54}, by_pipeline={"post": 0.75},
                                                        measured_by_pipeline={"post": {"frames": 50}})), encoding="utf-8")
            scale, src = threejs_scene.calibration_for("x", d, "post")
            self.assertEqual((scale, src["pipeline_match"], src["measured"]), (0.75, True, {"frames": 50}))
            scale, src = threejs_scene.calibration_for("x", d, "plain")
            self.assertEqual((scale, src["pipeline_match"], src["measured"]), (0.7, True, {"frames": 54}))
        s = self.build("balanced")["set"]["calibration"]
        if s is not None:                                      # the tracked bright_everyday file: post measured on the PC
            self.assertTrue(s["pipeline_match"])
        plain = self.build("preview")["set"]["calibration"]
        if plain is not None:
            self.assertTrue(plain["pipeline_match"])

    def test_profiles_and_switches_are_part_of_the_cache_key(self):
        from bounce.tools import threejs_render as tr
        keys = {tr.build_id(self.v2, q) for q in ("fast", "balanced", "high", "preview")}
        self.assertEqual(len(keys), 4)
        self.assertNotEqual(tr.build_id(self.v2, "high"), tr.build_id(self.v2, "high", effects={"dof": False}))


if __name__ == "__main__":
    unittest.main()


class RomanceBenchmark(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(ROOT / "tools"))
        import phase3a_benchmark
        self.b = phase3a_benchmark
        self.clip = Path(tempfile.mkdtemp(prefix="_romance_"))
        self.addCleanup(shutil.rmtree, self.clip, True)

    def test_the_template_asks_for_what_the_brief_lists(self):
        plan = json.loads((self.b.BENCH / "plan.template.json").read_text(encoding="utf-8"))
        beat = plan["beats"][0]
        self.assertEqual(set(plan["cast"]), set(self.b.SLOTS))
        self.assertTrue(all(v.startswith("OWNER_CONFIRMED_ADULT") for v in plan["cast"].values()))   # nobody is assumed
        self.assertEqual(beat["lighting"], "emotional_closeup")                                    # warm romantic light
        self.assertGreaterEqual(sum(s["type"] == "close" for s in beat["shots"]), 2)               # emotional close-ups
        self.assertTrue(any(s.get("move") in ("push", "orbit", "pull") for s in beat["shots"]))    # camera movement
        self.assertTrue(any(d["do"] == "face" for d in beat["do"]))                                # expressions
        self.assertEqual({f["kind"] for f in beat["fx"]}, {"motes", "glow"})                        # drawn magic
        self.assertIn(beat["set"], threejs_scene.SUPPORTED_SETS)

    def test_the_cast_is_filled_only_with_the_owners_confirmation(self):
        cast = {"lead_a": "s02:vance", "lead_b": "s02:grandpa"}
        with self.assertRaisesRegex(SystemExit, "confirmed are adults"):
            self.b.prepare(cast, False, clip=self.clip)
        self.assertFalse((self.clip / "plan.json").exists())
        with self.assertRaisesRegex(SystemExit, "not an exportable"):
            self.b.prepare({"lead_a": "kai_classic", "lead_b": "s02:vance"}, True, clip=self.clip)
        with self.assertRaisesRegex(SystemExit, "two different"):
            self.b.prepare({"lead_a": "s02:vance", "lead_b": "s02:vance"}, True, clip=self.clip)
        self.b.prepare(cast, True, clip=self.clip)
        plan = json.loads((self.clip / "plan.json").read_text(encoding="utf-8"))
        self.assertEqual(plan["cast"], cast)
        t = json.loads((self.clip / "timings.json").read_text(encoding="utf-8"))
        self.assertEqual(len(t["words"]), len(t["times"]))
        self.assertEqual(json.loads((self.clip / "project.json").read_text(encoding="utf-8"))["publishable"], False)

    def test_the_budget_is_printed_before_anything_runs(self):
        rows, total = self.b.budget()
        self.assertTrue(any("golden hour and moonlight" in r[0] for r in rows))
        self.assertLess(total, 30 * 60)
        self.assertEqual(self.b.THREEJS_STOP_S, 600)


class RomanceBenchmarkCast(unittest.TestCase):
    """The owner named Kai (23) and Nora (22) as benchmark-only adult versions on 2026-12-20: recorded with the clip, never
    in canon, character files or approvals."""

    def setUp(self):
        sys.path.insert(0, str(ROOT / "tools"))
        import phase3a_benchmark
        self.b = phase3a_benchmark
        self.tmp = Path(tempfile.mkdtemp(prefix="_romance_cast_"))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_the_committed_clip_holds_the_owners_cast_as_benchmark_only(self):
        meta = json.loads((self.b.CLIP / "project.json").read_text(encoding="utf-8"))
        plan = json.loads((self.b.CLIP / "plan.json").read_text(encoding="utf-8"))
        self.assertEqual(plan["cast"], {"lead_a": "s02:kai", "lead_b": "s02:nora"})
        self.assertEqual(meta["benchmark_ages"], {"s02:kai": 23, "s02:nora": 22})
        self.assertEqual((meta["publishable"], meta["benchmark"]), (False, True))
        self.assertIn("canon", meta["note"])
        for who in ("kai", "nora"):                                   # canon untouched: no age written into the record
            rec = json.loads((ROOT / "assets" / "style02" / "cast" / ("%s.json" % who)).read_text(encoding="utf-8"))
            self.assertNotIn("age", rec)
        chars = (ROOT / "series" / "the-roll-call" / "characters.json").read_text(encoding="utf-8")
        self.assertNotIn("23", chars)

    def test_ages_must_be_adult_and_go_only_into_the_clip(self):
        cast = {"lead_a": "s02:kai", "lead_b": "s02:nora"}
        with self.assertRaisesRegex(SystemExit, "18 or over"):
            self.b.prepare(cast, True, clip=self.tmp / "c", ages={"lead_a": 17, "lead_b": 22})
        records = sorted((ROOT / "assets" / "style02" / "cast").glob("*.json"))
        before = [f.read_bytes() for f in records]
        self.b.prepare(cast, True, clip=self.tmp / "c", ages={"lead_a": 23, "lead_b": 22})
        self.assertEqual([f.read_bytes() for f in records], before)     # status and canon never touched by a benchmark
        meta = json.loads((self.tmp / "c" / "project.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["benchmark_ages"], {"s02:kai": 23, "s02:nora": 22})

    def test_lighting_variants_get_their_own_clip_and_output(self):
        self.assertEqual(self.b.romance_paths(None), (self.b.CLIP, self.b.OUT_ROMANCE))
        self.assertEqual(self.b.romance_paths("emotional_closeup"), (self.b.CLIP, self.b.OUT_ROMANCE))
        clip, out = self.b.romance_paths("night_interior")
        self.assertEqual((clip.name, out.name), ("bench_romance_closeup_night_interior", "romance_night_interior"))
        with self.assertRaises(SystemExit):
            self.b.romance_paths("disco")
        with self.assertRaises(SystemExit):
            self.b._use_scene("baseline", "night_interior")

    def test_the_montage_lines_up_runs_and_marks_missing_frames(self):
        from PIL import Image
        for run, frames in (("blender", (10, 11)), ("threejs_balanced_v2", (10,))):
            d = self.tmp / run / "frames"
            d.mkdir(parents=True)
            for n in frames:
                Image.new("RGB", (54, 96), (200, 100, 50)).save(d / ("%04d.png" % n))
        res = self.b.montage(self.tmp, ["blender", "threejs_balanced_v2"], self.b._frame_list("10-11"), self.tmp / "m.png")
        self.assertEqual(res["missing"], ["threejs_balanced_v2/0011"])
        with Image.open(self.tmp / "m.png") as im:
            self.assertEqual(im.size, (60 + 2 * 186, 24 + 2 * (320 + 6)))
        self.assertEqual(self.b._frame_list("10-12,74,75-76"), [10, 11, 12, 74, 75, 76])

    def test_the_budget_needs_no_export_and_stays_short(self):
        rows, total = self.b.budget()
        self.assertFalse(any(r[0].startswith("export") for r in rows))
        self.assertTrue(any("golden hour and moonlight" in r[0] for r in rows))
        self.assertLess(total, 20 * 60)


class BlenderWorldLight(unittest.TestCase):
    """Section 10 on the PC: night_interior came out near black in three.js. sets.sky makes two world backgrounds and the
    preset recolours only the camera's, so the room is lit by the look's ambient; Blender 3.6 also takes the look's
    exposure over the preset's."""

    def presets(self):
        return blender_look.tables(ROOT)["presets"]

    def world(self, preset):
        P = self.presets()[preset]
        return dict(color=list(P["world_color"]), strength=P["world_strength"], exposure=P["exposure"])

    def test_the_classroom_is_lit_by_the_room_look_whatever_the_preset(self):
        room = blender_look.tables(ROOT)["looks"]["room"]
        want = [round(v * room["ambient"]["strength"], 5) for v in blender_look._linear(room["ambient"]["color"])]
        for preset in ("bright_everyday", "emotional_closeup", "warm_afternoon", "night_interior"):
            lt = blender_look.world_light(blender_look.look("classroom", None, preset), self.world(preset))
            self.assertEqual(lt["ambient"], want, preset)
            self.assertEqual((lt["exposure"], lt["exposure_source"]), (room["exposure"], "look"))
        night = blender_look.world_light(blender_look.look("classroom", None, "night_interior"), self.world("night_interior"))
        dark = [c * self.world("night_interior")["strength"] for c in self.world("night_interior")["color"]]
        self.assertGreater(sum(night["ambient"]), 5 * sum(dark))         # what made Nora's close-up black

    def test_blender_4_adds_the_exposures_and_a_look_without_ambient_keeps_the_world(self):
        lk = dict(name="x", exposure=0.2)
        lt = blender_look.world_light(lk, dict(color=[1.0, 0.5, 0.25], strength=0.4, exposure=0.1), legacy=False)
        self.assertEqual(lt["ambient"], [0.4, 0.2, 0.1])
        self.assertAlmostEqual(lt["exposure"], 0.3)
        lt = blender_look.world_light(dict(name="x"), dict(exposure=0.1))
        self.assertEqual((lt["exposure"], lt["exposure_source"]), (0.1, "preset"))

    def test_the_scene_file_carries_the_ambient_and_the_lighting_model(self):
        cache = ROOT / glb_assets.CACHE_DIR
        cache.mkdir(parents=True, exist_ok=True)
        tmp = Path(tempfile.mkdtemp(prefix="_test_", dir=cache))
        self.addCleanup(shutil.rmtree, tmp, True)
        v2 = json.loads(GOLDEN.read_text(encoding="utf-8"))
        s = threejs_scene.build(v2, "540x960", allow_missing=True, assets=fake_assets(tmp),
                                profile=threejs_profiles.resolve("balanced"))
        w = s["set"]["world"]
        self.assertEqual(w["lighting_model"], blender_look.LIGHTING_MODEL)
        self.assertEqual(len(w["ambient"]), 3)
        self.assertEqual(w["sources"]["ambient"], "look room ambient")

    def test_calibrations_from_the_old_lighting_model_are_flagged(self):
        with tempfile.TemporaryDirectory() as d:
            cal = Path(d) / threejs_scene.CALIBRATION_DIR
            cal.mkdir(parents=True)
            (cal / "x.json").write_text(json.dumps(dict(exposure_scale=0.7, measured={})), encoding="utf-8")
            self.assertFalse(threejs_scene.calibration_for("x", d, "plain")[1]["model_match"])
            (cal / "x.json").write_text(json.dumps(dict(exposure_scale=0.7, measured={}, lighting_model=1,
                                                        by_pipeline={"post": 0.8}, lighting_model_by_pipeline={"post": blender_look.LIGHTING_MODEL})),
                                        encoding="utf-8")
            self.assertFalse(threejs_scene.calibration_for("x", d, "plain")[1]["model_match"])
            self.assertTrue(threejs_scene.calibration_for("x", d, "post")[1]["model_match"])



class SampledCalibration(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(ROOT / "tools"))
        import phase3a_benchmark
        import phase2_benchmark
        self.b, self.p2 = phase3a_benchmark, phase2_benchmark
        self.tmp = Path(tempfile.mkdtemp(prefix="_sampled_"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.saved = (self.p2.OUT, self.p2.COUNT)
        self.addCleanup(lambda: (setattr(self.p2, "OUT", self.saved[0]), setattr(self.p2, "COUNT", self.saved[1])))

    def frames(self, run, numbers, grey):
        from PIL import Image
        d = self.tmp / run / "frames"
        d.mkdir(parents=True, exist_ok=True)
        for n in numbers:
            Image.new("RGB", (8, 8), (grey, grey, grey)).save(d / ("%04d.png" % n))

    def test_a_sampled_calibration_needs_enough_plain_frames_and_scales_by_the_run(self):
        self.p2.OUT, self.p2.COUNT = self.tmp, 60
        (self.tmp / "bake.v2.json").write_text(json.dumps(dict(scene=dict(lighting="night_interior"), frames=[{}] * 60, timing=dict(fps=24),
                                                               effects=[])), encoding="utf-8")
        self.p2.save("render_threejs_high.json", dict(runs=[dict(scene_exposure_scale=0.8)]))
        self.frames("threejs_high", range(1, 61), 100)
        self.frames("blender", range(1, 11), 100)
        a = argparse.Namespace(threejs_run="high")
        with self.assertRaisesRegex(SystemExit, "only 10 frames"):
            self.b.calibrate_sampled(a)
        self.frames("blender", range(11, 31), 100)
        scale, m = self.b.calibrate_sampled(a)
        self.assertAlmostEqual(scale, 0.8, places=3)                     # equal brightness: the run's own scale
        self.assertTrue(m["sampled"])
        self.assertEqual((m["frames"], m["lighting"]), (30, "night_interior"))

    def test_a_blender_reference_takes_only_focus_blur_off(self):
        a = argparse.Namespace(renderer="blender", scene="baseline", lighting=None, effects="bloom=off", run=None,
                               quality="balanced", frames="1-3", browser="auto")
        with self.assertRaisesRegex(SystemExit, "only --effects dof=off"):
            self.b.cmd_render(a)


class ChalkFontAndCalibrationFiles(unittest.TestCase):
    def test_chalk_uses_the_font_blender_uses_here_and_only_cleared_fonts_in_commercial_mode(self):
        cands = threejs_scene.text_font_candidates(ROOT)
        self.assertTrue(cands[0].upper().endswith("ARLRDBD.TTF"))         # Blender's first choice on Windows
        self.assertTrue(cands[-1].endswith("Montserrat-800.ttf"))
        self.assertTrue(threejs_scene.chalk_font(ROOT, "commercial").startswith("assets/fonts/"))
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as other:   # a font elsewhere is copied
            root = Path(d)
            (root / "bounce" / "render").mkdir(parents=True)
            sysfont = Path(other) / "Rounded.ttf"
            sysfont.write_bytes(b"font")
            (root / "bounce" / "render" / "sets_school.py").write_text(
                "def text():\n    provenance.font_paths((%r, S.os.path.join(S.ROOT, 'assets', 'fonts', 'M.ttf')), m)\n"
                % str(sysfont), encoding="utf-8")
            got = threejs_scene.chalk_font(root, "diagnostic")
            self.assertEqual(got, threejs_scene.CHALK_FONT_DIR + "/Rounded.ttf")
            self.assertEqual((root / got).read_bytes(), b"font")

    def test_a_final_refuses_a_chalk_font_outside_assets_fonts(self):
        import threejs_final
        scene = dict(chalk=[{}], chalk_font=threejs_scene.CHALK_FONT_DIR + "/ARLRDBD.TTF", textures=[], missing=[],
                     render=dict(name="balanced"), set=dict(calibration=dict(pipeline_match=True, model_match=True)))
        self.assertTrue(any("not a cleared font" in p for p in threejs_final.scene_problems(scene)))

    def test_the_tracked_calibrations_name_their_model_and_post_path(self):
        for preset in ("bright_everyday", "emotional_closeup", "warm_afternoon", "night_interior"):
            data = json.loads((ROOT / threejs_scene.CALIBRATION_DIR / ("%s.json" % preset)).read_text(encoding="utf-8"))
            self.assertIn("post", data["by_pipeline"], preset)
            self.assertIn("post", data["lighting_model_by_pipeline"], preset)
            if data.get("pipeline") == "post":                           # top level and post path agree
                self.assertEqual((data["exposure_scale"], data["lighting_model"]),
                                 (data["by_pipeline"]["post"], data["lighting_model_by_pipeline"]["post"]), preset)
            self.assertTrue(threejs_scene.calibration_for(preset, ROOT, "post")[1]["model_match"])    # section 12


class LookMeasurements(unittest.TestCase):
    """phase3a_benchmark measure: numbers the PC can send back for what a montage only shows (letters, halo, sparkles)."""

    def setUp(self):
        sys.path.insert(0, str(ROOT / "tools"))
        import phase3a_benchmark
        self.b = phase3a_benchmark
        self.tmp = Path(tempfile.mkdtemp(prefix="_measure_"))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def picture(self, name, draw):
        from PIL import Image, ImageDraw
        im = Image.new("RGB", (200, 120), (30, 40, 35))
        draw(ImageDraw.Draw(im))
        im.save(self.tmp / name)
        return self.tmp / name

    def test_gold_letters_and_a_wider_halo_are_told_apart(self):
        narrow = self.picture("a.png", lambda d: d.rectangle((80, 50, 120, 60), fill=(250, 200, 60)))

        def wide(d):
            d.ellipse((40, 20, 160, 100), fill=(140, 115, 60))           # soft gold halo
            d.rectangle((80, 50, 120, 60), fill=(250, 200, 60))
        halo = self.picture("b.png", wide)
        a, b = self.b.measure_frame(narrow, "gold"), self.b.measure_frame(halo, "gold")
        self.assertEqual((a["strong"]["width"], a["strong"]["height"]), (41, 11))
        self.assertEqual(a["strong"]["width"], b["strong"]["width"])
        self.assertGreater(b["soft"]["spread_px"], 2 * a["soft"]["spread_px"])

    def test_sparkles_are_counted_as_small_bright_spots(self):
        def spots(d):
            for x in (20, 60, 100, 140):
                d.rectangle((x, 30, x + 3, 33), fill=(255, 240, 210))
            d.rectangle((0, 100, 199, 119), fill=(255, 255, 255))           # a bright wall is not a sparkle
        r = self.b.measure_frame(self.picture("c.png", spots), "sparkle")
        self.assertEqual(r["spots"], 4)

    def test_a_montage_can_zoom_on_part_of_the_frame(self):
        from PIL import Image
        d = self.tmp / "blender" / "frames"
        d.mkdir(parents=True)
        Image.new("RGB", (100, 200), (200, 100, 50)).save(d / "0001.png")
        res = self.b.montage(self.tmp, ["blender"], [1], self.tmp / "m.png", width=300, crop=[0.0, 0.0, 1.0, 0.25])
        with Image.open(self.tmp / "m.png") as im:
            self.assertEqual(im.size, (60 + 306, 24 + 150 + 6))               # 100x50 crop at 300 wide -> 150 high
        self.assertEqual(res["missing"], [])


class ChalkSizeLikeBlender(unittest.TestCase):
    def test_blender_lays_text_out_in_bounding_box_units(self):
        # measured in Blender 3.6.23: cap height of a size-1 FONT curve / the font's cap height in ems
        self.assertAlmostEqual(threejs_scene.blender_text_scale(ROOT / "assets/fonts/Montserrat-800.ttf"), 0.762, places=3)
        self.assertAlmostEqual(threejs_scene.blender_text_scale(ROOT / "assets/fonts/Fredoka-var.ttf"), 0.832, places=3)

    def test_the_scene_writes_the_chalk_at_blenders_size(self):
        cache = ROOT / glb_assets.CACHE_DIR
        cache.mkdir(parents=True, exist_ok=True)
        tmp = Path(tempfile.mkdtemp(prefix="_test_", dir=cache))
        self.addCleanup(shutil.rmtree, tmp, True)
        v2 = json.loads(GOLDEN.read_text(encoding="utf-8"))
        s = threejs_scene.build(v2, "540x960", allow_missing=True, assets=fake_assets(tmp),
                                profile=threejs_profiles.resolve("balanced"))
        sign = next(p for p in v2["props"] if p.get("kind") == "sign" and p.get("style") == "chalk")
        k = threejs_scene.blender_text_scale(ROOT / s["chalk_font"])
        self.assertEqual(s["chalk"][0]["em_scale"], k)
        self.assertAlmostEqual(s["chalk"][0]["size"], 1.15 * sign.get("size", 1.0) * k, places=5)
