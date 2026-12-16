import os
import sys
import unittest

B = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bounce")
sys.path[:0] = [os.path.join(B, d) for d in ("core", "moves", "camera", "tools")]
import anim  # noqa: E402
import plan_story as P  # noqa: E402
import shots as C  # noqa: E402


class Direction(unittest.TestCase):
    def test_face_only_actors_get_a_body_action(self):
        beat = {"place": {"a": [0, 0, 0], "b": [8, 0, 0]},
                "do": [{"who": "a", "do": "face", "face": "shock", "at": "w2"},
                       {"who": "b", "do": "face", "face": "joy", "at": "w3"}]}
        do = P.auto_body(beat)
        self.assertEqual([d["do"] for d in do[:2]], ["backwards", "hop"])
        self.assertEqual(do[2:], beat["do"])                    # the plan's own entries stay, and stay last

    def test_directed_actors_and_opted_out_beats_are_left_alone(self):
        walk = {"do": [{"who": "a", "do": "walk", "to": [1, 0]}, {"who": "a", "do": "face", "face": "joy"}]}
        self.assertEqual(P.auto_body(walk), walk["do"])
        off = {"auto_body": False, "do": [{"who": "a", "do": "face", "face": "joy"}]}
        self.assertEqual(P.auto_body(off), off["do"])

    def test_a_push_moves_the_camera_not_just_the_lens(self):
        S = anim.Scene("t", duration=2.0)
        a = S.actor("a", avatar="red")
        cam = C.shot(S, 0.0, a, move="push", amount=0.3, drift=0.0)
        first, last = cam.sample(0.0), cam.sample(2.0)
        travelled = sum((first["pos"][i] - last["pos"][i]) ** 2 for i in range(3)) ** 0.5
        self.assertGreater(travelled, 2.0)
        self.assertAlmostEqual(first["fov"], last["fov"], places=3)

    def test_auto_angles_never_jump_cut_or_go_behind(self):
        for (size, _, az), (size2, _, az2) in zip(P.AUTO, P.AUTO[1:] + P.AUTO[:1]):
            self.assertTrue(abs(az - az2) >= 30 or size != size2)
            self.assertLessEqual(abs(az), 60)


if __name__ == "__main__":
    unittest.main()
