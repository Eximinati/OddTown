"""tools/story_bible.py: the checks that stop the novelist step from inventing references or dropping things silently."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import oddtown  # noqa: E402
import story_bible  # noqa: E402

NARRATION = 'In this town bells eat names. Ren whispered, "Not mine." The bell turned.'
SHOT = dict(time_weather="dusk", framing="Ren left, bell right", action="Ren backs away", background="none",
            location="square", characters=["ren"], camera=dict(size="wide", angle="low", move="push_in"),
            expressions={"ren": "scared"}, mouth=None, props=["bronze bell"], vfx=["black flames"], sfx=[], music="m1",
            transition="cut")
GOOD = dict(
    title="The Bell",
    characters=[dict(id="ren", name="Ren", look="thin boy, grey coat", voice="quiet")],
    locations=[dict(id="square", name="Bell Square", description="stone square", lighting="low amber",
                    background_life="pigeons", ambience="wind")],
    music_cues=[dict(id="m1", description="slow low strings")],
    shots=[dict(SHOT, id="sh001", words="In this town bells eat names."),
           dict(SHOT, id="sh002", words='Ren whispered, "Not mine."', mouth="ren",
                camera={"size": "close", "angle": "eye", "move": "orbit"}),
           dict(SHOT, id="sh003", words="The bell turned.")])


class Bible(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.clip = Path(self.tmp.name)
        (self.clip / "bible").mkdir()
        self.write("brief.md", "script_mode: draft\ntarget_words: 14\nwords_per_second: 2.6\n")
        self.write("world.md", "Bell Square is old.")
        self.write("characters.md", "Ren is quiet.")
        self.write("novel.md", "word " * 320)
        self.write("narration.txt", NARRATION)
        self.data = copy.deepcopy(GOOD)
        self.save()

    def write(self, name, text):
        (self.clip / "bible" / name).write_text(text, encoding="utf-8")

    def save(self):
        self.write("production.json", json.dumps(self.data))

    def assert_problem(self, part):
        probs = story_bible.check(self.clip)
        self.assertTrue(any(part in p for p in probs), "%r not in %r" % (part, probs))

    def test_a_consistent_bible_passes(self):
        self.assertEqual(story_bible.check(self.clip), [])

    def test_jump_cuts_and_a_frozen_camera_are_caught(self):
        for s in self.data["shots"]:
            s["camera"] = {"size": "wide", "angle": "eye", "move": "static"}
        self.data["shots"].append(dict(self.data["shots"][2], id="sh004", words="Again."))
        self.save()
        self.assert_problem("static camera")
        self.assert_problem("repeats the size and angle")

    def test_shots_must_spell_the_narration(self):
        self.data["shots"][2]["words"] = "The bell spun."
        self.save()
        self.assert_problem("do not spell narration.txt")

    def test_the_users_script_cannot_be_reworded(self):
        (self.clip / "script.txt").write_text(NARRATION.replace("eat", "take"), encoding="utf-8")
        self.assert_problem("not script.txt word for word")

    def test_made_up_references_are_caught(self):
        s = self.data["shots"][0]
        s["location"], s["characters"], s["music"] = "castle", ["ren", "mira"], "m9"
        self.save()
        for part in ("unknown location 'castle'", "unknown character 'mira'", "music_cues id"):
            self.assert_problem(part)

    def test_a_name_missing_from_the_world_bible_is_caught(self):
        self.write("world.md", "A town.")
        self.assert_problem("not described in world.md")

    def test_mouths_do_not_move_on_narration(self):
        self.data["shots"][0]["mouth"] = "ren"
        self.save()
        self.assert_problem("none of its words are quoted dialogue")

    def test_a_shot_longer_than_three_seconds_is_caught(self):
        self.data["shots"][0:2] = [dict(SHOT, id="sh001", words='In this town bells eat names. Ren whispered, "Not mine."')]
        self.save()
        self.assert_problem("the limit is 7 words")

    def test_wrong_shaped_values_are_problems_not_crashes(self):
        s = self.data["shots"][0]
        s["location"], s["music"], s["camera"], s["characters"] = ["square"], {}, "wide", None
        self.data["characters"] = "ren"
        self.save()
        self.assertTrue(story_bible.check(self.clip))

    def cover(self, **decision):
        story_bible.needs(self.clip)
        path = self.clip / "bible" / "coverage.json"
        cov = json.loads(path.read_text(encoding="utf-8"))
        for e in cov["entries"]:
            e.update(status="have", asset_id="verb:run")
            if e["kind"] == "vfx":
                e.update(decision)
        path.write_text(json.dumps(cov), encoding="utf-8")
        return story_bible.covered(self.clip, {"verb:run"}, oddtown.NEGATIVE)

    def test_coverage_lists_every_element_and_starts_unresolved(self):
        story_bible.needs(self.clip)
        probs, _ = story_bible.covered(self.clip, set(), oddtown.NEGATIVE)
        for kind in ("character", "location", "prop", "vfx", "music", "lipsync", "voice", "action"):
            self.assertTrue(any(p.startswith(kind + " ") and "unresolved" in p for p in probs), kind)

    def test_nothing_is_swapped_or_dropped_without_the_users_yes(self):
        for said in ("", "no, keep the flames"):
            probs, _ = self.cover(status="drop", user_said=said)
            self.assertTrue(any("user's own yes" in p for p in probs), said)
        self.assertEqual(self.cover(status="drop", user_said="yes, leave the flames out")[0], [])

    def test_an_invented_asset_id_is_refused(self):
        probs, _ = self.cover(status="have", asset_id="fx:black_flames")
        self.assertTrue(any("not in the asset index" in p for p in probs))

    def test_build_items_are_listed(self):
        probs, build = self.cover(status="build", note="flame effect")
        self.assertEqual(probs, [])
        self.assertEqual(build, ["vfx: black flames (flame effect)"])

    def test_decisions_survive_a_rerun_and_changes_show_as_stale(self):
        self.cover(status="build", note="flame effect")
        story_bible.needs(self.clip)
        self.assertEqual(story_bible.covered(self.clip, {"verb:run"}, oddtown.NEGATIVE)[0], [])
        for s in self.data["shots"]:
            s["vfx"] = ["blue flames"]
        self.save()
        probs, _ = story_bible.covered(self.clip, {"verb:run"}, oddtown.NEGATIVE)
        self.assertTrue(any("stale entry" in p for p in probs))
        self.assertTrue(any("not in coverage.json" in p for p in probs))

    def test_story_requests_route_to_the_script_workflow(self):
        for text in ("write a light novel about a bell", "give me a storyboard for it"):
            self.assertEqual(oddtown.route(text)["workflow"], "script", text)


if __name__ == "__main__":
    unittest.main()
