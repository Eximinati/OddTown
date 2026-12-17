"""One character sitting on another: a lap, on top of someone lying down, and the mistakes that get a readable message."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bounce" / "tools"))
import plan_story  # noqa: E402


def build(do, place=None, set_name="baseplate"):
    beat = dict(text="one two three four five six seven eight nine ten", set=set_name, life=[0, 0], auto_body=False,
                place=place or {"kai": [2.6, 1.0, 0], "nora": [0, 0, 0]}, do=do)
    with tempfile.TemporaryDirectory() as d:
        Path(d, "plan.json").write_text(json.dumps(dict(cast={"kai": "red", "nora": "mia"}, beats=[beat])))
        _, _, _, make = plan_story.load(d)
        S = make(0)
    S.prepare()
    return S, {a.name: a for a in S.actors}


def sit(who, on, at):
    return {"who": who, "do": "sit", "on": on, "at": at}


class SitOnACharacter(unittest.TestCase):
    def test_lap_of_someone_sitting_on_the_floor(self):
        S, a = build([sit("nora", "floor", 0.0), sit("kai", "nora", 1.2)])
        b = a["kai"].bounds(2.6, hair=0.0)
        self.assertAlmostEqual(a["kai"].value("root.z", 2.6), 1.0, delta=0.2)         # a thigh is 1 stud thick
        self.assertGreater(b["min"][2], 0.7)                                          # off the floor: on the legs, not through them
        self.assertEqual(S.collisions(), [])
        self.assertFalse([p for p in S.props if p.get("kind") == "box"])              # no crate invented under them

    def test_no_pop_when_they_start_a_few_steps_away(self):
        for gap in (1.5, 2.5, 3.3):
            _, a = build([sit("nora", "floor", 0.0), sit("kai", "nora", 1.2)], place={"kai": [gap, 1.0, 0], "nora": [0, 0, 0]})
            k = a["kai"]
            xy = [(k.value("root.x", f / 24), k.value("root.y", f / 24)) for f in range(26, 66)]
            jump = max(((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2) ** 0.5 for p, q in zip(xy, xy[1:]))
            self.assertLess(jump, 0.6, "starting %.1f studs away" % gap)

    def test_a_table_taller_than_the_lap_is_refused(self):
        with mock.patch.dict(plan_story.propinfo.SURFACES, {"baseplate": {"bar_counter": (-4.0, 0.2, 4.0, 4.0, 3.5)}}):
            with self.assertRaisesRegex(ValueError, "legs would go through the bar counter"):
                build([sit("nora", "floor", 0.0), sit("kai", "nora", 1.2)])

    def test_the_order_in_the_plan_does_not_matter(self):
        _, a = build([sit("kai", "nora", 1.2), sit("nora", "floor", 0.0)])
        self.assertAlmostEqual(a["kai"].value("root.z", 2.6), 1.0, delta=0.2)

    def test_on_top_of_someone_who_is_lying_down(self):
        S, a = build([{"who": "nora", "do": "lie", "at": 0.0}, sit("kai", "nora", 1.5)],
                     place={"kai": [3.4, 0.0, 0], "nora": [0, 0, 0]})          # far enough that lying down does not hit kai
        self.assertGreater(a["kai"].value("root.z", 3.0), 0.7)
        self.assertLess(a["kai"].value("root.z", 3.0), 1.6)
        self.assertEqual(S.collisions(), [])

    def test_standing_up_again_steps_clear(self):
        _, a = build([sit("nora", "floor", 0.0), sit("kai", "nora", 1.0), {"who": "kai", "do": "stand", "at": 2.4}])
        k = a["kai"]
        self.assertAlmostEqual(k.value("root.z", 3.6), 0.0, delta=0.05)
        self.assertGreater(k.value("root.y", 3.6) - k.value("root.y", 2.3), 2.0)

    def test_a_standing_person_has_no_lap(self):
        with self.assertRaisesRegex(ValueError, "nora is standing"):
            build([sit("kai", "nora", 1.0)])

    def test_too_far_away_says_where_to_walk(self):
        with self.assertRaisesRegex(ValueError, "too far.*walk"):
            build([sit("nora", "floor", 0.0), sit("kai", "nora", 1.2)], place={"kai": [12, 0, 0], "nora": [0, 0, 0]})

    def test_the_person_underneath_must_stay_put(self):
        with self.assertRaisesRegex(ValueError, "nora moves"):
            build([sit("nora", "floor", 0.0), sit("kai", "nora", 1.0), {"who": "nora", "do": "walk", "to": [-9, 0], "at": 2.0}])

    def test_sitting_on_each_other(self):
        with self.assertRaisesRegex(ValueError, "sit on each other"):
            build([sit("nora", "kai", 1.0), sit("kai", "nora", 1.0)])

    def test_a_seat_that_does_not_exist_lists_what_does(self):
        with self.assertRaisesRegex(ValueError, "nothing called 'throne'.*floor.*kai, nora"):
            build([sit("kai", "throne", 1.0)])


if __name__ == "__main__":
    unittest.main()
