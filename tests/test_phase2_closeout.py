"""Phase 2 closeout: which GLB export is drawn, preset lights, three.js cache identity, --only-post reuse, missing features
over the whole animation, and documentation that matches the code. Pure Python: no Blender, no browser."""
import json
import os
import shutil
import sys
import tempfile
import time
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bounce" / "core"))
sys.path.insert(0, str(ROOT))
import glb_assets  # noqa: E402
import glb_select  # noqa: E402
import threejs_scene  # noqa: E402
from tests.test_threejs_phase2 import CHAR_NODES, GOLDEN, fake_assets, write_glb  # noqa: E402

SOURCES = {"bounce/core/glb_assets.py": "aaa", "tools/export_glb.py": "bbb"}


class ExportCache:
    """A throwaway repository root with a cache folder and real export file names and keys (sources are faked)."""

    def __init__(self, test):
        self.root = Path(tempfile.mkdtemp(prefix="_closeout_"))
        test.addCleanup(shutil.rmtree, self.root, True)
        (self.root / "bounce" / "render").mkdir(parents=True)
        shutil.copy(ROOT / "bounce" / "render" / "lighting_presets.py", self.root / "bounce" / "render")
        (self.root / glb_assets.CACHE_DIR).mkdir(parents=True)
        self.sources = dict(SOURCES)
        p = mock.patch.object(glb_assets, "sources", lambda asset_id, root=None: dict(self.sources))
        p.start()
        test.addCleanup(p.stop)

    def export(self, asset_id, params=None, blender="3.6.23", lighting=None, age=0.0, **edit):
        params = params or {}
        k = glb_assets.key(asset_id, blender, params, self.root)
        glb_rel, side_rel = glb_assets.paths(asset_id, k)
        glb, side = self.root / glb_rel, self.root / side_rel
        kind = glb_assets.ASSETS[asset_id]["kind"]
        write_glb(glb, CHAR_NODES if kind == "character" else ["root"], materials=("face",) if kind == "character" else ("m",))
        s = glb_assets.summarize(*glb_assets.read_glb(glb))
        data = dict(schema=glb_assets.SCHEMA, id=asset_id, kind=kind, key=k, params=params, blender=blender,
                    exporter=glb_assets.EXPORTER_VERSION, glb_sha256=glb_assets.sha256_bytes(glb), triangles=s["triangles"],
                    sources=dict(self.sources), lights=[dict(type="sun", direction=[0.6, -0.7, -0.2])])
        if kind == "set":
            data["lighting"] = lighting or glb_select.canonical_lighting(params.get("lighting"), self.root)
        data.update(edit)
        side.write_text(json.dumps(data), encoding="utf-8")
        t = time.time() - age
        os.utime(side, (t, t))
        return glb_rel, side_rel


class AssetSelection(unittest.TestCase):
    def setUp(self):
        self.c = ExportCache(self)

    def test_the_current_export_wins_over_a_newer_stale_or_foreign_one(self):
        good, _ = self.c.export("character:s02:kai", age=500)                 # the right one, oldest file date
        self.c.sources["tools/export_glb.py"] = "changed"
        self.c.export("character:s02:kai", age=100)                           # built from other sources: stale
        self.c.sources["tools/export_glb.py"] = "bbb"
        _, foreign = self.c.export("character:s02:nora", age=0)              # newest file of all, another character
        shutil.copy(self.c.root / foreign, self.c.root / glb_assets.CACHE_DIR / "character-s02-kai-0000000000ffffffffff.asset.json")
        newest = max((self.c.root / glb_assets.CACHE_DIR).glob("character-s02-kai-*.asset.json"),
                     key=lambda p: p.stat().st_mtime)                         # the Phase 2 rule picked by file date
        self.assertNotEqual(newest.name[:-len(".asset.json")] + ".glb", Path(good).name)
        glb, side = glb_select.select("character:s02:kai", {}, self.c.root)
        self.assertEqual(glb, good)
        self.assertEqual(side["id"], "character:s02:kai")

    def test_a_stale_export_alone_is_refused_with_its_reason(self):
        self.c.export("prop:pizza_box")
        self.c.sources["bounce/core/glb_assets.py"] = "edited"
        with self.assertRaisesRegex(glb_assets.AssetError, "source files changed.*Export it: blender"):
            glb_select.select("prop:pizza_box", {}, self.c.root)

    def test_a_set_export_is_chosen_by_its_lighting_preset(self):
        warm, _ = self.c.export("set:classroom", dict(lighting="warm_afternoon"))
        with self.assertRaisesRegex(glb_assets.AssetError, "bright_everyday.*--lighting bright_everyday"):
            glb_select.select("set:classroom", dict(lighting="bright_everyday"), self.c.root)
        bright, _ = self.c.export("set:classroom", dict(lighting="bright_everyday"), age=1000)
        self.assertEqual(glb_select.select("set:classroom", dict(lighting="bright_everyday"), self.c.root)[0], bright)
        self.assertEqual(glb_select.select("set:classroom", dict(lighting="warm_afternoon"), self.c.root)[0], warm)
        alias, _ = self.c.export("set:classroom", dict(lighting="mystery"))      # an alias names the same preset
        self.assertEqual(glb_select.select("set:classroom", dict(lighting="supernatural_mystery"), self.c.root)[0], alias)

    def test_lights_recorded_for_another_preset_are_refused(self):
        self.c.export("set:classroom", dict(lighting="bright_everyday"), lighting="night_interior")
        with self.assertRaisesRegex(glb_assets.AssetError, "lights are for preset 'night_interior'"):
            glb_select.select("set:classroom", dict(lighting="bright_everyday"), self.c.root)

    def test_two_blender_versions_are_ambiguous_until_one_is_pinned(self):
        self.c.export("prop:pizza_box", blender="3.6.23")
        self.c.export("prop:pizza_box", blender="4.2.0")
        with self.assertRaisesRegex(glb_assets.AssetError, "ODDTOWN_GLB_BLENDER"):
            glb_select.select("prop:pizza_box", {}, self.c.root)
        self.assertEqual(glb_select.select("prop:pizza_box", {}, self.c.root, blender="4.2.0")[1]["blender"], "4.2.0")

    def test_the_stale_report_names_every_export_and_deletes_nothing(self):
        self.c.export("prop:pizza_box")
        self.c.export("set:classroom", dict(lighting="bright_everyday"))
        self.c.sources["tools/export_glb.py"] = "changed"
        self.c.export("character:s02:nora")
        rows = glb_select.status(self.c.root)
        self.assertEqual(sorted(r["state"] for r in rows), ["current", "stale", "stale"])
        self.assertTrue(all(r["reasons"] for r in rows if r["state"] == "stale"))
        self.assertEqual(len(list((self.c.root / glb_assets.CACHE_DIR).glob("*.glb"))), 3)

    def test_the_selector_asks_for_what_the_exporter_writes(self):
        src = (ROOT / "tools" / "export_glb.py").read_text(encoding="utf-8")
        self.assertIn('params = {"lighting": lighting} if spec["kind"] == "set" else {}', src)
        self.assertEqual(glb_select.expected_params("set", "comedy"), {"lighting": "comedy"})
        self.assertEqual(glb_select.expected_params("character", "comedy"), {})
        with self.assertRaisesRegex(glb_assets.AssetError, "no lighting preset"):
            glb_select.expected_params("set", None)

    def test_adding_an_asset_to_the_registry_leaves_other_export_keys_unchanged(self):
        # Phase 3A moved the registry to renderers/threejs/assets/registry.json: one asset's entry is not part of another's key
        before = glb_assets.key("prop:pizza_box", "3.6.23", root=ROOT)
        with mock.patch.dict(glb_assets.ASSETS, {"prop:lamp": dict(kind="prop", prop="lamp", sources=["bounce/render/proplib.py"])}):
            self.assertEqual(glb_assets.key("prop:pizza_box", "3.6.23", root=ROOT), before)


class SceneChoices(unittest.TestCase):
    def setUp(self):
        cache = ROOT / glb_assets.CACHE_DIR
        cache.mkdir(parents=True, exist_ok=True)
        self.tmp = Path(tempfile.mkdtemp(prefix="_test_", dir=cache))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.v2 = json.loads(GOLDEN.read_text(encoding="utf-8"))

    def test_a_set_whose_lights_belong_to_another_preset_is_not_drawn(self):
        assets = fake_assets(self.tmp)
        glb, side = assets["set:classroom"]
        assets["set:classroom"] = (glb, dict(side, lighting="night_interior", params=dict(lighting="night_interior")))
        with self.assertRaisesRegex(threejs_scene.SceneError, "exported for preset 'night_interior'.*'bright_everyday'"):
            threejs_scene.build(self.v2, "540x960", allow_missing=True, assets=assets)

    def test_a_bake_without_a_lighting_preset_is_refused(self):
        self.v2["scene"]["lighting"] = None
        with self.assertRaisesRegex(threejs_scene.SceneError, "names no lighting preset"):
            threejs_scene.build(self.v2, "540x960", allow_missing=True, assets=fake_assets(self.tmp))

    def test_the_scene_records_the_exact_exports_it_uses(self):
        s = threejs_scene.build(self.v2, "540x960", allow_missing=True, assets=fake_assets(self.tmp))
        self.assertEqual(sorted(s["assets"]), ["character:s02:kai", "character:s02:nora", "prop:pizza_box", "set:classroom"])

    def test_actor_features_are_found_on_any_frame_not_only_the_first(self):
        for name in ("girth", "bug"):
            v2 = json.loads(GOLDEN.read_text(encoding="utf-8"))
            self.assertFalse(any(m.startswith("actor ") for m in threejs_scene.missing_features(v2)))
            v2["frames"][80]["actors"]["nora"][name] = 0.6 if name == "girth" else 1
            v2["frames"][81]["actors"]["nora"][name] = 0.6 if name == "girth" else 1
            text = "\n".join(threejs_scene.missing_features(v2))
            self.assertIn("actor nora: %s is not drawn (frame 81 first, 2 frame(s))" % name, text)
            with self.assertRaisesRegex(threejs_scene.SceneError, "nora: %s.*--allow-missing" % name):
                threejs_scene.build(v2, "540x960", assets=fake_assets(self.tmp))


class CacheIdentity(unittest.TestCase):
    def setUp(self):
        from bounce.tools import threejs_render
        self.tr = threejs_render
        self.v2 = json.loads(GOLDEN.read_text(encoding="utf-8"))
        self.sides = {a: dict(id=a, glb_sha256="same", lights=[dict(energy=5.5)], params={}) for a in glb_assets.ASSETS}

    def chosen(self, asset_id, params, root=None):
        return "renderers/threejs/assets/cache/x.glb", self.sides[asset_id]

    def test_sidecar_content_and_renderer_configuration_are_part_of_the_key(self):
        with mock.patch.object(self.tr.glb_select, "select", side_effect=self.chosen):
            base = self.tr.build_id(self.v2)
            self.assertEqual(base, self.tr.build_id(json.loads(GOLDEN.read_text(encoding="utf-8"))))
            self.sides["set:classroom"] = dict(self.sides["set:classroom"], lights=[dict(energy=3.0)])   # same GLB bytes
            lights = self.tr.build_id(self.v2)
            self.assertNotEqual(base, lights)
            self.assertNotEqual(lights, self.tr.build_id(self.v2, quality="fast"))
            self.assertNotEqual(lights, self.tr.build_id(self.v2, browser="msedge"))
        with self.assertRaises(ValueError):
            self.tr.build_id(self.v2, quality="ultra")

    def test_an_unexported_asset_still_gives_a_key_and_the_draw_names_why(self):
        with mock.patch.object(self.tr.glb_select, "_sidecars", return_value=[]):
            found = self.tr.bake_assets(self.v2)
        self.assertTrue(all(v.startswith("unresolved: no current GLB export") for v in found.values()))

    def test_frames_are_never_drawn_under_a_key_made_from_other_inputs(self):
        bake = Path(tempfile.mkdtemp()) / "bake.json"
        self.addCleanup(shutil.rmtree, bake.parent, True)
        bake.write_text(json.dumps(self.v2), encoding="utf-8")
        with self.assertRaisesRegex(RuntimeError, "changed since this segment's cache key"):
            self.tr.draw(bake, bake.parent / "frames", "540x960", expect_build="0" * 20)

    def test_render_settings_carry_the_configuration_and_the_bakes_exports(self):
        from bounce import run
        args = types.SimpleNamespace(frames=None, res="540x960", samples=8, quality=None, look=None, blur=0.0, dof=0.0, fps=24)
        baked = json.dumps(self.v2).encode()
        with mock.patch.object(self.tr.glb_select, "select", side_effect=self.chosen):
            three = run.render_settings(args, 114, None, renderer="threejs", bake=baked)
            self.assertEqual((three["threejs_quality"], three["threejs_browser"]), ("balanced", "auto"))   # Phase 3A default
            self.assertEqual(three["threejs_build"], self.tr.build_id(self.v2, "balanced"))
        self.assertNotIn("threejs_build", run.render_settings(args, 114, None, bake=baked))     # Blender keys unchanged

    def test_the_scene_format_version_in_the_key_follows_the_scene(self):
        self.assertIn("version=%d," % self.tr.SCENE_VERSION,
                      (ROOT / "bounce" / "core" / "threejs_scene.py").read_text(encoding="utf-8"))
        self.assertIn("data.version !== %d" % self.tr.SCENE_VERSION,
                      (ROOT / "renderers" / "threejs" / "player.js").read_text(encoding="utf-8"))


class OnlyPost(unittest.TestCase):
    def setUp(self):
        from bounce.tools import story_render
        self.refusal = story_render.post_reuse_refusal
        self.blender = dict(frames=[1, 114], mode="diagnostic")
        self.three = dict(frames=[1, 114], mode="diagnostic", renderer="threejs", allow_missing=False)

    def test_matching_frames_are_reused(self):
        self.assertIsNone(self.refusal(self.blender, dict(self.blender)))
        self.assertIsNone(self.refusal(dict(self.three, threejs_build="old"), dict(self.three, threejs_build="new")))
        self.assertIsNone(self.refusal(self.three, dict(self.three, allow_missing=True)))

    def test_frames_from_the_other_renderer_are_never_reused(self):
        self.assertRegex(self.refusal(self.blender, self.three), "drawn by blender, this video is drawn by threejs")
        self.assertRegex(self.refusal(self.three, self.blender), "drawn by threejs, this video is drawn by blender")

    def test_a_diagnostic_preview_with_missing_features_needs_the_same_acceptance(self):
        self.assertRegex(self.refusal(dict(self.three, allow_missing=True), self.three), "--allow-missing")

    def test_mode_and_range_still_count(self):
        self.assertRegex(self.refusal(self.three, dict(self.three, mode="commercial")), "diagnostic mode")
        self.assertRegex(self.refusal(self.three, dict(self.three, frames=[1, 50])), "cover")


class Documentation(unittest.TestCase):
    def test_the_matrix_describes_props_as_the_code_treats_them(self):
        text = (ROOT / "docs" / "RENDERER_MATRIX.md").read_text(encoding="utf-8")
        self.assertNotIn("missing rigs, sets and props are refused outright", text)
        self.assertIn("jointed-10 rigs and sets without an export are refused outright", text)
        v2 = json.loads(GOLDEN.read_text(encoding="utf-8"))
        v2["props"].append(dict(kind="bus", pos=[0, 0, 0]))
        self.assertIn("prop kind bus is not drawn", "\n".join(threejs_scene.missing_features(v2)))   # listed, not refused
        guide = (ROOT / "docs" / "THREEJS_RENDERER.md").read_text(encoding="utf-8")
        for words in ("glb_select", "ODDTOWN_GLB_BLENDER", "--only-post"):
            self.assertIn(words, guide)


if __name__ == "__main__":
    unittest.main()
