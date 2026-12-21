"""Phase 3B romance genre module (bounce/core/romance.py) and the contact foley."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for d in ("bounce/core", "bounce/moves", "bounce/camera", "bounce/tools", ""):
    sys.path.insert(0, str(ROOT / d))
import romance as R  # noqa: E402


class Story(unittest.TestCase):
    def test_templates_fit_the_pilot_length_and_open_on_a_hook(self):
        for kind in R.TEMPLATES:
            beats = R.template(kind, 70)
            self.assertEqual(beats[0]["beat"], "hook")
            self.assertLessEqual(beats[0]["t1"], R.GENRES["romance"]["hook_max"])
            self.assertEqual(beats[-1]["t1"], 70)
            self.assertEqual(beats[-1]["beat"], "loop")

    def test_shot_plan_clears_every_retention_warning(self):
        for genre in R.GENRES:
            for kind in R.TEMPLATES:
                beats = R.template(kind, 72, genre)
                self.assertTrue(R.check(beats, genre))         # a beat list with no shots is too still
                R.shots(beats, ("elio", "iris"), genre)
                self.assertEqual(R.check(beats, genre), [], (genre, kind))

    def test_checks_catch_a_slow_hook_and_a_late_payoff(self):
        beats = [dict(beat="hook", t0=0, t1=4, emotional=False), dict(beat="setup", t0=4, t1=60, emotional=False,
                                                                       shots=[7, 10, 13, 16, 19, 22, 25, 28, 31, 34,
                                                                              37, 40, 43, 46, 49, 52, 55, 58]),
                 dict(beat="embrace", t0=60, t1=70, emotional=True, shots=[63, 66])]
        w = " ".join(R.check(beats))
        self.assertIn("hook runs", w)
        self.assertIn("85 %", w)
        self.assertIn("loop", w)

    def test_the_line_holds_in_over_the_shoulder_shots(self):
        beats = R.template("confession", 70)
        sh = [s for s in R.shots(beats, ("elio", "iris")) if s["type"] == "ots"]
        self.assertTrue(sh)
        for s in sh:
            self.assertEqual(s["side"], "right" if s["on"] == "elio" else "left")

    def test_light_and_sound_cover_every_beat(self):
        beats = R.template("fantasy_reveal", 70, "romantic-fantasy")
        lights = R.light(beats, "lanternfall")
        self.assertEqual(len(lights), len(beats))
        self.assertTrue(any(l["fx"] and l["fx"]["kind"] == "motes" for l in lights))
        sounds = R.sound(beats, "lanternfall")
        self.assertEqual(sounds[0]["ambience"][0], "amb_suburb")
        sfx = {p.name.rsplit("_", 1)[0] if p.stem[-1].isdigit() else p.stem for p in (ROOT / "assets/sfx").glob("*.wav")}
        for s in sounds:
            for name in s["foley"]:
                self.assertIn(name, sfx | {"sparkle"})
        self.assertFalse(next(s for s in R.sound(R.template("confession", 70), "petal_square")
                              if s["beat"] == "turn")["duck_under_voice"])

    def test_genre_profiles_exist(self):
        import profiles
        for g in R.GENRES.values():
            self.assertIn(g["profile"], profiles.PROFILES)


class ContactFoley(unittest.TestCase):
    def test_contact_events_make_cloth(self):
        import importlib.util
        import os
        import foley
        os.environ["SCENE"] = "catch"
        try:
            spec = importlib.util.spec_from_file_location("p3b_int_t", ROOT / "bounce/scenes/p3b_interactions.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            bake = mod.build().bake(fps=12)
        finally:
            os.environ.pop("SCENE", None)
        fx, amb = foley.segment(bake, 0.0, "petal_square")
        names = [f[1] for f in fx]
        self.assertIn("cloth", names)
        self.assertIn("hit_soft_light", names)

if __name__ == "__main__":
    unittest.main()
