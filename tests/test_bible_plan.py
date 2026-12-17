"""The novelist's shot list becomes plan.json, and `check` notices when what the novelist wrote is not in the video."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import bible_plan  # noqa: E402
import story_bible  # noqa: E402


def shot(n, words, place="hall", chars=("ana",), music="m1", size="medium", angle="eye", **kw):
    s = dict(id="sh%d" % n, words=words, location=place, time_weather="noon", characters=list(chars),
             camera=dict(size=size, angle=angle, move="static"), framing="f", action="ana does a thing", expressions={},
             mouth=None, background="none", props=[], vfx=[], sfx=[], music=music, transition="cut")
    s.update(kw)
    return s


BIBLE = dict(
    title="t",
    characters=[dict(id="ana", name="Ana"), dict(id="bo", name="Bo")],
    locations=[dict(id="hall", name="Hall", description="a hall", lighting="plain daylight"),
               dict(id="moon_base_nine", name="Moon base", description="a base", lighting="moonlit night")],
    music_cues=[dict(id="m1", description="uneasy low drone"), dict(id="m2", description="epic choir")],
    shots=[shot(1, "Ana opens the", sfx=["door creaks open"], vfx=["dust motes"], expressions={"ana": "terrified"}, size="close"),
           shot(2, "door and waits.", angle="low", sfx=["a bell chimes"], vfx=["golden glow"]),
           shot(3, "\"Come in,\" says Bo.", chars=("ana", "bo"), mouth="bo", size="two_shot", sfx=["heavy thud"], vfx=["white flash"]),
           shot(4, "Then the moon", place="moon_base_nine", music="m2", chars=(), sfx=["glass shatters"]),
           shot(5, "falls on them.", place="moon_base_nine", music="m2", chars=("bo",), vfx=["shockwave"], props=["a gold trophy"])])


class Draft(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.clip = Path(t.name)
        (self.clip / "bible").mkdir()
        (self.clip / "bible" / "production.json").write_text(json.dumps(BIBLE))
        for p in (mock.patch.object(story_bible, "check", return_value=[]),
                  mock.patch.object(bible_plan, "_mood_for", side_effect=lambda d: "epic" if "epic" in d else "suspense")):
            p.start()
            self.addCleanup(p.stop)
        self.cast = {"ana": "red", "bo": "mia"}

    def plan(self):
        bible_plan.write(self.clip, self.cast, {"hall": "classroom"})
        return json.loads((self.clip / "plan.json").read_text())

    def test_every_word_is_there_once_and_in_order(self):
        said = " ".join(b["text"] for b in self.plan()["beats"]).split()
        self.assertEqual(said, " ".join(s["words"] for s in BIBLE["shots"]).split())

    def test_shots_faces_speech_sound_and_effects_land_on_their_words(self):
        b = self.plan()["beats"][0]
        self.assertEqual([s["at"] for s in b["shots"]], ["w0", "w3", "w6"])
        self.assertEqual([s["type"] for s in b["shots"]], ["close", "low_angle", "two_shot"])
        self.assertIn({"who": "ana", "do": "face", "face": "terror", "at": "w0"}, b["do"])
        self.assertIn({"who": "bo", "do": "say", "at": "w6", "until": "w10"}, b["do"])
        self.assertEqual(b["sfx"], [["door_open", "w0", 0.5], ["ding", "w3", 0.5], ["thud", "w6", 0.5]])
        self.assertEqual([f["kind"] for f in b["fx"]], ["motes", "glow", "light_pulse"])
        self.assertTrue(b["lighting"])

    def test_a_new_place_and_a_new_cue_start_a_new_beat_with_the_new_music(self):
        p = self.plan()
        self.assertEqual(p["music"], "suspense")
        self.assertEqual(len(p["beats"]), 2)
        self.assertEqual(p["beats"][1]["music"], "epic")
        self.assertEqual(p["beats"][1]["set"], "baseplate")                      # not built yet
        self.assertEqual(p["beats"][1]["lighting"], "night_interior")
        self.assertIn("cam", p["beats"][1]["shots"][0])                          # a shot with nobody in it

    def test_a_character_without_a_body_is_refused(self):
        with self.assertRaisesRegex(ValueError, "--cast bo="):
            bible_plan.draft(self.clip, {"ana": "red"}, {})

    def test_a_staged_video_is_not_overwritten(self):
        self.plan()
        with self.assertRaisesRegex(ValueError, "already staged"):
            self.plan()
        bible_plan.write(self.clip, self.cast, {"hall": "classroom"}, replace=True)
        self.assertTrue((self.clip / "plan.backup-1.json").is_file())

    def test_the_empty_plan_from_new_is_simply_replaced(self):
        (self.clip / "plan.json").write_text(json.dumps(dict(cast={}, beats=[dict(text="x", set="baseplate", place={}, do=[])])))
        self.assertTrue(self.plan()["from_bible"])

    def test_the_checklist_is_short_and_ticks_itself(self):
        self.plan()
        text = bible_plan.todo(self.clip)
        self.assertIn("[x] Ana -> red", text)
        self.assertLess(len(text.splitlines()), 40)

    def test_nothing_lost_except_the_place_that_is_not_built(self):
        self.plan()
        lost, _ = bible_plan.gaps(self.clip)
        self.assertEqual(len(lost), 1)
        self.assertIn("baseplate", lost[0])

    def test_dropping_the_music_sounds_effects_and_lighting_is_caught(self):
        p = self.plan()
        del p["music"]
        for b in p["beats"]:
            for k in ("music", "sfx", "fx", "lighting"):
                b.pop(k, None)
        (self.clip / "plan.json").write_text(json.dumps(p))
        text = " | ".join(bible_plan.gaps(self.clip)[0])
        for word in ("music", "sound effects", "visual effects", "lighting"):
            self.assertIn(word, text)

    def test_the_users_own_no_is_respected(self):
        p = self.plan()
        p.pop("music")
        for b in p["beats"]:
            b.pop("music", None)
            b["set"] = "classroom"
        p["story_waived"] = {"music": "the user said: no music in this one"}
        (self.clip / "plan.json").write_text(json.dumps(p))
        self.assertEqual(bible_plan.gaps(self.clip), ([], []))

    def test_a_video_staged_before_this_existed_is_only_warned(self):
        (self.clip / "plan.json").write_text(json.dumps(dict(cast=self.cast, beats=[dict(text="x", set="classroom", do=[])])))
        lost, hints = bible_plan.gaps(self.clip)
        self.assertEqual(lost, [])
        self.assertTrue(hints)


if __name__ == "__main__":
    unittest.main()
