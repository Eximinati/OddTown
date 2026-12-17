"""Regression tests for the production audit of 2026-12-17. Python only: no Blender, no network, and nothing is written
into the real bounce/clips or the user's videos folder."""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(ROOT / "audio_tools"), *(str(ROOT / s) for s in (
    "bounce/core", "bounce/moves", "bounce/camera", "bounce/render", "bounce/tools"))]
for _m in ("bpy", "mathutils"):
    sys.modules.setdefault(_m, types.ModuleType(_m))
sys.modules["mathutils"].Vector = lambda *a: a
import beats  # noqa: E402
import make_video  # noqa: E402
import oddtown  # noqa: E402
import sounds  # noqa: E402
from bounce.core import videos  # noqa: E402


class Temp(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.clips = self.tmp / "clips"
        self.clips.mkdir()
        for target, name, value in ((oddtown, "CLIPS", self.clips), (oddtown, "MEMORY", self.tmp / "memory"),
                                    (make_video, "CLIPS", str(self.clips)), (videos, "CLIPS", self.clips)):
            p = mock.patch.object(target, name, value)
            p.start()
            self.addCleanup(p.stop)

    def new(self, name, text, replace=False):
        with contextlib.redirect_stdout(io.StringIO()):
            make_video.cmd_new(types.SimpleNamespace(name=name, text=text, script=None, replace=replace))


class NewNeverEatsAScript(Temp):
    def script(self):
        return (self.clips / "v" / "script.txt").read_text(encoding="utf8")

    def test_a_different_script_under_the_same_name_is_refused(self):
        self.new("v", "My finished script.")
        with self.assertRaises(SystemExit):
            self.new("v", "A totally different video.")
        self.assertEqual(self.script(), "My finished script.")

    def test_the_same_script_again_is_fine(self):
        self.new("v", "My finished script.")
        self.new("v", "My   finished script.")

    def test_replace_keeps_the_old_one(self):
        self.new("v", "First.")
        self.new("v", "Second.", replace=True)
        self.new("v", "Third.", replace=True)
        self.assertEqual(self.script(), "Third.")
        self.assertEqual((self.clips / "v" / "script.backup-1.txt").read_text(encoding="utf8"), "First.")
        self.assertEqual((self.clips / "v" / "script.backup-2.txt").read_text(encoding="utf8"), "Second.")


class EveryNewVideoNeedsApproval(Temp):
    def test_new_creates_the_record_that_final_checks(self):
        self.new("v", "Hello there.")
        self.assertTrue((self.clips / "v" / "project.json").is_file())
        with mock.patch.object(make_video, "clip_dir", lambda n: str(self.clips / n)):
            with self.assertRaises(SystemExit) as cm:
                make_video._require_project_approvals(types.SimpleNamespace(name="v"))
        self.assertIn("approved", str(cm.exception))

    def test_project_new_still_works_after_new_and_only_once(self):
        self.new("v", "Hello there.")
        oddtown.script_lock("v")
        p = oddtown.new_project("v", "a cat who can lie", style="style_05")
        self.assertEqual((p["request"], p["style"], p["script"]["locked"]), ("a cat who can lie", "style_05", True))
        with self.assertRaises(SystemExit):
            oddtown.new_project("v", "again")

    def test_an_older_video_is_left_as_it_was(self):
        d = self.clips / "old"
        d.mkdir()
        (d / "script.txt").write_text("An old one.", encoding="utf8")
        self.new("old", "An old one.")
        self.assertFalse((d / "project.json").exists())


class Routing(unittest.TestCase):
    CASES = {
        "make a video about a boy on his final day on earth": "video",
        "make a video about the final boss living next door": "video",
        "make a horror video where the camera can see ghosts": "video",
        "make a video about a kid whose shadow is faster than him": "video",
        "make a video about a girl who steals a title from the king": "video",
        "make a short about a town where music is illegal and no one can sing": "video",
        "make a video where everyone has to resume school at midnight": "video",
        "make a funny video with a sad ending": "video",
        "create a 60 second video about a man who must export his soul": "video",
        "make a video in urdu about a cat": "video",
        "in this town kids who lie turn to stone, make it a video": "video",
        "resume my last project": "resume", "resume": "resume", "continue where we left off": "resume",
        "render the final": "final", "make the final video": "final", "export it": "final", "final": "final",
        "make the ending darker": "refine", "make it darker": "refine", "Nora looks more scared": "refine",
        "change the camera at 18 s": "refine", "remove the captions": "refine",
        "change the music": "replace_music", "use different music": "replace_music",
        "I need a thumbnail": "thumbnail_title", "give me a title": "thumbnail_title",
        "make a thumbnail for the video": "thumbnail_title", "create a new character for my video": "character",
    }

    def test_story_words_do_not_hijack_the_request(self):
        for text, want in self.CASES.items():
            self.assertEqual(oddtown.route(text)["workflow"], want, text)


class ApprovalWords(unittest.TestCase):
    def test_these_are_a_yes(self):
        for said in ("yes, no changes needed", "looks great, dont change anything", "not bad at all, ship it",
                     "perfect, nothing wrong with it", "ok", "approved", "I approve all the scripts",
                     "approve it yourself, don't ask me", "haan theek hai"):
            self.assertIsNone(oddtown.approval_words_problem(said), said)

    def test_these_are_not(self):
        for said in ("hmm", "maybe later", "what is this?", "this is terrible", "it sucks", "the voice is awful",
                     "approve? idk", "no", "not yet", "I don't like it", "stop", "yes but the voice is too fast",
                     "the video is 2 minutes long", "the voice is not good"):
            self.assertIsNotNone(oddtown.approval_words_problem(said), said)


class CheckStopsAFinal(unittest.TestCase):
    def run_main(self, *argv, problems=0):
        with mock.patch.object(sys, "argv", ["make_video.py", *argv]), \
             mock.patch.object(make_video, "cmd_check", return_value=problems):
            make_video.main()

    def test_check_exits_1_when_it_found_problems(self):
        with self.assertRaises(SystemExit) as cm:
            self.run_main("check", "x", problems=3)
        self.assertEqual(cm.exception.code, 1)

    def test_check_exits_normally_when_clean(self):
        self.run_main("check", "x", problems=0)

    def final(self, check_code):
        ok = lambda *a, **k: None
        with mock.patch.multiple(make_video, _require_1080p_authorization=ok, _require_project_approvals=ok,
                                 _require_story_bible=ok, _require_sound=ok, res_for=lambda *a: "1080x1920"), \
             mock.patch.object(make_video, "_render") as render, \
             mock.patch.object(make_video.subprocess, "run", return_value=types.SimpleNamespace(returncode=check_code)), \
             contextlib.redirect_stdout(io.StringIO()):
            try:
                self.run_main("final", "x")
            except SystemExit:
                pass
            return render.called

    def test_final_does_not_render_while_check_fails(self):
        self.assertFalse(self.final(1))

    def test_final_renders_when_check_passes(self):
        self.assertTrue(self.final(0))


class MusicStaysTheSame(Temp):
    def setUp(self):
        super().setUp()
        self.d = self.clips / "v"
        (self.d / "audio").mkdir(parents=True)
        (self.d / "plan.json").write_text(json.dumps({"music": "sad", "beats": [{"text": "hello there friend"}]}))
        (self.d / "timings.json").write_text(json.dumps({"times": [[0, 1], [1, 2], [2, 3]], "duration": 3}))
        p = mock.patch.object(beats, "analyse", return_value=(100, 0.0, []))
        p.start()
        self.addCleanup(p.stop)
        self.real = sounds.library()

    def chosen(self, extra=()):
        with mock.patch.object(sounds, "library", return_value=self.real + list(extra)):
            sections, _, problems, _ = sounds.timeline(self.d)
        return sections, problems

    def test_new_songs_in_the_library_do_not_change_a_previewed_video(self):
        sections, _ = self.chosen()
        sounds.remember(self.d, sections)
        before, approved = sections[0]["file"], oddtown.current_hashes("v")
        for n in range(1, 9):
            extra = [dict(local_path="assets/music/new_%d.mp3" % i, moods=["sad"]) for i in range(n)]
            self.assertEqual(self.chosen(extra)[0][0]["file"], before)
        self.assertEqual(oddtown.current_hashes("v"), approved)

    def test_a_different_track_makes_the_approval_stale(self):
        sounds.remember(self.d, self.chosen()[0])
        approved = oddtown.current_hashes("v")["music"]
        sounds.remember(self.d, [dict(mood="sad", file="assets/music/epic_titans.mp3")])
        self.assertNotEqual(oddtown.current_hashes("v")["music"], approved)

    def test_a_missing_track_is_reported_and_not_replaced(self):
        sounds.remember(self.d, [dict(mood="sad", file="assets/music/gone.mp3")])
        sections, problems = self.chosen()
        self.assertEqual(sections, [])
        self.assertIn("that track is gone", problems[0])


class Estimate(Temp):
    def clip(self, name, size, seconds_per_frame):
        for i in range(4):
            seg = self.clips / name / "segs" / str(i)
            seg.mkdir(parents=True)
            rec = seg / "render_record.json"
            rec.write_text(json.dumps({"frames": [1, 100], "resolution": size}))
            t = 1_700_000_000 + i * 100 * seconds_per_frame
            os.utime(rec, (t, t))

    def test_full_size_takes_longer_than_a_preview(self):
        (self.clips / "v").mkdir()
        (self.clips / "v" / "timings.json").write_text(json.dumps({"duration": 90}))
        small, big = oddtown.estimate("v", "540x960"), oddtown.estimate("v", "1080x1920")
        self.assertGreater(big["minutes_low"], small["minutes_high"])

    def test_it_uses_this_computers_own_renders(self):
        for n in range(5):
            self.clip("done%d" % n, [540, 960], 7)
        lo, hi, count = oddtown.measured_rate("540x960")
        self.assertAlmostEqual(lo, 7, delta=0.1)
        self.assertAlmostEqual(hi, 7, delta=0.1)
        self.assertEqual(count, 5)
        self.assertIsNone(oddtown.measured_rate("1080x1920"))


class VideosFolder(Temp):
    def setUp(self):
        super().setUp()
        self.out = self.tmp / "My Videos"
        p = mock.patch.object(videos, "folder", return_value=self.out)
        p.start()
        self.addCleanup(p.stop)
        self.d = self.clips / "cat"
        self.d.mkdir()

    def render(self, data, kind):
        (self.d / "out.mp4").write_bytes(data)
        videos.mark(self.d, kind)
        return videos.save(self.d, kind)

    def test_preview_and_final_get_their_own_files(self):
        self.assertEqual(self.render(b"p1", "preview"), self.out / "cat" / "cat - preview.mp4")
        self.assertEqual(self.render(b"f1", "final"), self.out / "cat" / "cat - final.mp4")

    def test_a_later_preview_leaves_the_final_alone(self):
        final = self.render(b"f1", "final")
        self.render(b"p2", "preview")
        self.assertEqual(final.read_bytes(), b"f1")

    def test_a_second_final_is_a_new_file_and_a_repeat_is_not(self):
        self.render(b"f1", "final")
        self.assertEqual(self.render(b"f2", "final").name, "cat - final 2.mp4")
        self.assertEqual(self.render(b"f1", "final").name, "cat - final.mp4")

    def test_a_final_from_before_this_feature_is_saved_before_it_is_drawn_over(self):
        (self.d / "out.mp4").write_bytes(b"old final")
        (self.d / "segs" / "0").mkdir(parents=True)
        (self.d / "segs" / "0" / "render_record.json").write_text(json.dumps({"resolution": [1080, 1920]}))
        with contextlib.redirect_stdout(io.StringIO()):
            videos.keep_existing_final(self.d)
        self.assertEqual((self.out / "cat" / "cat - final.mp4").read_bytes(), b"old final")

    def test_if_the_final_cannot_be_saved_nothing_is_drawn_over_it(self):
        (self.d / "out.mp4").write_bytes(b"f1")
        videos.mark(self.d, "final")
        with mock.patch.object(videos, "_place", side_effect=OSError("disk full")), contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(RuntimeError):
                videos.keep_existing_final(self.d)

    def test_clips_outside_the_engine_are_not_copied(self):
        other = self.tmp / "elsewhere"
        other.mkdir()
        (other / "out.mp4").write_bytes(b"x")
        self.assertIsNone(videos.save(other, "preview"))


class EveryAgentFindsTheSkills(unittest.TestCase):
    def test_each_skill_has_a_pointer_and_no_pointer_is_orphaned(self):
        real = {p.parent.name for p in (ROOT / ".claude/skills").glob("*/SKILL.md")}
        for name in real:
            f = ROOT / ".agents/skills" / name / "SKILL.md"
            self.assertTrue(f.is_file(), "%s: Codex, Cursor and Antigravity cannot see this skill" % name)
            self.assertIn(".claude/skills/%s/SKILL.md" % name, f.read_text(encoding="utf-8"))
        self.assertNotIn("oddtown-scripts", real)


if __name__ == "__main__":
    unittest.main()
