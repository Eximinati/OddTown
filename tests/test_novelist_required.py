"""Every new video goes through the novelist, and what the novelist says about objects, background and walking reaches plan.json."""
import contextlib
import copy
import io
import json
import shutil
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import bible_plan  # noqa: E402
import make_video  # noqa: E402
import oddtown  # noqa: E402
import story_bible  # noqa: E402
sys.path.insert(0, str(ROOT / "bounce" / "core"))
import propinfo  # noqa: E402,F401

NARRATION = "Ren crept to the bell. He held it shut."
SHOT = dict(time_weather="dusk", framing="f", action="a", background="a dog trots past", location="square", characters=["ren"],
            expressions={}, mouth=None, props=["bell"], vfx=[], sfx=[], music="m1", transition="cut")
V2 = dict(
    version=2, title="The Bell",
    characters=[dict(id="ren", name="Ren", look="thin boy", voice="quiet")],
    objects=[dict(id="bell", name="bronze bell", look="knee-high, green-stained bronze", works="its lip opens like a mouth")],
    locations=[dict(id="square", name="Bell Square", description="stone square", lighting="low amber", background_life="pigeons",
                    ambience="wind", layout={"gate": "right front", "post": "left back"},
                    set_dressing=[dict(name="fish stall", look="blue awning", where="behind the post"),
                                  dict(name="well", look="mossy stone", where="centre"),
                                  dict(name="cart", look="broken wheel", where="right back")], extras=[3, 1])],
    music_cues=[dict(id="m1", description="slow low strings")],
    shots=[dict(SHOT, id="sh001", words="Ren crept to the bell.", camera=dict(size="wide", angle="low", move="push_in"),
                blocking=[{"who": "ren", "from": "gate", "to": "post", "how": "sneak"}], interactions=[]),
           dict(SHOT, id="sh002", words="He held it shut.", camera=dict(size="close", angle="eye", move="orbit"),
                blocking=[{"who": "ren", "from": "post", "to": "post", "how": "still"}],
                interactions=[{"who": "ren", "with": "bell", "how": "holds its lip closed with both hands"}])])


class Clip(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.clips = self.tmp / "clips"
        self.clips.mkdir()
        for target, name, value in ((oddtown, "CLIPS", self.clips), (oddtown, "MEMORY", self.tmp / "memory"),
                                    (make_video, "CLIPS", str(self.clips))):
            p = mock.patch.object(target, name, value)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.object(make_video, "clip_dir", lambda n: str(self.clips / n))
        p.start()
        self.addCleanup(p.stop)
        self.clip = self.clips / "v"
        self.said = io.StringIO()
        with contextlib.redirect_stdout(self.said):
            make_video.cmd_new(types.SimpleNamespace(name="v", text=NARRATION, script=None, replace=False))
        self.data = copy.deepcopy(V2)

    def bible(self, data=None):
        b = self.clip / "bible"
        b.mkdir(exist_ok=True)
        for name, text in (("brief.md", "script_mode: locked\ntarget_words: 9\nwords_per_second: 3\n"), ("world.md", "Bell Square."),
                           ("characters.md", "Ren."), ("novel.md", "word " * 320), ("narration.txt", NARRATION),
                           ("production.json", json.dumps(self.data if data is None else data))):
            (b / name).write_text(text, encoding="utf-8")

    def plan(self, **keys):
        (self.clip / "plan.json").write_text(json.dumps(dict(cast={}, beats=[], **keys)), encoding="utf-8")


class CannotBeSkipped(Clip):
    def refused(self, final=False):
        with self.assertRaises(SystemExit) as cm:
            make_video._require_story_bible("v", final=final)
        return str(cm.exception)

    def test_new_points_at_the_novelist(self):
        self.assertIn("novelist", self.said.getvalue())

    def test_no_preview_and_no_final_without_it(self):
        self.assertIn("no story bible", self.refused())
        self.assertIn("no story bible", self.refused(final=True))

    def test_an_empty_bible_file_is_not_a_bible(self):
        self.bible({})
        self.refused()
        self.refused(final=True)

    def test_a_bible_without_objects_and_blocking_is_not_enough(self):
        old = copy.deepcopy(self.data)
        del old["version"]
        self.bible(old)
        self.assertIn("version", self.refused())

    def test_a_complete_one_opens_the_gate(self):
        self.bible()
        self.assertEqual(story_bible.check(self.clip), [])
        make_video._require_story_bible("v", final=False)
        make_video._require_story_bible("v", final=True)

    def test_an_ai_cannot_wave_itself_through(self):
        for value in (True, "yes", "looks good"):
            self.plan(quick=value)
            self.refused()

    def test_ordinary_requests_are_not_read_as_skip_the_novelist(self):
        for words in ("use my script exactly, without changing anything", "make it fast paced", "keep it simple",
                      "don't skip anything", "work quickly please"):
            self.plan(quick=words)
            self.refused()

    def test_calling_the_renderer_directly_is_no_way_round(self):
        sys.path[:0] = [str(ROOT / "bounce" / "tools"), str(ROOT / "bounce"), str(ROOT / "bounce" / "core")]
        import story_render
        with contextlib.redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit):
            story_render.main([str(self.clip)])
        self.assertIn("no story bible", err.getvalue())

    def test_the_user_asking_for_a_quick_one_is_respected(self):
        self.plan(quick="just make it quick, no need for the story writer")
        make_video._require_story_bible("v", final=False)

    def test_a_video_from_before_this_rule_still_previews(self):
        p = json.loads((self.clip / "project.json").read_text())
        del p["bible_required"]
        (self.clip / "project.json").write_text(json.dumps(p))
        make_video._require_story_bible("v", final=False)
        self.assertIn("no story bible", self.refused(final=True))


class WhatTheNovelistMustSay(Clip):
    def problems(self):
        self.bible()
        return " | ".join(story_bible.check(self.clip))

    def test_every_prop_says_how_it_is_made(self):
        self.data["objects"] = []
        self.assertIn("is not an id in 'objects'", self.problems())

    def test_every_place_says_what_is_in_the_background(self):
        self.data["locations"][0]["set_dressing"] = []
        self.assertIn("set_dressing", self.problems())

    def test_every_character_says_where_they_walk_and_how(self):
        self.data["shots"][0]["blocking"] = []
        self.assertIn("no blocking", self.problems())

    def test_nobody_teleports_between_shots(self):
        self.data["shots"][1]["blocking"][0].update({"from": "gate", "to": "gate"})
        self.assertIn("teleport", self.problems())

    def test_an_interaction_has_to_be_with_something_that_exists(self):
        self.data["shots"][1]["interactions"][0]["with"] = "a dragon nobody described"
        self.assertIn("interaction with", self.problems())


class ItReachesTheVideo(Clip):
    def setUp(self):
        super().setUp()
        self.bible()
        for p in (mock.patch.object(bible_plan, "_mood_for", return_value="suspense"),
                  mock.patch.object(bible_plan, "_props_known", return_value=["bell"])):
            p.start()
            self.addCleanup(p.stop)
        bible_plan.write(self.clip, {"ren": "red"}, {"square": "classroom"}, replace=True)
        self.p = json.loads((self.clip / "plan.json").read_text())
        self.b = self.p["beats"][0]

    def test_they_start_where_the_story_puts_them_and_walk_to_where_it_sends_them(self):
        self.assertEqual(self.b["place"]["ren"][:2], [-4.5, 2.0])
        self.assertIn({"who": "ren", "do": "walk", "to": [4.5, -4.0], "at": "w0"}, self.b["do"])

    def test_background_people_are_in(self):
        self.assertEqual(self.b["life"], [3, 1])

    def test_a_held_object_is_in_the_hand(self):
        self.assertIn({"who": "ren", "do": "hold", "item": "bell", "at": "w5"}, self.b["do"])

    def test_the_camera_follows_a_walker(self):
        self.assertTrue(self.b["shots"][0]["follow"])
        self.assertNotIn("follow", self.b["shots"][1])

    def test_a_screen_punch_reaches_the_plan(self):
        self.data["shots"][1]["hit"] = True
        self.bible()
        bible_plan.write(self.clip, {"ren": "red"}, {"square": "classroom"}, replace=True)
        self.assertEqual(json.loads((self.clip / "plan.json").read_text())["beats"][0]["hit"], ["w5"])

    def test_a_thing_that_is_put_down_goes_on_the_table_not_the_floor(self):
        self.data["shots"][1]["interactions"][0]["how"] = "sets it down gently"
        self.bible()
        with mock.patch.dict(bible_plan.sys.modules["propinfo"].SURFACES, {"classroom": {"desk": (-2.0, -6.0, 2.0, -4.5, 2.6)}}):
            bible_plan.write(self.clip, {"ren": "red"}, {"square": "classroom"}, replace=True)
        props = json.loads((self.clip / "plan.json").read_text())["beats"][0]["props"]
        self.assertEqual(props[0]["pos"][2], 2.6)

    def test_the_stager_gets_the_interaction_in_words(self):
        self.assertIn("ren + bronze bell: holds its lip closed with both hands", self.b["story"][1]["interactions"])

    def test_the_checklist_says_how_to_build_the_background(self):
        self.assertIn("fish stall (behind the post): blue awning", bible_plan.todo(self.clip))

    def test_losing_the_walking_the_touching_or_the_people_is_caught(self):
        self.b["do"] = []
        self.b["life"] = [0, 0]
        (self.clip / "plan.json").write_text(json.dumps(self.p))
        text = " | ".join(bible_plan.gaps(self.clip)[0])
        for word in ("moving from place to place", "touch or use", "people in the background"):
            self.assertIn(word, text)

    def test_retyping_the_plan_by_hand_does_not_switch_the_check_off(self):
        self.p.pop("from_bible")
        self.b["do"] = []
        (self.clip / "plan.json").write_text(json.dumps(self.p))
        self.assertIn("moving from place to place", " | ".join(bible_plan.gaps(self.clip)[0]))


if __name__ == "__main__":
    unittest.main()
