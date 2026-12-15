"""Phase 1B: shot types, lighting presets, effect registry, captions and the two story plans. Python only (no Blender)."""
import json
import re
import sys
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / sub) for sub in ("bounce/core", "bounce/camera", "bounce/render", "bounce/tools")]
for _m in ("bpy", "mathutils"):                          # lighting_presets imports Blender modules at the top; we only read tables
    sys.modules.setdefault(_m, types.ModuleType(_m))
sys.modules["mathutils"].Vector = lambda *a: a
import captions  # noqa: E402
import cine  # noqa: E402
import lighting_presets as LP  # noqa: E402


def _norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower())


class ShotTypes(unittest.TestCase):
    def test_every_type_expands(self):
        for name in cine.TYPES:
            kw, n, spec = cine.expand({"type": name})
            self.assertEqual(n, name)
            self.assertTrue(set(kw) <= set(cine.SHOT_KEYS))
            self.assertTrue(spec.get("purpose"), name)

    def test_unknown_type_is_an_error(self):
        with self.assertRaises((ValueError, KeyError)):
            cine.expand({"type": "dutch_roll_of_doom"})

    def test_explicit_numbers_win(self):
        kw, _, _ = cine.expand({"type": "insert", "el": 3, "fov": 41})
        self.assertEqual((kw["el"], kw["fov"]), (3, 41))

    def test_prop_types_need_a_prop(self):
        self.assertTrue(cine.TYPES["insert"].get("prop"))
        self.assertTrue(cine.TYPES["object"].get("prop"))

    def test_room_is_the_classroom_box(self):
        self.assertTrue(cine._inside_room((0, 0, 5)))
        self.assertFalse(cine._inside_room((0, 14, 5)))      # in front of the open wall
        self.assertFalse(cine._inside_room((0, 0, 11)))      # above the ceiling


class LightingPresets(unittest.TestCase):
    def test_story_presets_exist(self):
        for n in ("bright_everyday", "warm_afternoon", "comedy", "magical_discovery", "supernatural_mystery", "suspense",
                  "dramatic_confrontation", "emotional_closeup", "night_interior"):
            name, cfg = LP.resolve(n)
            self.assertEqual(name, n)
            self.assertIsInstance(LP.look_mix(n), dict)

    def test_old_presets_and_alias_still_work(self):
        self.assertEqual(LP.resolve("mystery")[0], "supernatural_mystery")
        for n in ("bright_daytime_classroom", "dramatic_mystery_classroom", "previous_standard_baseline"):
            self.assertEqual(LP.resolve(n)[0], n)

    def test_unknown_preset_never_falls_back(self):
        with self.assertRaises(ValueError):
            LP.resolve("sunny_day_please")


class Effects(unittest.TestCase):
    def test_every_kind_has_a_builder(self):
        src = (ROOT / "bounce/render/fx.py").read_text(encoding="utf8")
        kinds = re.search(r"^KINDS = \((.*?)\)", src, re.M).group(1)
        kinds = re.findall(r'"(\w+)"', kinds)
        table = src[src.index("def build(e, fps)"):]
        voxel = (ROOT / "bounce/render/voxel_fx.py").read_text(encoding="utf8")     # the cube effects live there
        for k in kinds:
            entry = '"%s": %s' % (k, k)
            in_voxel = '"%s"' % k in table and entry in voxel
            self.assertTrue(entry in table or in_voxel, "effect kind %s is not wired into fx.build" % k)

    def test_sets_falls_through_to_fx(self):
        src = (ROOT / "bounce/render/sets.py").read_text(encoding="utf8")
        self.assertIn("fx.build(", src)


class Captions(unittest.TestCase):
    WORDS = "At three oh seven every day, the clock in Room 204 jumps back. Nobody notices. Except me.".split()
    TIMES = [[0.3 * i, 0.3 * i + 0.25] for i in range(len(WORDS))]
    DUR = 0.3 * len(WORDS) + 0.5

    def test_word_mode_one_word_each(self):
        caps = captions.plan(self.WORDS, self.TIMES, self.DUR, "word")
        self.assertEqual(len(caps), len(self.WORDS))

    def test_phrase_mode_keeps_every_word_in_order(self):
        for mode in ("phrase", "hybrid"):
            caps = captions.plan(self.WORDS, self.TIMES, self.DUR, mode)
            spoken = [_norm(w) for c in caps for w in c[2].replace("*", "").split()]
            self.assertEqual(spoken, [_norm(w) for w in self.WORDS], mode)
            for c in caps:
                self.assertLessEqual(len(c[2].split()), 4, mode)
                self.assertLess(c[0], c[1])
            for a, b in zip(caps, caps[1:]):
                self.assertLessEqual(a[1], b[0] + 1e-6, "captions overlap in time (%s)" % mode)

    def test_srt_format(self):
        caps = captions.plan(self.WORDS, self.TIMES, self.DUR, "phrase")
        srt = captions.subtitles(caps)
        self.assertIn("00:00:00,000 --> ", srt)
        self.assertNotIn("*", srt)
        self.assertEqual(len(re.findall(r"^\d+$", srt, re.M)), len(caps))


class StoryPlans(unittest.TestCase):
    """The plan's lines must be the narration's words in order, and every named effect / light / shot type must exist."""

    def _check(self, clip):
        d = ROOT / "bounce" / "clips" / clip
        if not (d / "plan.json").exists() or not (d / "timings.json").exists():
            self.skipTest("%s is not on this machine" % clip)
        plan = json.loads((d / "plan.json").read_text(encoding="utf8"))
        said = [_norm(w) for w in json.loads((d / "timings.json").read_text(encoding="utf8"))["words"]]
        text = [_norm(w) for b in plan["beats"] for w in b["text"].split()]
        self.assertEqual([w for w in text if w], [w for w in said if w])
        fx_src = (ROOT / "bounce/render/fx.py").read_text(encoding="utf8")
        known = set(re.findall(r'"(\w+)"', re.search(r"^KINDS = \((.*?)\)", fx_src, re.M).group(1)))
        known |= {"dust", "sparkle", "sfx"}
        for i, b in enumerate(plan["beats"]):
            if b.get("lighting"):
                LP.resolve(b["lighting"])
            for e in b.get("fx", []):
                self.assertIn(e["kind"], known, "beat %d" % i)
            for sh in b.get("shots", []):
                if sh.get("type"):
                    self.assertIn(sh["type"], cine.TYPES, "beat %d" % i)

    def test_benchmark_plan(self):
        self._check("blackboard_1b")

    def test_new_story_plan(self):
        self._check("room204_loop")


class OldBlenderSupport(unittest.TestCase):
    """The Intel HD 4600 can only run Blender 3.6; its code paths must stay in place and be no-ops on newer Blender."""

    def _src(self, rel):
        return (ROOT / rel).read_text(encoding="utf8")

    def test_principled_names_go_through_the_helper(self):
        for rel in ("bounce/render/sets.py", "bounce/render/sets_school.py", "blender/props.py",
                    "blender/style02_import.py", "blender/style02_materials.py"):
            src = self._src(rel)
            for bad in ('inputs["Emission Color"]', 'inputs["Specular IOR Level"]', 'inputs["Subsurface Weight"]'):
                self.assertNotIn(bad, src, "%s still uses %s directly" % (rel, bad))

    def test_helper_and_legacy_compositor_exist(self):
        src = self._src("bounce/render/blender_render.py")
        self.assertIn("builtins.BC_IN = _bc_in", src)
        self.assertIn("def build_compositor_legacy", src)
        self.assertIn("if _OLD_BLENDER:", src)

    def test_transparent_materials_set_blend_method_on_old_blender(self):
        for rel in ("bounce/render/fx.py", "bounce/render/sets.py"):
            self.assertIn('m.blend_method = "BLEND"', self._src(rel), rel)

    def test_socket_name_map(self):
        names = {"Emission Color": "Emission", "Specular IOR Level": "Specular", "Subsurface Weight": "Subsurface"}
        src = self._src("bounce/render/blender_render.py")
        for new, old in names.items():
            self.assertIn('"%s": "%s"' % (new, old), src)


if __name__ == "__main__":
    unittest.main()
