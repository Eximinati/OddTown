"""Phase 1A checks (host Python, no Blender):  python -m unittest discover tests"""
import contextlib
import io
import json
import os
import sys
import tempfile
from pathlib import Path
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, *p) for p in (("bounce", "core"), ("bounce", "tools"), ("bounce", "moves"),
                                                  ("bounce", "camera"), ("blender",), ("tools",))]
import anim  # noqa: E402
import check_clearance  # noqa: E402
import face_state as FS  # noqa: E402
import plan_story  # noqa: E402

CAST = ("kai", "nora", "vance")


def blender_modules():
    """Hair and wardrobe registries without Blender."""
    stubs = {n: mock.MagicMock() for n in ("bpy", "bmesh", "mathutils", "mathutils.geometry", "mathutils.noise",
                                              "mathutils.bvhtree")}
    with mock.patch.dict(sys.modules, stubs):
        import style02_hair
        import style02_wardrobe
    return style02_hair, style02_wardrobe


def manifest():
    with open(os.path.join(ROOT, "assets", "manifest.json"), encoding="utf-8") as f:
        return {a["asset_id"]: a for a in json.load(f)["assets"]}


class Identity(unittest.TestCase):
    def test_records_resolve_to_real_assets(self):
        hair, wardrobe = blender_modules()
        for cid in CAST:
            rec = FS.load_record(cid)
            self.assertEqual(rec["id"], cid)
            self.assertIn(rec["status"], ("production-candidate-unapproved", "production-approved"))
            if rec["status"] == "production-approved":                   # only ever with the owner's quoted words
                sys.path.insert(0, os.path.join(ROOT, "bounce", "core"))
                import commercial_gate
                self.assertIsNone(commercial_gate.approval_block_problem(rec), cid)
            self.assertIn(rec["hair"]["asset_id"], hair.HAIR)
            self.assertIn(rec["outfit"]["asset_id"], wardrobe.OUTFITS)
            for acc in rec["accessories"]:
                self.assertIn(acc["asset_id"], wardrobe.ACCESSORIES)
            self.assertIn(rec["performance"]["profile"], ("eager", "watchful", "strict"))

    def test_every_dependency_has_provenance(self):
        known = manifest()
        for cid in CAST:
            for dep in FS.load_record(cid)["dependencies"]:
                self.assertIn(dep, known, "%s: no manifest entry" % dep)
                self.assertTrue(known[dep]["license"])
                self.assertIn("review_status", known[dep])
                self.assertNotIn("user-approved", known[dep]["review_status"])

    def test_cast_is_distinct(self):
        recs = [FS.load_record(c) for c in CAST]
        for key in (lambda r: r["signature"], lambda r: r["hair"]["asset_id"], lambda r: r["outfit"]["asset_id"],
                    lambda r: r["performance"]["profile"], lambda r: r["performance"]["blink_seed"]):
            self.assertEqual(len({key(r) for r in recs}), len(recs))


class GentleGpu(unittest.TestCase):
    def test_environment_switches_gentle_mode(self):
        sys.path.insert(0, ROOT)
        import settings
        with mock.patch.dict(os.environ, {"BOUNCE_GENTLE": "1"}):
            self.assertGreaterEqual(settings.gpu_pause(), 0)
        with mock.patch.dict(os.environ, {"BOUNCE_GENTLE": "0"}):
            self.assertIsNone(settings.gpu_pause())

    def test_resume_only_reuses_frames_from_the_same_settings(self):
        sys.path.insert(0, os.path.join(ROOT, "bounce"))
        import run
        calls = []
        lock_dir = tempfile.TemporaryDirectory()               # its own lock: a render that is running must not fail this test
        self.addCleanup(lock_dir.cleanup)
        p = mock.patch.object(run.joblock, "GPU_LOCK", Path(lock_dir.name) / ".gpu.lock")
        p.start()
        self.addCleanup(p.stop)

        def fake_blender(cmd, **kw):                       # stands in for Blender: no graphics card used
            calls.append(kw["env"]["BOUNCE_RESUME"])
            return mock.Mock(stdout="RENDERED" if self.draws else "crash", stderr="")

        scene = os.path.join(ROOT, "bounce", "clips", "blackboard_s02", "story.py")
        with tempfile.TemporaryDirectory() as out, mock.patch.object(run.subprocess, "run", fake_blender), \
                mock.patch.object(run.settings, "blender_exe", lambda *a, **k: "blender"), \
                mock.patch.dict(os.environ, {"BOUNCE_GENTLE": "1", "SEG": "0"}):   # Blender itself is faked: no install needed
            def go(resume, res="540x960"):
                os.environ["BOUNCE_RESUME"] = resume
                with mock.patch.object(sys, "argv", ["run.py", scene, "--sheet-only", "--res", res, "--out", out]), \
                        contextlib.redirect_stdout(io.StringIO()):
                    run.main()

            self.draws = False
            self.assertRaises(SystemExit, go, "0")          # crash part-way
            self.draws = True
            go("1")                                         # same settings: keep the frames
            go("1")                                         # already finished: Blender not started again
            go("1", "270x480")                              # other settings: start over
        self.assertEqual(calls, ["0", "1", "0"])


class Faces(unittest.TestCase):
    def layers(self, **state):
        base = dict(emotion="scared", intensity=1.0, gaze="center", blink="open", mouth="rest", accent="none")
        base.update(state)
        return FS.draw(FS.load_record("kai")["face"]["traits"], **base)

    def test_unknown_values_are_errors(self):
        with self.assertRaises(ValueError):
            FS.resolve("zesty", "neutral")
        with self.assertRaises((FileNotFoundError, ValueError, OSError)):
            FS.load_record("nobody")

    def test_speaking_changes_only_the_mouth(self):
        from PIL import ImageChops
        a, b = self.layers(), self.layers(mouth="wide")
        box = ImageChops.difference(a, b).getbbox()
        self.assertIsNotNone(box)
        self.assertGreater(box[1], a.height * 0.55)

    def test_blink_keeps_brows_and_mouth(self):
        from PIL import ImageChops
        a, b = self.layers(gaze="left"), self.layers(gaze="left", blink="closed")
        box = ImageChops.difference(a, b).getbbox()
        self.assertGreater(box[1], a.height * 0.30)
        self.assertLess(box[3], a.height * 0.62)

    def test_blink_does_not_move_brows(self):
        seen = {}
        for blink in ("open", "closed"):
            with mock.patch.object(FS, "_brow") as brow:
                self.layers(blink=blink)
            seen[blink] = [c.args[1:] for c in brow.call_args_list]
        self.assertTrue(seen["open"])
        self.assertEqual(seen["open"], seen["closed"])

    def test_composed_faces_are_cached_and_stable(self):
        rec = FS.load_record("nora")
        state = ("curious", 0.5, "left", "open", "rest", "none")
        first = FS.compose(rec, *state)
        stamp = os.path.getmtime(first)
        self.assertEqual(first, FS.compose(rec, *state))
        self.assertEqual(stamp, os.path.getmtime(first))

    def test_dialogue_belongs_to_one_actor(self):
        sc = anim.Scene(2.0)
        a, b = sc.actor("kai", avatar="s02:kai", x=-2), sc.actor("nora", avatar="s02:nora", x=2)
        a.face(0.0, "scared")
        b.face(0.0, "happy")
        a.speech.append((0.5, 1.5))
        data = sc.bake(24)
        FS.apply(data, sc)
        names = lambda who: {f["actors"][who]["face"] for f in data["frames"]}
        mouths = lambda who: {s.split("|")[4] for s in data["face_states"][who]}
        self.assertGreater(len(mouths("kai")), 1)
        self.assertEqual(mouths("nora"), {"rest"})
        self.assertEqual(data["face_states"]["kai"][-1].split("|")[4], "rest")          # back to rest after the line
        self.assertTrue(all(os.path.isabs(n) and os.path.exists(n) for n in names("kai") | names("nora")))


class Story(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build = staticmethod(plan_story.load(os.path.join(ROOT, "bounce", "clips", "blackboard_s02"))[3])

    def test_bake_is_deterministic(self):
        a, b = self.build(0).bake(12), self.build(0).bake(12)
        self.assertEqual(json.dumps(a["frames"], sort_keys=True), json.dumps(b["frames"], sort_keys=True))
        talk = plan_story.load(os.path.join(ROOT, "bounce", "clips", "p1a_performance"))[3]     # blinks and speech
        x, y = (FS.apply(talk(5).bake(12), talk(5)) for _ in range(2))
        self.assertEqual(x["face_states"], y["face_states"])
        for who in ("kai", "nora"):
            self.assertTrue({s.split("|")[4] for s in x["face_states"][who]} - {"rest"}, who + " never speaks")

    def test_legacy_cast_gets_no_style02_performance(self):
        scene = plan_story.load(os.path.join(ROOT, "bounce", "clips", "blackboard_10s"))[3](0)
        self.assertTrue(all(getattr(a, "persona", None) is None for a in scene.actors))

    def test_board_words_and_spot_are_on_the_teaching_wall(self):
        with open(os.path.join(ROOT, "bounce", "render", "setlib", "classroom.json"), encoding="utf-8") as f:
            room = json.load(f)
        self.assertLess(room["spots"]["blackboard"][1], 0)
        for i in range(7):
            for p in self.build(i).props:
                if p.get("kind") == "sign":
                    self.assertTrue(-9.8 < p["pos"][1] < -9.6, p)

    def test_no_actor_walks_through_furniture(self):
        self.assertEqual(check_clearance.sweep("blackboard_s02")[1], {})


if __name__ == "__main__":
    unittest.main()
