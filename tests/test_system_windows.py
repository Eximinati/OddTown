"""System windows (above a head / top of screen), the checks for things in front of faces, and what goes with them."""
import json
import math
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT] + [os.path.join(ROOT, "bounce", p) for p in ("core", "tools", "moves", "camera")] + [os.path.join(ROOT, "tools")]

import anim  # noqa: E402
import oddtown  # noqa: E402
import overlay_check  # noqa: E402
import plan_story  # noqa: E402
import syswin  # noqa: E402
import whisper_times  # noqa: E402


def scene(avatar="s08:tao", duration=2.0, **cam):
    S = anim.Scene(duration=duration)
    a = S.actor("a", avatar=avatar, x=0.0, y=0.0, yaw=0.0)
    view = dict(tx=0, ty=0, tz=4.2, dist=13, az=0, el=5, fov=40)
    view.update(cam)
    S.cut(0.0, **view)
    return S, a


def sign(**kw):
    d = dict(kind="sign", text="LV. 1", pos=(0.0, 0.0, 6.4), vis=[[0.0, True]], show=0.0, style="holo", size=1.0, name="sign")
    d.update(kw)
    return d


class Maths(unittest.TestCase):
    def test_project_and_unproject_agree_with_roll_and_shift(self):
        cam = dict(pos=(3.0, 9.0, 7.0), target=(0.0, 0.0, 4.0), roll=12.0, fov=42.0, sx=0.05, sy=-0.08)
        x, y, d = syswin.project(cam, syswin.unproject(cam, 0.11, -0.2, 6.0))
        self.assertAlmostEqual(x, 0.11, 6)
        self.assertAlmostEqual(y, -0.2, 6)
        self.assertAlmostEqual(d, 6.0, 6)


class FollowWindow(unittest.TestCase):
    def layout(self, S, p, t=1.0):
        S.prepare()
        return syswin.layout(S, p, t)

    def test_sits_above_the_head_and_inside_the_frame(self):
        S, a = scene(dist=17)
        p = sign(follow="a")
        g = self.layout(S, p)
        wu, above, below = syswin.extents(p["text"], p["style"])
        top = syswin.project(g["cam"], syswin.head_box(a, 1.0)[1])[1]
        self.assertGreater(g["y"] - below * g["s"], top)
        self.assertLessEqual(g["y"] + above * g["s"], syswin.TOP + 1e-9)
        self.assertLessEqual(abs(g["x"]) + wu * g["s"] / 2, syswin.aspect() / 2)

    def test_moves_with_a_walking_character(self):
        S, a = scene(dist=20)
        a.ch["root.x"].key(0.0, 2.5, "smooth")
        a.ch["root.x"].key(1.6, -2.5, "smooth")
        p = sign(follow="a")
        S.prepare()
        self.assertGreater(abs(syswin.layout(S, p, 0.1)["x"] - syswin.layout(S, p, 1.8)["x"]), 0.1)

    def test_a_very_big_screen_window_still_touches_the_top_edge_zone(self):
        S, _a = scene()
        p = sign(hud=True, size=3.0, text="A VERY LONG STATUS MESSAGE")
        S.prepare()
        g = syswin.layout(S, p, 1.0)
        above = syswin.extents(p["text"], p["style"])[1]
        self.assertAlmostEqual(g["y"] + above * g["s"], syswin.TOP, 6)

    def test_hidden_when_the_character_is_out_of_the_picture(self):
        S, a = scene(tx=40)
        self.assertIsNone(self.layout(S, sign(follow="a")))


class ScreenWindow(unittest.TestCase):
    def test_same_place_on_screen_before_and_after_a_cut(self):
        S, _a = scene()
        S.cut(1.0, tx=1, ty=0, tz=5, dist=7, az=60, el=20, fov=55)
        p = sign(hud=True, pos=None)
        S.prepare()
        one, two = syswin.layout(S, p, 0.5), syswin.layout(S, p, 1.5)
        self.assertAlmostEqual(one["x"], two["x"], 6)
        self.assertAlmostEqual(one["y"], two["y"], 6)
        self.assertAlmostEqual(one["s"], two["s"], 6)

    def test_track_faces_the_camera_and_is_the_only_thing_the_bake_changes(self):
        S, _a = scene()
        flat = dict(kind="box", name="b", pos=(5.0, 0.0, 0.0), size=(1.0, 1.0, 1.0))
        S.props += [flat, sign(hud=True)]
        S.prepare()
        props = S._baked_props(24)
        self.assertIs(props[0], flat)
        self.assertNotIn("track", S.props[1])
        self.assertEqual(len(props[1]["track"]), 48)
        self.assertGreater(props[1]["track"][-1][5], 0.9)          # towards the camera, which is on the +y side


class Checks(unittest.TestCase):
    def check(self, S):
        return overlay_check.check(S)

    def test_a_window_read_from_behind_is_caught_and_yaw_fixes_it(self):
        S, _a = scene(az=180, dist=14)
        S.props.append(sign(pos=(0.0, -0.0, 7.4)))
        self.assertTrue(any("behind" in m for m in self.check(S)))
        S.props[-1]["yaw"] = 180.0
        self.assertFalse(any("behind" in m for m in self.check(S)))

    def test_a_window_outside_the_frame_is_caught(self):
        S, _a = scene()
        S.props.append(sign(pos=(30.0, 0.0, 6.0)))
        self.assertTrue(any("out of the picture" in m for m in self.check(S)))

    def test_a_window_over_a_face_is_caught(self):
        S, _a = scene()
        S.props.append(sign(pos=(0.0, 2.0, 4.6)))
        self.assertTrue(any("covers a's face" in m for m in self.check(S)))

    def test_a_window_pushed_aside_from_its_head_is_caught(self):
        S, _a = scene(dist=17, tx=-3.0)                              # the character stands at the edge of the picture
        S.props.append(sign(follow="a", text="DEMON LORD\nLevel 900"))
        self.assertTrue(any("not over a's head" in m for m in self.check(S)))

    def test_a_percent_sign_in_a_window_does_not_break_the_check(self):
        S, _a = scene(az=180, dist=14)
        S.props.append(sign(pos=(0.0, 0.0, 7.4), text="HP 100% FULL"))
        self.assertTrue(any("HP 100% FULL" in m and "behind" in m for m in self.check(S)))

    def test_a_good_window_is_clean(self):
        S, _a = scene(dist=17)
        S.props.append(sign(follow="a"))
        self.assertEqual(self.check(S), [])

    def held(self, avatar, swing, raise_):
        S, a = scene(avatar, dist=11)
        a.held = [["mooncake", 0.0, 2.0]]
        a.ch["rarm.swing"].default, a.ch["rarm.raise"].default = swing, raise_
        return self.check(S)

    def test_an_item_held_up_in_front_of_the_face_is_caught(self):
        self.assertTrue(any("covers a's face" in m for m in self.held("s08:mei", 88.0, -4.0)))

    def test_a_waiver_in_the_beat_lets_a_deliberate_drink_through(self):
        S, a = scene("s08:mei", dist=11)
        a.held = [["mooncake", 0.0, 2.0]]
        a.ch["rarm.swing"].default, a.ch["rarm.raise"].default = 88.0, -4.0
        S.face_cover_ok = {"a": "she takes a bite"}
        self.assertEqual(self.check(S), [])

    def test_a_long_thin_item_is_not_judged_by_its_box(self):
        S, a = scene("s08:mei", dist=11)
        a.held = [["staff_crystal", 0.0, 2.0]]
        a.ch["rarm.swing"].default, a.ch["rarm.raise"].default = 88.0, -4.0
        self.assertEqual(self.check(S), [])

    def test_the_same_item_held_low_and_wide_is_clean(self):
        self.assertEqual(self.held("s08:mei", 48.0, 26.0), [])

    def test_an_item_in_front_of_somebody_else_is_caught(self):
        S, a = scene("s08:mei", dist=11)
        b = S.actor("b", avatar="s08:mei", x=30.0, y=0.0, yaw=0.0)
        b.ch["root.x"].default, b.ch["root.y"].default = 0.0, -3.0         # right behind the holder
        a.ch["root.x"].default = 0.0
        a.held = [["mooncake", 0.0, 2.0]]
        a.ch["rarm.swing"].default = 88.0
        self.assertTrue(any("covers b's face" in m for m in self.check(S)))

    def test_every_jointed_character_has_arm_sizes(self):
        import bounce.core.styles as styles
        jointed = [a for a in styles.all_avatars() if overlay_check.rig_dims(a)]
        for wanted in ("s01:bram", "s03:liora", "s04:bolt", "s05:rook", "s06:vesper", "s08:tao", "s08:mei"):
            self.assertIn(wanted, jointed)
        self.assertIsNone(overlay_check.rig_dims("s07:momo"))


class Plans(unittest.TestCase):
    def build(self, beat):
        with tempfile.TemporaryDirectory() as d:
            plan = dict(cast={"tao": "s08:tao", "mei": "s08:mei"}, belly=False, beats=[beat])
            with open(os.path.join(d, "plan.json"), "w", encoding="utf-8") as fh:
                json.dump(plan, fh)
            _fps, _segs, _frames_of, build = plan_story.load(d)
            return build(0)

    def beat(self, **kw):
        b = dict(text="One two three four five.", set="lantern_terrace", life=[0, 0], place={"tao": [1.6, 1, 0], "mei": [-1.6, 1, 0]},
                 shots=[dict(at="w0", cam=[0, 16, 5], to=[0, 1, 4.4], fov=42)])
        b.update(kw)
        return b

    def test_follow_and_hud_signs_from_a_plan(self):
        S = self.build(self.beat(signs=[dict(text="LV. 1", follow="tao"), dict(text="QUEST", hud=True, style="jade")]))
        signs = [p for p in S.props if p["kind"] == "sign"]
        self.assertEqual((signs[0]["follow"], signs[0]["style"]), ("tao", "holo"))
        self.assertEqual((signs[1]["hud"], signs[1]["style"]), (True, "jade"))

    def test_mistakes_in_a_sign_are_refused(self):
        with self.assertRaises(ValueError):
            self.build(self.beat(signs=[dict(text="X", follow="nobody")]))
        with self.assertRaises(ValueError):
            self.build(self.beat(signs=[dict(text="X", hud=True, style="chalk")]))

    def test_a_touch_from_the_first_word_covers_the_first_frame(self):
        S = self.build(self.beat(contacts=[["tao", "mei", "w0", "end"]]))
        self.assertEqual(S.contacts[0][1], 0.0)


class Voice(unittest.TestCase):
    WORDS = "Ding! Level one hundred.".split()

    def test_whisper_words_keep_order_and_fill_what_it_skipped(self):
        heard = [("Level", 0.6, 0.9), ("100.", 0.95, 1.6)]
        got = whisper_times.merge(self.WORDS, heard, 2.0)
        self.assertEqual(len(got), 4)
        self.assertEqual(got[1], [0.6, 0.9])
        for (a, b), (c, _d) in zip(got, got[1:]):
            self.assertLessEqual(a, b)
            self.assertLessEqual(b, c + 1e-9)
        self.assertLessEqual(got[-1][1], 2.0)


class Search(unittest.TestCase):
    def test_the_asset_search_finds_the_system_windows(self):
        records = oddtown.build_index()
        for words in ("system window", "level above head", "quest"):
            self.assertIn("window:holo", [r["id"] for r in oddtown.search(records, words)], words)


    def test_no_word_starts_after_the_end_of_the_clip(self):
        heard = [("a", 0.1, 0.3), ("b", 0.4, 0.6), ("c", 1.9, 2.4), ("d", 2.3, 2.8), ("e", 2.6, 3.0)]
        got = whisper_times.merge(list("abcde"), heard, 2.0)
        for start, end in got:
            self.assertLess(start, 2.0)
            self.assertLessEqual(start, end)
            self.assertLessEqual(end, 2.0)


class Looks(unittest.TestCase):
    def test_the_user_can_leave_the_look_to_us(self):
        for text in ("make a video, you choose the look", "you pick. make me a short", "make a video in any style you like",
                     "make a video, you decide everything", "make a video and pick the style for me"):
            r = oddtown.route(text)
            self.assertTrue(r["auto_style"] and not r["needs_style"], text)

    def test_we_still_ask_by_default(self):
        for text in ("make a video about a rooster", "make a video, you choose the title",
                     "make sure the script can use any style if required, make a video",
                     "make a video, you choose what happens", "make a video, you decide the plot",
                     "make a video, you pick the cast", "make a video, you pick the setting"):
            r = oddtown.route(text)
            self.assertTrue(r["needs_style"] and not r.get("auto_style"), text)


if __name__ == "__main__":
    unittest.main()
