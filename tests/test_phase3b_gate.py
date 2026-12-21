"""Phase 3B review fix: one commercial gate for every entry point and renderer (bounce/core/commercial_gate.py).

Every fixture here is made up in a temporary folder, so no test depends on whether the real cast is approved."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bounce" / "core"))
sys.path.insert(0, str(ROOT))
import commercial_gate as G  # noqa: E402
import provenance as P  # noqa: E402

APPROVAL = {"user_said": "yes, approve her for production", "date": "2026-12-21"}


class Base(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp(prefix="_p3b_gate_"))
        self.addCleanup(shutil.rmtree, self.d, True)
        self.root = self.d / "root"
        (self.root / "assets" / "style02" / "cast").mkdir(parents=True)
        self.clips = self.d / "clips"
        self.clip = self.clips / "pilot"
        self.clip.mkdir(parents=True)

    def record(self, cid, **kw):
        rec = dict(id=cid, style="style_02_roblox_like", status="production-candidate-unapproved", dependencies=[])
        rec.update(kw)
        (self.root / "assets" / "style02" / "cast" / ("%s.json" % cid)).write_text(json.dumps(rec))

    def report(self, bakes, mode=P.COMMERCIAL, **kw):
        preflight = mock.patch.object(G.provenance, "preflight", return_value=P.Report(mode))
        actor = mock.patch.object(G.provenance, "check_actor", return_value=None)
        with preflight, actor:
            return G.report(self.clip, bakes, mode, man=object(), root=self.root, clips_dir=self.clips, **kw)


class ProjectApprovals(Base):
    def test_a_clip_without_a_project_record_is_never_commercial(self):
        self.record("lead", status="production-approved", approval=APPROVAL)
        rep = self.report([{"actors": {"a": "s02:lead"}}])
        self.assertFalse(rep.ok)
        self.assertRegex(rep.problems[0], "no /oddtown project record")

    def test_a_benchmark_project_is_never_commercial(self):
        (self.clip / "project.json").write_text(json.dumps({"benchmark": True, "publishable": False}))
        self.assertRegex(" ".join(G.project_problems(self.clip, clips_dir=self.clips)), "benchmark")

    def test_the_project_approvals_come_from_final_gate(self):
        (self.clip / "project.json").write_text(json.dumps({"approvals": {}}))
        sys.path.insert(0, str(ROOT / "tools"))
        import oddtown
        with mock.patch.object(oddtown, "final_gate", return_value=["no final approval from the user yet"]) as fg:
            self.assertEqual(G.project_problems(self.clip, post_final=True, clips_dir=self.clips),
                             ["no final approval from the user yet"])
        fg.assert_called_once_with("pilot", post_final=True)

    def test_diagnostic_mode_reports_nothing_extra_and_never_blocks(self):
        self.record("lead")
        rep = self.report([{"actors": {"a": "s02:lead"}}], mode=P.DIAGNOSTIC)
        self.assertTrue(rep.ok)
        rep.enforce()


class CharacterApprovals(Base):
    def setUp(self):
        super().setUp()
        (self.clip / "project.json").write_text(json.dumps({"approvals": {}}))
        self.final_gate = mock.patch.object(G, "project_problems", return_value=[])
        self.final_gate.start()
        self.addCleanup(self.final_gate.stop)

    def test_blender_commercial_now_needs_owner_approved_characters_too(self):
        self.record("lead")
        rep = self.report([{"actors": {"a": "s02:lead"}}])
        self.assertTrue(any("not approved by the owner" in p for p in rep.problems), rep.problems)
        with self.assertRaises(RuntimeError):
            rep.enforce()

    def test_approved_status_needs_the_owners_quoted_words(self):
        self.record("bare", status="production-approved")
        self.record("ok", status="production-approved", approval=APPROVAL)
        self.assertRegex(" ".join(self.report([{"actors": {"a": "s02:bare"}}]).problems), "no owner approval block")
        self.assertTrue(self.report([{"actors": {"a": "s02:ok"}}]).ok)

    def test_legacy_avatars_are_refused(self):
        self.assertRegex(" ".join(self.report([{"actors": {"a": "kai_classic"}}]).problems), "legacy Roblox-origin")

    def test_every_segment_is_checked(self):
        self.record("ok", status="production-approved", approval=APPROVAL)
        self.record("lead")
        rep = self.report([{"actors": {"a": "s02:ok"}}, {"actors": {"a": "s02:lead"}}])
        self.assertTrue(any("s02:lead" in p for p in rep.problems), rep.problems)


class Wiring(unittest.TestCase):
    """Every commercial entry point reaches the same gate."""

    def test_story_render_uses_the_shared_gate_before_drawing(self):
        src = (ROOT / "bounce" / "tools" / "story_render.py").read_text(encoding="utf-8")
        self.assertIn("commercial_gate.report(clip, [segment.baked for segment in segments], args.mode", src)
        self.assertIn("post_final=args.only_post", src)
        self.assertNotIn("provenance.preflight(clip", src)
        self.assertLess(src.index("commercial_gate.report("), src.index("report.enforce()"))
        self.assertLess(src.index("report.enforce()"), src.index("render_segments(clip, selected"))

    def test_make_video_final_and_post_go_through_story_render(self):
        src = (ROOT / "make_video.py").read_text(encoding="utf-8")
        self.assertIn('_render(a, ["--only-post"])', src)
        self.assertIn('"--quality", "final"', src)

    def test_threejs_finals_use_the_shared_character_check(self):
        src = (ROOT / "bounce" / "core" / "threejs_final.py").read_text(encoding="utf-8")
        self.assertIn("commercial_gate.character_problems(", src)

    def test_standalone_run_refuses_commercial(self):
        src = (ROOT / "bounce" / "run.py").read_text(encoding="utf-8")
        self.assertIn('if mode == "commercial"', src)


if __name__ == "__main__":
    unittest.main()
