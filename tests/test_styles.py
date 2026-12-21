"""Looks: the registry, which body each character uses, and the /oddtown "pick a look first" picker.
(The rig itself is measured in Blender by `python tools/rig_check.py`.)"""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "bounce" / "core")]
import face_state  # noqa: E402
import oddtown  # noqa: E402
import styles  # noqa: E402


def record(avatar):
    return json.loads(Path(styles.record_path(avatar, ROOT)).read_text(encoding="utf-8"))


class Registry(unittest.TestCase):
    def test_prefixes(self):
        self.assertEqual(styles.parse("s05:tavi"), ("s05", "tavi"))
        self.assertIsNone(styles.parse("red"))

    def test_cast_ids_are_unique_across_looks(self):
        ids = [styles.parse(a)[1] for a in styles.all_avatars(ROOT)]
        self.assertEqual(len(ids), len(set(ids)))

    def test_every_character_names_its_body_and_moves_its_own_way(self):
        jointed = {"s01:bram", "s01:ilan", "s03:liora", "s04:bolt", "s05:rook", "s06:vesper"}     # the storybook designs
        jointed |= {"s08:%s" % c for c in ("tao", "mei", "bo", "lin", "pomp", "gahm")}     # the peak sect
        for avatar in styles.all_avatars(ROOT):
            r = record(avatar)
            segmented = {"s02:elio", "s02:iris"}                                       # Phase 3B leads: R6 with elbows and knees
            self.assertEqual(r["body"]["rig"], "jointed-10" if avatar in jointed else "R6-10joint" if avatar in segmented
                             else "R6-6joint", avatar)
            self.assertEqual(r["id"], styles.parse(avatar)[1], avatar)
            self.assertIn("lag", r["performance"], avatar)

    def test_anime_faces_have_the_characters_own_eye_colour(self):
        traits = record("s07:kiri")["face"]["traits"]
        iris = traits["anime"]["iris"].lstrip("#")
        rgb = tuple(int(iris[i:i + 2], 16) for i in (0, 2, 4)) + (255,)
        colours = {c for _, c in face_state.draw(traits, "neutral").getcolors(1 << 16)}
        self.assertIn(rgb, colours)

    def test_every_built_look_has_its_picture_and_cast(self):
        for look in oddtown.ready_styles():
            self.assertTrue((ROOT / look["picture"]).is_file(), look["id"])
            self.assertTrue([a for a in styles.all_avatars(ROOT) if styles.style_of(a) == look["id"]], look["id"])

    def test_faceless_faces_are_empty_and_voxel_faces_are_hard_pixels(self):
        blank = face_state.draw(record("s06:ash")["face"]["traits"], "happy", 0.9)
        self.assertIsNone(blank.getbbox())
        alpha = face_state.draw(record("s05:tavi")["face"]["traits"], "surprised", 0.9).getchannel("A")
        self.assertEqual({v for _, v in alpha.getcolors(1024)}, {0, 255})


class PickALookFirst(unittest.TestCase):
    def test_new_work_needs_a_look_and_old_projects_do_not(self):
        for text in ("make me a video", "give me video ideas", "make me a roblox video"):
            self.assertTrue(oddtown.route(text)["needs_style"], text)
        self.assertEqual(oddtown.route("make a voxel short")["style"], "style_05")
        self.assertEqual(oddtown.route("make an anime style video")["style"], "style_07")
        self.assertIsNone(oddtown.route("write it as an anime production script")["style"])
        self.assertFalse(oddtown.route("make a voxel short")["needs_style"])
        self.assertFalse(oddtown.route("resume my project")["needs_style"])

    def test_the_picker_shows_only_looks(self):
        text = oddtown.menu()
        self.assertIn("PICK A LOOK FIRST", text)
        self.assertNotIn("Producer instructions", text)
        self.assertNotIn("script lock", text)

    def test_the_instructions_arrive_with_the_pick(self):
        text = oddtown.menu("style_02")
        self.assertIn("Producer instructions", text)
        self.assertEqual(oddtown.menu("1").splitlines()[0], oddtown.menu(oddtown.ready_styles()[0]["id"]).splitlines()[0])
        self.assertIn("no such look", oddtown.menu("banana"))

    def test_a_look_that_is_not_built_is_not_offered_as_built(self):
        built = [s for s in oddtown.ready_styles() if s["id"] != "style_03"]
        with mock.patch.object(oddtown, "ready_styles", lambda: built):
            self.assertIn("is not built yet", oddtown.menu("style_03"))


if __name__ == "__main__":
    unittest.main()
