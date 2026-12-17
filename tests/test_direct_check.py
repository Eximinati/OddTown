"""The direction rules (user, 2026-12-17, from watching the demo): show the town, show who is speaking, show the face when
the line is about a feeling, put the camera on a character when they are introduced, and nobody walks backwards for no reason."""
import copy
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in ("bounce/core", "bounce/moves", "bounce/camera", "bounce/render", "bounce/tools", "tools"):
    sys.path.insert(0, os.path.join(ROOT, *p.split("/")))
import plan_story as P  # noqa: E402
import direct_check as D  # noqa: E402
import act as A  # noqa: E402
import voice_sfx as V  # noqa: E402

with open(os.path.join(ROOT, "examples", "demo", "plan.json"), encoding="utf8") as f:
    DEMO = json.load(f)


def findings(plan, beat):
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, "plan.json"), "w", encoding="utf8") as f:
            json.dump(plan, f)
        director = D.Director(d)
        return director.check_beat(beat, P.build_beat(director.plan, beat))


def tags(found):
    return {x.split(":")[0] for x in found}


class TheDemo(unittest.TestCase):
    def setUp(self):
        self.p = copy.deepcopy(DEMO)

    def test_the_demo_passes_every_rule(self):
        for i in range(len(DEMO["beats"])):
            self.assertEqual(findings(DEMO, i), [], "beat %d" % i)

    def test_in_this_town_over_a_close_shot(self):
        self.p["beats"][0]["shots"][0] = {"at": 0, "type": "medium", "on": "leo"}
        self.p["beats"][0]["place"]["leo"] = [0, 0.5, 0]
        self.p["beats"][0]["do"] = [d for d in self.p["beats"][0]["do"] if d["do"] != "run"]
        self.assertIn("ESTABLISH", tags(findings(self.p, 0)))

    def test_nobody_says_the_name(self):
        b = self.p["beats"][3]
        b["do"] = [d for d in b["do"] if d["do"] != "say"]
        self.assertIn("SPEAKER", tags(findings(self.p, 3)))

    def test_somebody_says_it_off_screen(self):
        self.p["beats"][3]["shots"] = [{"at": 0, "cam": [0, 60, 40], "to": [0, 120, 40], "fov": 30, "move": "hold"}]
        self.assertIn("SPEAKER", tags(findings(self.p, 3)))

    def test_hated_with_a_neutral_face(self):
        b = self.p["beats"][1]
        b["do"] = [d for d in b["do"] if d["do"] != "face"]
        self.assertIn("EMOTION", tags(findings(self.p, 1)))

    def test_hated_with_the_face_too_far_away(self):
        self.p["beats"][1]["shots"] = [{"at": 0, "cam": [0, 34, 16], "to": [0, 0.5, 3], "fov": 50, "move": "hold", "on": "leo"}]
        self.assertIn("EMOTION", tags(findings(self.p, 1)))

    def test_mia_is_introduced_over_a_shot_of_leo(self):
        self.p["beats"][2]["shots"] = [{"at": 0, "type": "close", "on": "leo"}]
        self.assertIn("INTRO", tags(findings(self.p, 2)))

    def test_a_backwards_walk_the_line_never_asked_for(self):
        self.p["beats"][4]["do"].append({"who": "mia", "do": "backwards", "dist": 2.0, "dur": 1.0, "at": "w8"})
        self.assertIn("BACKSTEP", tags(findings(self.p, 4)))

    def test_backing_away_is_allowed_when_the_line_says_so(self):
        b = self.p["beats"][4]
        b["text"] = "So Mia slowly backs away."
        b["do"] = [{"who": "mia", "do": "backwards", "dist": 2.0, "dur": 1.0, "at": "w2"}]
        b.pop("signs"), b.pop("sfx"), b.pop("shots")
        self.assertNotIn("BACKSTEP", tags(findings(self.p, 4)))

    def test_a_waiver(self):
        b = self.p["beats"][1]
        b["do"] = [d for d in b["do"] if d["do"] != "face"]
        b["direct_ok"] = {"EMOTION": "we only see his back"}
        self.assertNotIn("EMOTION", tags(findings(self.p, 1)))

    def test_nobody_can_say_is_not_speech(self):
        self.assertIsNone(D.SPEECH.search("so leo changed his name to something nobody can say."))


class ActingInPlace(unittest.TestCase):
    def body(self, face, v2=True):
        beat = {"text": "Leo looked up.", "place": {"leo": [0, 0, 0]}, "do": [{"who": "leo", "do": "face", "face": face, "at": "w1"}]}
        return [d for d in P.auto_body(beat, v2) if d["do"] != "face"]

    def test_no_feeling_makes_anyone_walk_backwards(self):
        for face in ("worried", "sad", "scared", "shocked", "shy", "nervous", "surprised", "embarrassed", "tired", "confused"):
            self.assertFalse([d for d in self.body(face) if d["do"] == "backwards"], face)

    def test_the_pose_fits_the_feeling(self):
        for face, pose in (("sad", "slump"), ("scared", "cower"), ("furious", "fists"), ("disgusted", "yuck"),
                           ("embarrassed", "shy"), ("confused", "shrug")):
            self.assertEqual([d.get("pose") for d in self.body(face)], [pose], face)

    def test_older_videos_keep_the_way_they_were_drawn(self):
        self.assertEqual([d["do"] for d in self.body("worried", v2=False)], ["backwards"])

    def test_which_videos_get_it(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertFalse(P.acting2({}, d))
            self.assertTrue(P.acting2({"acting": 2}, d))
            with open(os.path.join(d, "project.json"), "w") as f:
                json.dump({"bible_required": True}, f)
            self.assertTrue(P.acting2({}, d))
            self.assertFalse(P.acting2({"acting": 1}, d))


class PosesAndGestures(unittest.TestCase):
    def test_every_pose_and_gesture_bakes(self):
        kinds = sorted(A.GESTURES)
        do = [{"who": "leo", "do": "pose", "pose": name, "at": 0.1} for name in sorted(A.POSES)]
        for d in do:
            plan = {"cast": {"leo": "red"}, "beats": [{"text": "one two three.", "set": "baseplate", "place": {"leo": [0, 0, 0]}, "do": [d], "life": [0, 0]}]}
            findings(plan, 0)
        for kind in kinds:
            plan = {"cast": {"leo": "red"}, "beats": [{"text": "one two three four five.", "set": "baseplate", "place": {"leo": [0, 0, 0]},
                    "do": [{"who": "leo", "do": "gesture", "kind": kind, "at": 0, "until": "w4"}], "life": [0, 0]}]}
            findings(plan, 0)

    def test_an_unknown_gesture_says_what_exists(self):
        with self.assertRaisesRegex(ValueError, "talk"):
            A.gesture(None, 0.0, 1.0, "moonwalk")

    def test_the_guide_only_names_things_that_exist(self):
        import re
        with open(os.path.join(ROOT, "production", "direction", "performance.md"), encoding="utf8") as f:
            text = f.read()
        for name in re.findall(r"`pose: ([a-z_]+)`", text):
            self.assertIn(name, A.POSES)
        for name in re.findall(r"`gesture: ([a-z_]+)`", text):
            self.assertIn(name, A.GESTURES)


class VoiceSounds(unittest.TestCase):
    def clip(self, d, spec):
        with open(os.path.join(d, "plan.json"), "w", encoding="utf8") as f:
            json.dump({"voice_sfx": spec}, f)
        return d

    def test_made_once_and_never_over_the_users_own_file(self):
        with tempfile.TemporaryDirectory() as d:
            calls = []

            def fake(text, voice, out):
                calls.append(text)
                open(out, "wb").close()
            self.clip(d, {"voice_ugh": {"say": "Ugh!"}})
            V.build(d, root=d, make=fake)
            V.build(d, root=d, make=fake)
            self.assertEqual(calls, ["Ugh!"])

    def test_a_name_cannot_leave_the_sounds_folder(self):
        with tempfile.TemporaryDirectory() as d:
            self.clip(d, {"../evil": {"say": "x"}})
            out = V.build(d, root=d, make=lambda *a: self.fail("should not be made"))
            self.assertIn("skipped", out[0])

    def test_offline_does_not_stop_the_video(self):
        def offline(*a):
            raise OSError("no internet")
        with tempfile.TemporaryDirectory() as d:
            self.clip(d, {"voice_ugh": {"say": "Ugh!"}})
            self.assertIn("could not be made", V.build(d, root=d, make=offline)[0])


class ThePreviewIsOpenInAPlayer(unittest.TestCase):
    def test_the_new_preview_is_saved_next_to_it(self):
        from pathlib import Path
        from unittest import mock
        sys.path.insert(0, ROOT)
        from bounce.core import videos
        with tempfile.TemporaryDirectory() as d:
            new = Path(d, "out.mp4")
            new.write_bytes(b"new")
            home = Path(d, "videos", "demo")
            home.mkdir(parents=True)
            old = home / "demo - preview.mp4"
            old.write_bytes(b"old")
            real = os.replace

            def locked(src, dst):
                if Path(dst) == old:
                    raise PermissionError(5, "Access is denied")
                real(src, dst)
            with mock.patch.object(videos, "folder", lambda: Path(d, "videos")), mock.patch.object(videos.os, "replace", locked):
                dest = videos._place(new, "demo", "preview")
            self.assertEqual(dest.name, "demo - preview 2.mp4")
            self.assertEqual((dest.read_bytes(), old.read_bytes()), (b"new", b"old"))
            self.assertEqual(list(home.glob("*.part")), [])


if __name__ == "__main__":
    unittest.main()
