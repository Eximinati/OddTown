"""Version 3 of the novelist's shot list: every verb gets a body doing it, objects are introduced before they pay off."""
import copy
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


def shot(n, words, chars=("mara", "finn"), **kw):
    s = dict(id="sh%d" % n, words=words, location="street", time_weather="dusk", characters=list(chars),
             camera=dict(size="medium", angle="eye", move="static"), framing="f", action="a", expressions={}, mouth=None,
             background="b", props=[], vfx=[], sfx=[], music=None, transition="cut", interactions=[], object_moves=[],
             blocking=[dict(who=c, **{"from": "lamp", "to": "lamp", "how": "still"}) for c in chars], performance=[])
    s.update(kw)
    return s


BIBLE = dict(version=3, title="t", music_cues=[],
             characters=[dict(id="mara", name="Mara", age=11, height="child", build="slim"),
                         dict(id="finn", name="Finn", age=6, height="small", build="compact")],
             objects=[dict(id="red_ball", name="red ball", look="a red rubber ball", works="rolls"),
                      dict(id="lamp_eight", name="lamp", look="iron lamp", works="swings")],
             locations=[dict(id="street", name="Street", description="a street", lighting="dusk", extras=[0, 0], empty_because="test street",
                             palette=dict(sky="peach to blue", light="warm gold", colours="grey stone, brown timber"),
                             layout={"lamp": "left middle", "wall": "right back", "gate": "centre front"},
                             set_dressing=[dict(name=n, look="grey stone", where="left") for n in ("well", "fence", "cart")])],
             shots=[shot(1, "Finn holds a ball.", props=["red_ball"],
                         performance=[dict(who="finn", act="hold", **{"with": "red_ball"})]),
                    shot(2, "Mara trims the lamps.", props=["lamp_eight"],
                         performance=[dict(who="mara", act="trim", **{"with": "lamp"})]),
                    shot(3, "The ball rolls away.", chars=("finn",), props=["red_ball"],
                         object_moves=[dict(object="red_ball", how="rolls", **{"from": "hand:finn", "to": "wall"})]),
                    shot(4, "His shadow dances.", chars=("finn",), performance=[dict(who="finn", act="dance")])])


class ActingBible(unittest.TestCase):
    def folder(self, bible):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        clip = Path(t.name)
        (clip / "bible").mkdir()
        (clip / "bible" / "production.json").write_text(json.dumps(bible))
        return clip

    def problems(self, bible):
        out = []
        story_bible._performance(bible, {"mara", "finn"}, out)
        return out

    def test_a_complete_acting_bible_has_no_acting_problems(self):
        self.assertEqual(self.problems(BIBLE), [])

    def test_people_and_colours_are_required_and_never_neon(self):
        out = []
        story_bible._people(BIBLE, out)
        self.assertEqual(out, [])
        b = copy.deepcopy(BIBLE)
        del b["characters"][1]["height"]
        b["locations"][0]["palette"]["sky"] = "neon cyan"
        out = []
        story_bible._people(b, out)
        self.assertEqual(len(out), 2)

    def test_height_becomes_body_size_in_the_plan(self):
        with mock.patch.object(story_bible, "check", return_value=[]):
            plan, _ = bible_plan.draft(self.folder(BIBLE), {"mara": "red", "finn": "mia"}, {})
        self.assertEqual(plan["scale"], {"mara": 0.85, "finn": 0.7})

    def test_a_verb_with_no_body_doing_it_is_refused(self):
        b = copy.deepcopy(BIBLE)
        b["shots"][1]["performance"] = []
        self.assertTrue(any("trims" in p for p in self.problems(b)))
        b = copy.deepcopy(BIBLE)
        b["shots"][3]["performance"] = []
        self.assertTrue(any("dances" in p for p in self.problems(b)))

    def test_an_object_must_be_on_screen_before_it_pays_off(self):
        b = copy.deepcopy(BIBLE)
        b["shots"][0]["props"] = []
        self.assertTrue(any("EARLIER" in p for p in self.problems(b)))

    def test_the_plan_gets_real_movement_beside_the_thing_used(self):
        clip = self.folder(BIBLE)
        with mock.patch.object(story_bible, "check", return_value=[]):
            plan, _ = bible_plan.draft(clip, {"mara": "red", "finn": "mia"}, {})
        do = [d for b in plan["beats"] for d in b["do"]]
        trim = next(d for d in do if d["do"] == "trim")
        self.assertEqual(trim["who"], "mara")
        walk = next(d for d in do if d["do"] == "walk" and d["who"] == "mara")             # she walks to stand beside the lamp
        self.assertNotEqual(walk["to"][0], bible_plan._spot("left middle", [])[0])
        props = {p["prop"]: p for b in plan["beats"] for p in b.get("props", [])}
        self.assertTrue(any(p["prop"].startswith("shadow_kid") for b in plan["beats"] for p in b.get("props", [])))
        self.assertIn("path", props["red_ball"])


if __name__ == "__main__":
    unittest.main()


class LivingTown(unittest.TestCase):
    def place(self, **kw):
        p = dict(set_dressing=[{}] * 5, extras=[3, 1],
                 background_people=[dict(role=r, look="woman, 30, tall, green coat", doing="walks") for r in ("baker", "dog walker", "kid")])
        p.update(kw)
        return p

    def check(self, p):
        return story_bible._town(p, "place: ", p.get("extras"), len(p["set_dressing"]))

    def test_a_town_with_people_and_things_passes(self):
        self.assertEqual(self.check(self.place()), [])

    def test_too_few_background_people_are_refused(self):
        self.assertIn("background_people", " ".join(self.check(self.place(background_people=[dict(role="baker", look="m", doing="d")]))))

    def test_too_little_set_dressing_is_refused(self):
        self.assertIn("set_dressing", " ".join(self.check(self.place(set_dressing=[{}] * 3))))

    def test_extras_must_cover_the_named_people(self):
        self.assertIn("extras", " ".join(self.check(self.place(extras=[1, 1]))))

    def test_an_empty_place_needs_a_reason(self):
        self.assertEqual(self.check(self.place(extras=[0, 0], background_people=[], empty_because="abandoned mine")), [])
        self.assertNotEqual(self.check(self.place(extras=[0, 0], background_people=[])), [])
