"""Phase 2 stabilization regressions (Python only, no Blender): clock geometry and narration audit, the board-light
presets, the sky-exposure test, furniture/actor occlusion and board-text continuity on real story plans.

The known-bad fixture (tests/fixtures/bb_defects) is the Phase 1B benchmark plan as it was committed with 36 `check`
problems; the live bounce/clips/blackboard_1b has the corrected shots and must stay clean.
"""
import copy
import json
import math
import os
import sys
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), *(str(ROOT / sub) for sub in ("bounce/core", "bounce/moves", "bounce/camera", "bounce/render",
                                                           "bounce/tools"))]
for _m in ("bpy", "mathutils"):
    sys.modules.setdefault(_m, types.ModuleType(_m))
sys.modules["mathutils"].Vector = lambda *a: a
import clock_audit  # noqa: E402
import clockmath  # noqa: E402
import cine  # noqa: E402
import lighting_presets as LP  # noqa: E402

FIXTURE = ROOT / "tests" / "fixtures" / "bb_defects"
LIVE = ROOT / "bounce" / "clips" / "blackboard_1b"
ROOM204 = ROOT / "bounce" / "clips" / "room204_loop"


def _load(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


class ClockGeometry(unittest.TestCase):
    def test_hands_agree_with_the_numerals(self):
        """The hour hand at H:00 must point at numeral H, using the dial's own numeral formula (school_props.clock)."""
        for hour in range(1, 13):
            a = math.radians(hour * 30)
            numeral = (-0.428 * math.sin(a), 0.428 * math.cos(a))         # (world x, world z) of the label
            hand_x, hand_z = clockmath.tip_xz(clockmath.blender_y_deg(clockmath.hand_angles(hour, 0)[0]))
            self.assertAlmostEqual(hand_x / math.hypot(hand_x, hand_z), numeral[0] / 0.428, places=6, msg=hour)
            self.assertAlmostEqual(hand_z / math.hypot(hand_x, hand_z), numeral[1] / 0.428, places=6, msg=hour)

    def test_asymmetric_times_read_back_correctly(self):
        """6:00 and 12:00 hide a mirrored clock; these do not."""
        for h, m in ((3, 0), (9, 0), (3, 7), (3, 6), (12, 15), (5, 40), (10, 10)):
            ha, ma = clockmath.hand_angles(h, m)
            rh, rm = clockmath.read_time(clockmath.blender_y_deg(ha), clockmath.blender_y_deg(ma))
            self.assertEqual((rh, round(rm, 6)), (h, float(m)), (h, m))

    def test_the_old_mirrored_rotation_is_detected(self):
        """Positive control: the Phase 1B code set rotation_euler.y = +angle, which read 3:06 as 8:54."""
        ha, ma = clockmath.hand_angles(3, 6)
        h, m = clockmath.read_time(ha, ma)
        self.assertEqual((h, round(m)), (8, 54))

    def test_rewind_lands_exactly_on_the_target_for_any_number_of_turns(self):
        """Codex review 2026-12-04: the hour hand was dragged 30 degrees per turn, so a one-turn rewind to 3:07 read 2:07."""
        for turns in (0, 1, 2, 3):
            for fr, to in (((3, 7), (3, 6)), ((12, 0), (9, 30)), ((5, 59), (6, 1))):
                ha, ma = clockmath.rewind_angles(fr[0], fr[1], to[0], to[1], turns, 1.0)
                h, m = clockmath.read_time(clockmath.blender_y_deg(ha), clockmath.blender_y_deg(ma))
                self.assertEqual((h, round(m, 6)), (to[0], float(to[1])), (turns, fr, to))
            ha, ma = clockmath.rewind_angles(3, 7, 3, 6, turns, 0.0)          # and starts on the `from` time
            self.assertEqual(clockmath.read_time(clockmath.blender_y_deg(ha), clockmath.blender_y_deg(ma))[0], 3)

    def test_rewind_takes_the_short_way_round_the_dial(self):
        """Codex pass 2: 12:02 -> 11:58 moved the minute hand 336 degrees forward."""
        h, m = clockmath.rewind_angles(12, 2, 11, 58, 0, 0.5)
        self.assertLess(m, clockmath.hand_angles(12, 2)[1])                      # going back
        h1, m1 = clockmath.rewind_angles(12, 2, 11, 58, 0, 1.0)
        self.assertEqual(clockmath.read_time(clockmath.blender_y_deg(h1), clockmath.blender_y_deg(m1))[0], 11)
        h2, m2 = clockmath.rewind_angles(11, 58, 12, 2, 0, 1.0)                  # and forward the short way
        self.assertAlmostEqual((m2 - clockmath.hand_angles(11, 58)[1]), 24.0, places=6)
        for bad in (0.5, -1):
            with self.assertRaises(ValueError):
                clockmath.rewind_angles(3, 7, 3, 6, bad, 1.0)

    def test_a_delayed_clock_set_shows_from_the_first_frame(self):
        """fx.clock keys a plain set at frame 1, so a beat whose only clock effect comes late already shows that time."""
        plan = {"beats": [{"text": "three oh seven", "fx": [{"kind": "clock", "to": "3:07", "at": 2.0}]}]}
        tm = {"words": ["three", "oh", "seven"], "times": [[0, .4], [.5, .8], [.9, 1.3]], "duration": 3}
        self.assertEqual(clock_audit.audit(plan, tm), [])

    def test_the_default_pose_the_audit_assumes_is_the_props_pose(self):
        """A beat that sets no clock is drawn with the prop's built-in hand angles (school_props.py): 1:50."""
        src = (ROOT / "blender/school_props.py").read_text(encoding="utf8")
        self.assertIn('("Clock_Hand_Hour",.30,.045,-54,', src)
        self.assertIn('("Clock_Hand_Minute",.46,.029,62,', src)
        h, m = clockmath.read_time(-54.0, 62.0)
        self.assertEqual((h, round(m)), clock_audit.DEFAULT)

    def test_each_beat_starts_with_the_default_clock(self):
        """Every beat is a fresh Blender scene: a time set in one beat is gone in the next unless that beat sets it again."""
        plan = {"beats": [{"text": "one two three", "fx": [{"kind": "clock", "to": "3:07", "at": 0}]},
                          {"text": "three oh seven", "fx": []}]}
        tm = {"words": "one two three three oh seven".split(), "times": [[i, i + .5] for i in range(6)], "duration": 6}
        self.assertTrue(any("3:07" in p and "1:50" in p for p in clock_audit.audit(plan, tm)), clock_audit.audit(plan, tm))
        plan["beats"][1]["fx"] = [{"kind": "clock", "to": "3:07", "at": 0}]
        self.assertEqual(clock_audit.audit(plan, tm), [])

    def test_effects_use_the_helper(self):
        src = (ROOT / "bounce/render/fx.py").read_text(encoding="utf8")
        self.assertNotIn("rotation_euler.y = math.radians(ang)", src)
        self.assertEqual(src.count("clockmath.blender_y_deg("), 2)


class ClockAgreesWithNarration(unittest.TestCase):
    def setUp(self):
        self.plan, self.tm = _load(ROOM204 / "plan.json"), _load(ROOM204 / "timings.json")

    def test_room204_has_no_mismatch(self):
        self.assertEqual(clock_audit.audit(self.plan, self.tm), [])

    def test_wrong_time_is_reported(self):
        plan = copy.deepcopy(self.plan)
        for e in plan["beats"][8]["fx"]:                    # "At three oh six, the chalk wrote back": show 3:09 instead
            if e["kind"] == "clock":
                e["to"] = "3:09"
        problems = clock_audit.audit(plan, self.tm)
        self.assertTrue(any("3:06" in p and "3:09" in p for p in problems), problems)

    def test_hypothetical_times_need_a_reasoned_waiver(self):
        plan = copy.deepcopy(self.plan)
        plan["clock_waivers"] = [{"word": 126}]
        self.assertTrue(any("no reason" in p for p in clock_audit.audit(plan, self.tm)))
        plan["clock_waivers"] = []
        self.assertEqual(len(clock_audit.audit(plan, self.tm)), 2)          # words 126 and 136
        plan["clock_waivers"] = [{"word": 3, "reason": "x"}]
        self.assertTrue(any("not a narrated clock time" in p for p in clock_audit.audit(plan, self.tm)))

    def test_a_rewind_that_starts_after_the_word_is_not_a_mismatch(self):
        ev = [(0.0, 0.0, None, (3, 7)), (5.0, 5.2, (3, 7), (3, 6))]
        self.assertEqual(clock_audit.shown_between(ev, 4.0, 5.05), {(3, 7)})
        self.assertEqual(clock_audit.shown_between(ev, 5.3, 6.0), {(3, 6)})


class BoardLight(unittest.TestCase):
    def test_dim_presets_light_the_board(self):
        """Measured 2026-12-04: with these presets nothing lit the board face and it rendered black."""
        for name in ("suspense", "dramatic_confrontation", "night_interior", "supernatural_mystery"):
            self.assertGreaterEqual(LP.resolve(name)[1].get("board_fill", 0), 250, name)

    def test_bright_presets_keep_their_look(self):
        for name in ("bright_everyday", "warm_afternoon", "comedy", "bright_daytime_classroom"):
            self.assertEqual(LP.resolve(name)[1].get("board_fill", 0), 0, name)

    def test_light_is_wired_into_the_room(self):
        src = (ROOT / "bounce/render/lighting_presets.py").read_text(encoding="utf8")
        self.assertIn('"BoardWash"', src)


class SkyExposure(unittest.TestCase):
    """The cut-away classroom has no outside walls: a camera may sit outside, but must not see past the room."""

    def cam(self, pos, target, fov):
        return dict(pos=pos, target=target, roll=0.0, fov=fov, sx=0.0, sy=0.0)

    def test_inside_camera_sees_no_sky(self):
        self.assertEqual(cine.sky_fraction(self.cam((0, 5, 4), (0, -9, 4), 40)), 0.0)

    def test_outside_camera_looking_across_the_room_sees_no_sky(self):
        self.assertLess(cine.sky_fraction(self.cam((0, 14, 4), (0, -9, 4.5), 40)), 0.03)

    def test_outside_camera_above_the_room_top_sees_sky(self):
        self.assertGreater(cine.sky_fraction(self.cam((0, 14, 10.0), (0, -9, 8.5), 55)), 0.2)

    def test_looking_away_from_the_room_sees_sky_and_ground_only(self):
        self.assertGreater(cine.sky_fraction(self.cam((0, 14, 4), (0, 40, 9), 50)), 0.1)


def _problems(clip, beats):
    """Run the real shot checks (the ones `make_video.py check` runs) on the listed beats of a clip folder."""
    import make_video
    import shot_check
    st = make_video._story(str(clip))
    out = {}
    for i in beats:
        os.environ["SEG"] = str(i)
        S = st.build(i)
        out[i] = shot_check.check(S)
    return out


class ShotRegressions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old = _problems(FIXTURE, (0, 1, 3, 4, 6))
        cls.new = _problems(LIVE, range(7))

    def test_chair_hides_kai_is_found_in_the_old_plan(self):
        self.assertTrue(any("OCCLUDED: chair_4 hides kai" in m for m in self.old[1]), self.old[1])

    def test_actor_hiding_actor_is_found_in_the_old_plan(self):
        self.assertTrue(any("OCCLUDED: nora hides kai" in m for m in self.old[3]), self.old[3])
        self.assertTrue(any("BLOCK: nora stands between the lens and kai" in m for m in self.old[6]), self.old[6])

    def test_actor_standing_in_front_of_a_prop_insert_is_found(self):
        """Phase 1B beat 6: the mug insert was filmed through Kai's legs (a still showed only blue jeans)."""
        self.assertTrue(any("OCCLUDED: kai hides the mug" in m for m in self.old[6]), self.old[6])

    def test_sky_over_the_room_is_found_in_the_old_plan(self):
        self.assertTrue(any(m.startswith("shot 0.9-2.1s EXTERIOR") and "sky or void" in m for m in self.old[0]), self.old[0])

    def test_outside_camera_that_sees_only_the_room_is_not_flagged(self):
        """Old validator flagged any camera outside the room: beats 4 and 5 showed no sky at all."""
        self.assertFalse(any("EXTERIOR" in m for m in self.old[4]), self.old[4])

    def test_the_corrected_benchmark_has_no_shot_problems(self):
        self.assertEqual({i: m for i, m in self.new.items() if m}, {})

    def test_old_words_behind_actors_are_not_this_beats_subject(self):
        """Beat 5 stages 'DETENTION 100 DAYS' left from beat 4 behind Vance: no TEXT problem. Words revealed in the beat
        stay checked: the old beat 1 insert cut 'ZERO GRAVITY' at the frame edge and must still be reported."""
        self.assertFalse(any("TEXT" in m for m in self.old[4]), self.old[4])
        self.assertTrue(any("TEXT" in m for m in self.old[1]), self.old[1])


class Continuity(unittest.TestCase):
    def test_board_words_stay_until_replaced(self):
        """Words revealed in a beat are on the board (show 0) in every later beat until different words replace them."""
        for clip in (LIVE, ROOM204):
            beats = _load(clip / "plan.json")["beats"]
            on_board = {}
            for i, b in enumerate(beats):
                now = {}
                for s in b.get("signs", []):
                    key = tuple(round(v, 1) for v in s.get("pos", (0, 0, 0)))
                    now[key] = s
                for key, text in on_board.items():
                    if key not in now:
                        continue
                    s = now[key]
                    if s["text"] == text:
                        self.assertEqual(s.get("show", 0), 0, "%s beat %d re-reveals %r" % (clip.name, i, text))
                # words that were on the board and are not replaced here must be listed again (otherwise they vanish)
                for key, text in list(on_board.items()):
                    if key not in now:
                        if any(abs(k[0] - key[0]) < 0.5 and abs(k[2] - key[2]) < 0.5 for k in now):
                            on_board.pop(key)
                        else:
                            self.fail("%s beat %d: the words %r vanished from the board without being replaced or hidden" % (
                                clip.name, i, text))
                for key, s in now.items():
                    on_board[key] = s["text"]
                    if "hide" in s:
                        on_board.pop(key)

    def test_every_beat_has_one_lighting_preset_that_exists(self):
        for clip in (LIVE, ROOM204):
            for i, b in enumerate(_load(clip / "plan.json")["beats"]):
                if b.get("lighting"):
                    LP.resolve(b["lighting"])


PROBE = r'''
import sys, bpy
sys.path[:0] = [%(render)r, %(core)r, %(blender)r]
import fx
for n in ("Clock_Hand_Hour", "Clock_Hand_Minute", "Clock_Hand_Second"):
    bpy.context.scene.collection.objects.link(bpy.data.objects.new(n, None))
fx.clock({"kind": "clock", "from": "3:08", "to": "3:07", "turns": 1, "t": 0.5, "dur": 0.6}, 24)
fx.clock({"kind": "clock", "from": "3:07", "to": "3:06", "turns": 0, "t": 3.0, "dur": 0.6}, 24)
sc = bpy.context.scene
def ang(f):
    sc.frame_set(f)
    return bpy.data.objects["Clock_Hand_Minute"].rotation_euler.y
vals = [ang(f) for f in range(40, 70)]          # after the first move ends (about frame 27), before the second starts (about frame 73)
print("RESULT", max(vals) - min(vals))
'''


@unittest.skipUnless(Path("C:/Program Files/Blender Foundation/Blender 3.6/blender.exe").exists(), "Blender 3.6 not installed")
class ClockInsideBlender(unittest.TestCase):
    def test_hands_do_not_spin_between_two_clock_effects(self):
        """Codex pass 2: a one-turn rewind ends at -318 degrees and the next effect starts at +42: without a held key Blender
        interpolates a full extra spin across the hold."""
        import subprocess
        import tempfile
        script = Path(tempfile.mkdtemp()) / "probe.py"
        script.write_text(PROBE % dict(render=str(ROOT / "bounce/render"), core=str(ROOT / "bounce/core"), blender=str(ROOT / "blender")))
        out = subprocess.run(["C:/Program Files/Blender Foundation/Blender 3.6/blender.exe", "-b", "--python", str(script)],
                             capture_output=True, text=True, timeout=120)
        line = next((l for l in out.stdout.splitlines() if l.startswith("RESULT")), out.stdout[-600:] + out.stderr[-600:])
        self.assertTrue(line.startswith("RESULT"), line)
        self.assertLess(float(line.split()[1]), 1e-4, line)           # held: the hand does not move during the hold


if __name__ == "__main__":
    unittest.main()
