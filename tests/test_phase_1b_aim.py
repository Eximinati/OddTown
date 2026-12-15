import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / sub) for sub in ("bounce/core", "bounce/moves")]
import act
import aim
import anim
import face_state
import persona

TARGETS = {
    "board": (0., -9.7, 5.2), "Kai": (-7.4, -2.8, 4.58),
    "Nora": (-3.4, -2.6, 4.58), "Vance": (2.8, -7., 4.58),
}
STANCES = {
    "front": (0., -4., 180.), "three-quarter": (4., -5., 162.), "side": (5., -8., 180.),
    "near": (-1.5, -8.4, 220.), "far": (2.5, 6., 194.), "reverse": (-1., -1., 5.),
    "walking lean": (2.8, -1., 165.), "student-facing": (-6., -8., 12.),
}


def stance(name):
    x, y, yaw = STANCES[name]
    actor = anim.Actor(name, x=x, y=y, yaw=yaw)
    if name == "walking lean":
        actor.key(0., {"torso.pitch": 10., "torso.roll": -9., "torso.twist": 14., "head.turn": -23.,
                       "root.z": .12, "root.pivot": .65})
    return actor


class Targeting(unittest.TestCase):
    def within_limits(self, result):
        for channel, value in result["channels"].items():
            low, high = aim.ARM_LIMITS[channel.split(".")[1]]
            self.assertTrue(low <= value <= high, (channel, value))

    def test_classroom_marks_from_eight_stances(self):
        hits = {name: set() for name in TARGETS}
        for name in STANCES:
            actor = stance(name)
            for label, target in TARGETS.items():
                for side in ("l", "r"):
                    with self.subTest(stance=name, target=label, side=side):
                        result = aim.solve_point(actor, 0., target, side)
                        self.within_limits(result)
                        if label == "board":
                            self.assertEqual(result["reachable"], name not in ("reverse", "student-facing"))
                        if result["reachable"]:
                            hits[label].add(side)
                            self.assertLess(aim.pointing_error_deg(actor, 0., target, result), 4.)
        self.assertTrue(all(arms == {"l", "r"} for arms in hits.values()), hits)

    def test_rear_target_suggests_turn_and_nearer_arm(self):
        actor = anim.Actor("rear")
        target = (4., -6., 4.5)
        result = aim.solve_point(actor, 0., target)
        self.assertFalse(result["reachable"])
        self.assertEqual(result["side"], "r")
        self.assertEqual(result, aim.solve_point(actor, 0., target))
        self.within_limits(result)
        actor.key(0., {"root.yaw": result["body_turn"]})
        turned = aim.solve_point(actor, 0., target)
        self.assertTrue(turned["reachable"])
        self.assertLess(aim.pointing_error_deg(actor, 0., target, turned), 4.)

    def test_cross_body_stop_and_vertical_ray(self):
        actor = anim.Actor("limits")
        cross = aim.solve_point(actor, 0., (2., 1., 3.5), "l")
        self.assertFalse(cross["reachable"])
        self.within_limits(cross)
        target = (1., 0., 10.)
        vertical = aim.solve_point(actor, 0., target, "r")
        self.assertTrue(vertical["reachable"])
        self.assertLess(aim.pointing_error_deg(actor, 0., target, vertical), .01)

    def test_rest_axis_hits_tip_not_arm_centre(self):
        actor = anim.Actor("rest")
        target = (2., 0., .5)
        zero = {"side": "r", "channels": {}}
        self.assertAlmostEqual(aim.pointing_error_deg(actor, 0., target, zero), 0., places=5)

    def test_torso_lead_re_solve_matches_actual_pivoted_pose(self):
        actor = stance("walking lean")
        target = TARGETS["board"]
        lead = aim.solve_point(actor, 0., target)["torso_lead"]
        corrected = aim.solve_point(actor, 0., target, torso_twist=lead)
        actor.key(0., {"torso.twist": lead})
        self.assertLess(aim.pointing_error_deg(actor, 0., target, corrected), .01)

    def test_strict_point_leads_with_gaze_and_holds_then_releases(self):
        actor = stance("three-quarter")
        persona.attach(actor, face_state.load_record("vance"), 2.)
        start = .4
        target = TARGETS["board"]
        end = persona.point_once(actor, start, at_xyz=target, side="r")
        actor.prepare(2.)
        self.assertNotEqual(actor.gaze_keys[0][1], "center")
        for frame in (9, 11):
            sample = start + frame * act.F
            self.assertLess(aim.pointing_error_deg(actor, sample, target, {"side": "r", "channels": {}}), 4.)
        self.assertEqual(actor.value("rarm.swing", end), 0.)

    def test_point_xy_with_height_uses_same_xyz_path(self):
        target = TARGETS["board"]
        xy, xyz = stance("three-quarter"), stance("three-quarter")
        act.point(xy, 0., target[:2], side="r", target_height=target[2])
        act.point(xyz, 0., side="r", at_xyz=target)
        self.assertEqual(xy.sample(.5), xyz.sample(.5))
        self.assertLess(aim.pointing_error_deg(xyz, .5, target, {"side": "r", "channels": {}}), 4.)


if __name__ == "__main__":
    unittest.main()
