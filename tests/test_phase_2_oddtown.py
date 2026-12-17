"""/oddtown master skill: routing, project lifecycle, exact scripts, approvals, asset search, and the Phase 2 hardening
(transactional voice, user-supplied voice gate, frame digests, aspect). Python only, no Blender, no network."""
import json
import os
import shutil
import sys
import tempfile
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(ROOT / "audio_tools"), *(str(ROOT / s) for s in (
    "bounce/core", "bounce/moves", "bounce/camera", "bounce/render", "bounce/tools"))]
for _m in ("bpy", "mathutils"):
    sys.modules.setdefault(_m, types.ModuleType(_m))
sys.modules["mathutils"].Vector = lambda *a: a
import oddtown  # noqa: E402
from bounce.core import provenance, segcache, voicetxn  # noqa: E402
import picture_check  # noqa: E402


class Sandbox(unittest.TestCase):
    """Projects and memory live in a temp folder: the real bounce/clips and memory/ are never touched."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self._old = (oddtown.CLIPS, oddtown.MEMORY, oddtown.SERIES)
        oddtown.CLIPS, oddtown.MEMORY, oddtown.SERIES = self.tmp / "clips", self.tmp / "memory", self.tmp / "series"
        oddtown.CLIPS.mkdir()
        self.addCleanup(self.cleanup)

    def cleanup(self):
        oddtown.CLIPS, oddtown.MEMORY, oddtown.SERIES = self._old
        shutil.rmtree(self.tmp, ignore_errors=True)

    def project(self, name="t1", script="Hello there. Nora waves.", plan=True):
        p = oddtown.new_project(name, "test")
        d = oddtown.CLIPS / name
        (d / "script.txt").write_text(script, encoding="utf-8")
        if plan:
            (d / "plan.json").write_text(json.dumps({"beats": [{"text": "Hello there."}, {"text": "Nora waves."}]}), encoding="utf-8")
        return p, d


class Routing(unittest.TestCase):
    def test_requests_map_to_the_right_workflow(self):
        cases = {
            "Make a suspense video.": "video", "Give me ideas": "ideas", "write a script about a haunted desk": "script",
            "Use this script exactly as written": "own_script",
            "Resume my previous project": "resume", "Create a new character, a coach": "character",
            "show me the styles": "styles", "Make scene 4 more dramatic": "refine", "preview it": "preview",
            "change the music": "replace_music", "I need a thumbnail": "thumbnail_title", "Surprise me": "surprise",
            "dub it in Spanish": "dub", "build a hospital environment": "environment"}
        for text, want in cases.items():
            self.assertEqual(oddtown.route(text)["workflow"], want, text)

    def test_a_second_intent_is_never_dropped(self):
        r = oddtown.route("Here is my script, use it exactly, and I will use my own recorded audio")
        self.assertEqual(r["workflow"], "own_script")
        self.assertIn("own_audio", r["also"])
        r = oddtown.route("write a script and make the video")
        self.assertEqual(r["workflow"], "video")                        # not "script only, no render"
        r = oddtown.route("make a video from my own audio recording, use my script exactly")
        self.assertEqual(r["workflow"], "video")
        self.assertTrue({"own_script", "own_audio"} <= set(r["also"]))
        self.assertIn("untouched", r["scope"])

    def test_a_video_set_in_a_school_is_not_a_request_to_build_a_set(self):
        self.assertEqual(oddtown.route("Make a video set in a school")["workflow"], "video")
        self.assertEqual(oddtown.route("build a hospital environment")["workflow"], "environment")

    def test_empty_request_asks_what_they_want(self):
        self.assertEqual(oddtown.route("")["workflow"], "menu")
        self.assertEqual(oddtown.route("hello")["workflow"], "menu")

    def test_ideas_only_means_no_render(self):
        self.assertIn("no render", oddtown.route("give me video ideas")["scope"])

    def test_phase3_reference_request_routes_to_full_video_workflow(self):
        r = oddtown.route("Analyze the reference videos and improve the rejected creative output")
        self.assertEqual(r["workflow"], "video")


class VisualCoverage(unittest.TestCase):
    def test_named_physical_action_requires_matching_staging(self):
        plan = {"beats": [{"text": "Kai throws the key.", "do": [{"who": "kai", "do": "hold", "item": "brass_key"}]}]}
        warnings = picture_check.visual_coverage(plan)
        self.assertTrue(any("throw" in w and "beat 0" in w for w in warnings))

    def test_matching_action_has_no_visual_coverage_warning(self):
        plan = {"beats": [{"text": "Kai throws the key.", "do": [{"who": "kai", "do": "throw", "item": "brass_key"}]}]}
        self.assertEqual(picture_check.visual_coverage(plan), [])


class Lifecycle(Sandbox):
    def test_states_move_forward_and_record_history(self):
        self.project()
        oddtown.set_state("t1", "script_locked", "locked")
        p = oddtown.load_project("t1")
        self.assertEqual(p["state"], "script_locked")
        self.assertEqual([h["state"] for h in p["history"]], ["requested", "script_locked"])

    def test_cannot_step_back_except_rework_states(self):
        self.project()
        oddtown.set_state("t1", "preview_ready")
        with self.assertRaises(SystemExit):
            oddtown.set_state("t1", "idea_selected")
        oddtown.set_state("t1", "refinement_requested")

    def test_blocked_needs_the_exact_blocker_and_returns_to_work(self):
        self.project()
        with self.assertRaises(SystemExit):
            oddtown.set_state("t1", "blocked")
        oddtown.set_state("t1", "blocked", "needs the user's recording")
        self.assertTrue(oddtown.project_status("t1")["blockers"])
        oddtown.set_state("t1", "assets_ready")
        self.assertFalse(oddtown.project_status("t1")["blockers"])

    def test_final_states_need_the_users_own_approval(self):
        self.project()
        with self.assertRaises(SystemExit):
            oddtown.set_state("t1", "final_authorized")

    def test_approval_refuses_negative_words_and_things_that_do_not_exist(self):
        _, d = self.project()
        with self.assertRaises(SystemExit):
            oddtown.approve("t1", "look", "looks good")                 # no out.mp4 yet: nothing to approve
        (d / "out.mp4").write_bytes(b"mp4")
        for bad in ("No", "not yet", "I don't like it", "stop", ""):
            with self.assertRaises(SystemExit, msg=bad):
                oddtown.approve("t1", "look", bad)
        self.assertEqual(oddtown.load_project("t1")["approvals"], {})

    def test_final_needs_fresh_look_and_audio_approvals_and_goes_stale_on_music_captions_or_video(self):
        _, d = self.project()
        (d / "out.mp4").write_bytes(b"mp4-1")
        (d / "audio").mkdir()
        (d / "audio" / "vo.wav").write_bytes(b"wav")
        with self.assertRaises(SystemExit):
            oddtown.set_state("t1", "final_authorized")
        with self.assertRaises(SystemExit):
            oddtown.approve("t1", "final", "yes ship it")                # look/audio first
        oddtown.approve("t1", "look", "yes, the picture is good")
        oddtown.approve("t1", "audio", "yes, I listened and it is good")
        oddtown.approve("t1", "final", "yes, go ahead")
        oddtown.set_state("t1", "final_authorized")                      # allowed now
        self.assertEqual(oddtown.final_gate("t1"), [])
        for change in (lambda: (d / "audio" / "music.mp3").write_bytes(b"new track"),
                       lambda: (d / "captions.json").write_text("{}"),
                       lambda: (d / "out.mp4").write_bytes(b"mp4-2")):
            change()
            self.assertTrue(oddtown.final_gate("t1"), "a change after approval must invalidate it (without any sync call)")

    def test_approval_requires_words_and_goes_stale_when_the_plan_changes(self):
        _, d = self.project()
        (d / "out.mp4").write_bytes(b"mp4")
        with self.assertRaises(SystemExit):
            oddtown.approve("t1", "look", "")
        oddtown.approve("t1", "look", "looks good to me")
        self.assertTrue(oddtown.valid_approval(oddtown.load_project("t1"), "look"))
        (d / "plan.json").write_text(json.dumps({"beats": [{"text": "Hello there."}, {"text": "Nora waves."}], "x": 1}), encoding="utf-8")
        r = oddtown.sync("t1")
        self.assertIn("look", r["stale_approvals"])
        self.assertFalse(oddtown.valid_approval(oddtown.load_project("t1"), "look"))
        self.assertEqual(oddtown.load_project("t1")["revisions"][-1]["changed"], ["plan"])

    def test_sync_records_a_revision_only_when_something_changed(self):
        self.project()
        oddtown.sync("t1")
        oddtown.sync("t1")
        self.assertEqual(len(oddtown.load_project("t1")["revisions"]), 1)

    def test_resume_names_the_next_action(self):
        self.project()
        s = oddtown.project_status("t1")
        self.assertEqual(s["state"], "requested")
        self.assertTrue(s["next"])

    def test_duplicate_project_is_refused(self):
        self.project()
        with self.assertRaises(SystemExit):
            oddtown.new_project("t1", "again")


class ScriptExactness(Sandbox):
    def test_matching_script_passes(self):
        self.project()
        self.assertEqual(oddtown.script_check("t1"), [])

    def test_a_plan_that_rewords_the_script_is_caught(self):
        _, d = self.project()
        (d / "plan.json").write_text(json.dumps({"beats": [{"text": "Hello there."}, {"text": "Nora waved."}]}), encoding="utf-8")
        self.assertTrue(any("do not spell" in p for p in oddtown.script_check("t1")))

    def test_locked_original_cannot_drift_silently(self):
        _, d = self.project()
        oddtown.script_lock("t1")
        (d / "script.txt").write_text("Hello there. Nora waved.", encoding="utf-8")
        self.assertTrue(any("locked script" in p for p in oddtown.script_check("t1")))
        with self.assertRaises(SystemExit):
            oddtown.script_lock("t1")                                   # no user request recorded
        oddtown.script_lock("t1", "the user asked for past tense")
        self.assertEqual(len(oddtown.load_project("t1")["script"]["versions"]), 2)

    def test_narration_for_an_older_script_is_caught(self):
        _, d = self.project()
        (d / "audio").mkdir()
        (d / "audio" / "voice_provenance.json").write_text(json.dumps({"script_sha256": "0" * 64}), encoding="utf-8")
        self.assertTrue(any("earlier version" in p for p in oddtown.script_check("t1")))


class CommercialResume(Sandbox):
    """Codex finding 2: frames left by an interrupted commercial render must be redrawn, never trusted (or certified with a digest)."""

    def test_commercial_mode_discards_leftover_frames_but_diagnostic_keeps_them(self):
        from bounce import run
        from PIL import Image
        frames = self.tmp / "frames"
        frames.mkdir()
        for n in ("0001.png", "0002.png", "0003.png"):
            Image.new("RGB", (4, 4)).save(frames / n)
        self.assertEqual(run.discard_untrusted_work(frames, {"mode": "diagnostic", "frames": [1, 3]}), 0)
        self.assertEqual(len(list(frames.glob("*.png"))), 3)
        self.assertEqual(run.discard_untrusted_work(frames, {"mode": "commercial", "frames": [1, 2]}), 2)
        self.assertEqual([f.name for f in frames.glob("*.png")], ["0003.png"])           # outside the requested range: untouched


class DocsPointAtRealFiles(unittest.TestCase):
    """Every `path` quoted in the /oddtown skill and its knowledge files must exist (a wrong path sends the agent on a hunt)."""
    GENERIC = {"voice_provenance.json", "out.provenance.json", "project.json", "plan.json", "script.txt"}

    def test_quoted_paths_exist(self):
        import re
        files = list((ROOT / "production").rglob("*.md")) + [ROOT / ".claude/skills/oddtown/SKILL.md", ROOT / "docs/phase_2/oddtown_guide.md",
                                                           ROOT / "docs/phase_2/kokoro_review.md", ROOT / "docs/phase_2/roadmap.md"]
        missing = []
        for f in files:
            for t in re.findall(r"`([^`\n]+)`", f.read_text(encoding="utf-8")):
                t = t.strip()
                if t in self.GENERIC or " " in t or any(c in t for c in "<>*~|{}$=") or t.startswith(("http", "python", "-")):
                    continue
                if re.match(r"^(bounce|tools|assets|docs|production|memory|series|audio_tools|blender|tests|renders)/", t) or re.match(r"^[\w.-]+\.(py|md|json|jpg)$", t):
                    t = t.split("#")[0].rstrip("/")
                    near = f.parent.relative_to(ROOT).as_posix() + "/" + t
                    if not any((ROOT / c).exists() for c in (t, near, "production/" + t, "bounce/tools/" + t, "tools/" + t, "docs/phase_2/" + t)):
                        missing.append("%s -> %s" % (f.relative_to(ROOT), t))
        self.assertEqual(missing, [])


class FinalEntryGate(Sandbox):
    """make_video.py final must refuse a /oddtown project whose approvals are missing or out of date. Calls the gate function only:
    nothing here starts a render."""

    def test_the_gate_blocks_until_every_approval_is_current(self):
        import make_video
        _, d = self.project()
        old = make_video.clip_dir
        make_video.clip_dir = lambda name: str(oddtown.CLIPS / name)
        self.addCleanup(setattr, make_video, "clip_dir", old)
        args = types.SimpleNamespace(name="t1")
        with self.assertRaises(SystemExit) as cm:
            make_video._require_project_approvals(args)
        self.assertIn("blocked", str(cm.exception))
        (d / "out.mp4").write_bytes(b"mp4")
        (d / "audio").mkdir()
        (d / "audio" / "vo.wav").write_bytes(b"wav")
        for scope, words_ in (("look", "yes looks right"), ("audio", "yes sounds right"), ("final", "yes publish-ready")):
            oddtown.approve("t1", scope, words_)
        make_video._require_project_approvals(args)                  # passes: nothing raised
        (d / "audio" / "music.mp3").write_bytes(b"swapped music")      # a music swap after approval, no sync call
        with self.assertRaises(SystemExit):
            make_video._require_project_approvals(args)

    def test_clips_without_a_project_record_are_left_alone(self):
        import make_video
        old = make_video.clip_dir
        make_video.clip_dir = lambda name: str(oddtown.CLIPS / name)
        self.addCleanup(setattr, make_video, "clip_dir", old)
        (oddtown.CLIPS / "legacy").mkdir()
        make_video._require_project_approvals(types.SimpleNamespace(name="legacy"))


class CliWiring(Sandbox):
    """Every subcommand through argparse (the direct-function tests cannot catch wiring bugs like a duplicate keyword)."""

    def run_cli(self, *argv):
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            oddtown.main(list(argv))
        return buf.getvalue()

    def test_every_subcommand_runs(self):
        self.project()
        self.assertIn("workflow", self.run_cli("route", "make", "a", "video"))
        self.assertIn("style_02", self.run_cli("styles"))
        self.run_cli("prefs", "set", "effort", "economy")
        self.assertIn("economy", self.run_cli("prefs", "show"))
        self.assertIn("t1", self.run_cli("project", "list"))
        self.assertIn("requested", self.run_cli("project", "status", "t1"))
        self.assertIn("revision", self.run_cli("project", "sync", "t1"))
        self.assertIn("story_id", self.run_cli("project", "breakdown", "t1", "--save"))
        self.assertIn("ready_for_manual_publish", self.run_cli("project", "package", "t1", "--save"))
        self.assertIn("locked", self.run_cli("script", "lock", "t1"))
        self.assertIn("ok", self.run_cli("script", "check", "t1", "--require-plan"))
        self.run_cli("ideas", "add", "a haunted pencil case", "--genres", "mystery")
        self.assertIn("haunted", self.run_cli("ideas", "list"))
        self.assertIn("SIMILAR", self.run_cli("ideas", "seen", "a haunted pencil case"))
        self.run_cli("lessons", "add", "keep beats short", "--kind", "verified-fact", "--evidence", "Test A")
        self.assertIn("short", self.run_cli("lessons", "list"))
        self.run_cli("performance", "add", "--video-id", "abc", "--style", "style_02", "--views", "10", "--avd", "12.5")
        self.assertIn("abc", self.run_cli("performance", "list"))
        self.assertIn("frames", self.run_cli("estimate", "t1"))
        self.assertIn("prop:roll_book", self.run_cli("assets", "--q", "roll book"))
        (oddtown.SERIES / "s1").mkdir(parents=True)
        (oddtown.SERIES / "s1" / "characters.json").write_text("{}")
        (oddtown.SERIES / "s1" / "continuity.json").write_text('{"episodes": []}')
        self.assertIn("episodes", self.run_cli("series", "continuity", "s1"))
        self.assertIn("episodes_recorded", self.run_cli("series", "check", "s1", "t1"))
        self.assertIn("t1", self.run_cli("series", "record", "s1", "t1"))


class Memory(Sandbox):
    def args(self, **kw):
        base = dict(action="add", text="", status="pitched", genres=[], source=None, note=None, kind=None, scope="project", evidence=None)
        base.update(kw)
        return types.SimpleNamespace(**base)

    def test_an_idea_is_not_pitched_twice(self):
        oddtown.cmd_ideas(self.args(text="A roll book that decides who exists"))
        s = json.loads((oddtown.MEMORY / "ideas.json").read_text())
        self.assertEqual(len(s["ideas"]), 1)
        oddtown.cmd_ideas(self.args(text="a roll book that decides who EXISTS"))
        self.assertEqual(len(json.loads((oddtown.MEMORY / "ideas.json").read_text())["ideas"]), 1)

    def test_a_user_preference_lesson_needs_their_words(self):
        with self.assertRaises(SystemExit):
            oddtown.cmd_lessons(self.args(text="likes dark", kind="user-preference"))
        oddtown.cmd_lessons(self.args(text="likes dark", kind="user-preference", evidence="'I like dark rooms'"))

    def test_budget_is_the_users_decision(self):
        self.project()
        with self.assertRaises(SystemExit):
            oddtown.cmd_project(types.SimpleNamespace(action="budget", name="t1", user_said=None, res="540x960", frames=10, max_s_per_frame=60))

    def test_preferences_round_trip_and_validate_effort(self):
        oddtown.cmd_prefs(types.SimpleNamespace(action="set", args=["effort", "premium"]))
        self.assertEqual(oddtown.load_prefs()["effort"], "premium")
        with self.assertRaises(SystemExit):
            oddtown.cmd_prefs(types.SimpleNamespace(action="set", args=["effort", "yolo"]))


class AssetIndex(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.recs = oddtown.build_index()

    def ids(self, **kw):
        kw.setdefault("limit", 100)
        return {r["id"] for r in oddtown.search(self.recs, **kw)}

    def test_every_discoverable_kind_is_present(self):
        cats = {r["category"] for r in self.recs}
        for want in ("character", "environment", "prop", "visual effect", "camera", "lighting", "animation", "expression", "style"):
            self.assertIn(want, cats)

    def test_find_by_id_name_tag_and_category(self):
        self.assertIn("s02:nora", self.ids(id_="s02:nora"))
        self.assertIn("prop:roll_book", self.ids(q="roll book"))
        self.assertIn("set:classroom", self.ids(category="environment", style="style_02"))
        self.assertIn("fx:glow", self.ids(tag="glow"))

    def test_commercial_filter_keeps_cleared_things_and_hides_blocked_ones(self):
        got = self.ids(category="environment", commercial=True, limit=100)
        self.assertIn("set:classroom", got)
        self.assertNotIn("set:dining_room", got)                     # no manifest entry: the gate blocks it
        self.assertIn("set:dining_room", self.ids(category="environment", limit=100))

    def test_a_sound_nobody_registered_is_not_advertised_as_cleared(self):
        rec = [r for r in self.recs if r["id"].startswith("sfx:")][0]
        self.assertIs(rec["commercial"], True)                        # registered ones are cleared
        stray = ROOT / "assets" / "sfx" / "zz_unregistered_test.wav"
        try:
            stray.write_bytes(b"RIFFnothing")
            fresh = {r["id"]: r for r in oddtown.build_index()}
            self.assertIsNot(fresh["sfx:zz_unregistered_test"]["commercial"], True)
        finally:
            stray.unlink(missing_ok=True)

    def test_all_styles_are_listed_and_only_the_built_ones_are_implemented(self):
        styles = {r["id"]: r for r in self.recs if r["category"] == "style"}
        self.assertEqual(sorted(styles), ["style:style_0%d" % i for i in range(1, 8)])
        impl = sorted(k for k, r in styles.items() if r["status"].startswith("implemented"))
        self.assertEqual(impl, sorted(styles))


class VoiceTransaction(Sandbox):
    def clip(self, script="one two three"):
        d = self.tmp / "c"
        (d / "audio").mkdir(parents=True)
        (d / "script.txt").write_text(script, encoding="utf-8")
        return d

    @staticmethod
    def raw(audio):
        (audio / "vo_raw.wav").write_bytes(b"RIFFnew")
        (audio / "voice_provenance.json").write_text(json.dumps({"provider": "x", "sha256": "n"}), encoding="utf-8")

    @staticmethod
    def prep_ok(st):
        (st / "audio" / "vo.wav").write_bytes(b"prepared")
        (st / "timings.json").write_text("{}", encoding="utf-8")

    def test_a_failed_prep_leaves_the_old_narration_untouched(self):
        d = self.clip()
        (d / "audio" / "vo_raw.wav").write_bytes(b"old")
        def boom(st):
            raise RuntimeError("no alignment")
        with self.assertRaises(RuntimeError):
            voicetxn.transact(d, self.raw, boom)
        self.assertEqual((d / "audio" / "vo_raw.wav").read_bytes(), b"old")
        self.assertFalse((d / voicetxn.NAME).exists())

    def test_success_commits_everything_together_and_stamps_the_script(self):
        d = self.clip()
        voicetxn.transact(d, self.raw, self.prep_ok)
        for f in ("vo_raw.wav", "vo.wav", "vo_attest.json", "voice_provenance.json"):
            self.assertTrue((d / "audio" / f).is_file(), f)
        rec = json.loads((d / "audio" / "voice_provenance.json").read_text())
        self.assertEqual(rec["script_sha256"], voicetxn.script_hash(d / "script.txt"))
        self.assertTrue((d / "timings.json").is_file())

    def test_a_kept_narration_must_match_the_current_script(self):
        d = self.clip()
        voicetxn.transact(d, self.raw, self.prep_ok)
        (d / "script.txt").write_text("one two four", encoding="utf-8")
        with self.assertRaises(RuntimeError) as cm:
            voicetxn.transact(d, None, self.prep_ok)
        self.assertIn("script changed", str(cm.exception))

    def test_a_commit_that_fails_midway_puts_the_old_generation_back(self):
        """Codex finding 7: on Windows a file held open can make a replace fail after others already moved."""
        d = self.clip()
        voicetxn.transact(d, self.raw, self.prep_ok)
        (d / "audio" / "vo_raw.wav").write_bytes(b"RIFFgeneration1")
        (d / "timings.json").write_text('{"gen": 1}', encoding="utf-8")
        before = {f.name: f.read_bytes() for f in (d / "audio").iterdir()}
        real = os.replace

        def flaky(src, dst):
            if str(dst).endswith("timings.json") and "old" not in str(src):
                raise PermissionError("held open")
            return real(src, dst)
        from unittest import mock
        with mock.patch.object(voicetxn.os, "replace", flaky):
            with self.assertRaises(PermissionError):
                voicetxn.transact(d, lambda a: (a / "vo_raw.wav").write_bytes(b"RIFFgeneration2") or (a / "voice_provenance.json").write_text("{}"), self.prep_ok)
        self.assertEqual({f.name: f.read_bytes() for f in (d / "audio").iterdir()}, before)
        self.assertEqual((d / "timings.json").read_text(), '{"gen": 1}')

    def test_a_torn_ready_marker_does_not_block_every_later_run(self):
        d = self.clip()
        (d / voicetxn.NAME / "audio").mkdir(parents=True)
        (d / voicetxn.NAME / "READY").write_text("{", encoding="utf-8")     # killed mid-write
        self.assertEqual(voicetxn.recover(d), "discarded")
        voicetxn.transact(d, self.raw, self.prep_ok)

    def test_a_half_made_staging_folder_is_discarded(self):
        d = self.clip()
        (d / voicetxn.NAME / "audio").mkdir(parents=True)
        self.assertEqual(voicetxn.recover(d), "discarded")
        self.assertFalse((d / voicetxn.NAME).exists())


class UserSuppliedVoiceGate(Sandbox):
    def make(self, rights):
        import make_voice
        src = self.tmp / "me.wav"
        src.write_bytes(b"RIFFmyvoice")
        d = self.tmp / "clip"
        make_voice.register_own_audio(str(src), str(d / "audio"), rights)
        return d

    def test_without_a_rights_statement_the_commercial_gate_refuses(self):
        d = self.make(None)
        msg = provenance.check_voice(provenance.Manifest(), d)
        self.assertIn("rights statement", msg)

    def test_with_the_users_statement_the_voice_is_accepted(self):
        d = self.make("I recorded this myself and I own it")
        self.assertIsNone(provenance.check_voice(provenance.Manifest(), d))

    def test_statements_that_grant_nothing_are_refused_at_registration(self):
        import make_voice
        src = self.tmp / "x.wav"
        src.write_bytes(b"RIFFx")
        for bad in ("I do not own this recording", "no", "someone else made this", "  ", None.__class__):
            if bad is None.__class__:
                bad = 12345
            with self.assertRaises(ValueError, msg=str(bad)):
                make_voice.register_own_audio(str(src), str(self.tmp / "a"), bad)

    def test_a_null_or_foreign_statement_does_not_pass_the_gate(self):
        d = self.make("I recorded this myself and own it")
        side = d / "audio" / "voice_provenance.json"
        rec = json.loads(side.read_text())
        rec["rights_attestation"] = None
        side.write_text(json.dumps(rec))
        self.assertIn("rights statement", provenance.check_voice(provenance.Manifest(), d))
        rec["rights_attestation"] = "I recorded this myself and own it"
        rec["attested_sha256"] = "0" * 64                   # a statement made about a different recording
        side.write_text(json.dumps(rec))
        self.assertIn("rights statement", provenance.check_voice(provenance.Manifest(), d))

    def test_tampering_with_the_recording_is_caught(self):
        d = self.make("I recorded this myself")
        (d / "audio" / "vo_raw.wav").write_bytes(b"RIFFsomeone-else")
        self.assertIn("changed", provenance.check_voice(provenance.Manifest(), d))

    def test_a_statement_written_by_nobody_is_not_enough(self):
        d = self.make("I recorded this myself")
        side = d / "audio" / "voice_provenance.json"
        rec = json.loads(side.read_text())
        rec["attested_by"] = "assistant"
        side.write_text(json.dumps(rec))
        self.assertIn("rights statement", provenance.check_voice(provenance.Manifest(), d))


class FrameDigests(Sandbox):
    def seg(self, mode):
        from PIL import Image
        d = self.tmp / "seg"
        (d / "frames").mkdir(parents=True)
        for n in ("0001.png", "0002.png"):
            Image.new("RGB", (4, 4), (10, 20, 30)).save(d / "frames" / n)
        (d / "bake.json").write_text("{}", encoding="utf-8")
        inputs = {"bake.json": segcache.file_hash(d / "bake.json")}
        settings = {"frames": [1, 2], "res": "4x4", "mode": mode}
        return d, inputs, settings

    def test_an_edited_frame_is_not_reused(self):
        from PIL import Image
        d, inputs, settings = self.seg("diagnostic")
        segcache.save_segment(d, inputs, settings)
        self.assertIsNone(segcache.segment_reason(d, inputs, settings))
        Image.new("RGB", (4, 4), (200, 0, 0)).save(d / "frames" / "0002.png")
        self.assertIn("digest mismatch", segcache.segment_reason(d, inputs, settings))

    def test_commercial_mode_refuses_frames_without_digests(self):
        d, inputs, settings = self.seg("commercial")
        segcache.save_segment(d, inputs, settings)
        rec = json.loads((d / "cache_key.json").read_text())
        rec.pop("frame_digests")
        (d / "cache_key.json").write_text(json.dumps(rec), encoding="utf-8")
        self.assertIn("no frame digests", segcache.segment_reason(d, inputs, settings))

    def test_old_diagnostic_frames_without_digests_stay_usable(self):
        d, inputs, settings = self.seg("diagnostic")
        segcache.save_segment(d, inputs, settings)
        rec = json.loads((d / "cache_key.json").read_text())
        rec.pop("frame_digests")
        (d / "cache_key.json").write_text(json.dumps(rec), encoding="utf-8")
        self.assertIsNone(segcache.segment_reason(d, inputs, settings))


class Aspect(unittest.TestCase):
    def test_shapes_and_resolutions(self):
        from bounce.camera import aspect
        self.assertAlmostEqual(aspect.ratio("16:9"), 16 / 9)
        self.assertEqual(aspect.RESOLUTIONS["preview"]["16:9"], "960x540")
        self.assertEqual(aspect.RESOLUTIONS["final"]["16:9"], "1920x1080")
        with self.assertRaises(ValueError):
            aspect.ratio("4:3")

    def test_apply_changes_the_shot_checker_and_can_be_undone(self):
        from bounce.camera import aspect
        import shot_check
        try:
            aspect.apply("16:9")
            self.assertAlmostEqual(shot_check.ASPECT, 16 / 9)
        finally:
            aspect.apply("9:16")
        self.assertAlmostEqual(shot_check.ASPECT, 9 / 16)


class FaceCacheVerification(Sandbox):
    """A cached face picture cannot be pinned by a manifest hash (it is made at render time): it is redrawn and compared pixel by pixel."""

    def setUp(self):
        super().setUp()
        import face_state
        import facecheck
        from PIL import Image
        self.fs, self.fc = face_state, facecheck
        self._old_fs = face_state.CACHE
        face_state.CACHE = str(self.tmp / "face_cache")
        rec = face_state.load_record("kai")
        tag = __import__("hashlib").sha1(json.dumps([face_state.VERSION, rec["face"]["traits"]], sort_keys=True).encode()).hexdigest()[:8]
        self.dst = self.tmp / "face_cache" / "kai" / ("happy-lo-center-open-rest-auto-%s.png" % tag)
        self.dst.parent.mkdir(parents=True)
        fresh = face_state.draw(rec["face"]["traits"], "happy", 0.5, "center", "open", "rest", None)
        fresh.resize((1024, 1024), Image.LANCZOS).convert("RGBA").save(self.dst)      # generated here: no dependency on a checked-in PNG

    def tearDown(self):
        self.fs.CACHE = self._old_fs
        self.fc._SEEN.clear()

    def test_a_genuine_cached_face_passes(self):
        self.assertIsNone(self.fc.verify(self.dst))

    def test_a_small_edited_patch_is_refused_even_though_the_average_barely_moves(self):
        """Codex finding 3: a 64x64 patch on a 1024x1024 face changes the mean by < 1.5 and used to pass."""
        from PIL import Image
        import numpy as np
        im = Image.open(self.dst).convert("RGBA")
        im.paste((255, 0, 0, 255), (300, 300, 364, 364))
        im.save(self.dst)
        old = np.asarray(Image.open(self.dst).convert("RGBA"), dtype=np.int16)
        self.assertIn("substituted", self.fc.verify(self.dst))

    def test_a_picture_made_for_other_traits_is_refused(self):
        other = self.dst.with_name(self.dst.name[:-12] + "deadbeef.png")
        self.dst.rename(other)
        self.assertIn("different face traits", self.fc.verify(other))

    def test_a_face_not_drawn_yet_is_fine_if_its_name_is_ours(self):
        self.dst.unlink()
        self.assertIsNone(self.fc.verify(self.dst))

    def test_files_outside_the_cache_or_oddly_named_are_refused(self):
        stray = self.tmp / "kai.png"
        shutil.copyfile(self.dst, stray)
        self.assertIn("not inside the face cache", self.fc.verify(stray))
        odd = self.dst.with_name("hello.png")
        shutil.copyfile(self.dst, odd)
        self.assertIn("not a name", self.fc.verify(odd))


class GateDemo(unittest.TestCase):
    def test_every_rejection_case_is_refused_for_its_stated_reason(self):
        """production/demos/gate_rejections.py (Test G): 10 refusals and 3 controls, on temp copies only."""
        import subprocess
        out = Path(tempfile.mkdtemp()) / "report.json"
        r = subprocess.run([sys.executable, "-W", "ignore", str(ROOT / "production/demos/gate_rejections.py"), "--out", str(out)],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        cases = json.loads(out.read_text())["cases"]
        self.assertGreaterEqual(len(cases), 13)
        self.assertTrue(all(c["pass_"] for c in cases))


class Estimate(Sandbox):
    def test_estimate_names_frames_and_never_mentions_1080p_as_ready(self):
        _, d = self.project()
        (d / "timings.json").write_text(json.dumps({"duration": 10.0, "words": ["a"]}), encoding="utf-8")
        e = oddtown.estimate("t1")
        self.assertEqual(e["frames"], 240)
        self.assertIn("unqualified", e["authorization_text"])


class BreakdownPackageContinuity(Sandbox):
    def test_breakdown_extracts_cast_props_fx_gaze_and_missing(self):
        _, d = self.project()
        (d / "plan.json").write_text(json.dumps({
            "cast": {"kai": "s02:kai"},
            "beats": [{
                "text": "Kai checks the roll book.", "set": "classroom", "lighting": "night_interior",
                "props": [{"prop": "roll_book"}], "shots": [{"type": "close"}],
                "fx": [{"kind": "glow"}], "signs": [{"text": "NORA"}],
                "do": [{"who": "kai", "do": "gaze", "dir": "left", "at": 0},
                       {"who": "kai", "do": "say", "at": 0.2}],
            }],
        }), encoding="utf-8")
        bd = oddtown.project_breakdown("t1", save=True)
        self.assertEqual(bd["locations"], ["classroom"])
        self.assertEqual(bd["important_objects"], ["roll_book"])
        self.assertEqual(bd["gazes"], ["left"])
        self.assertEqual(bd["sound_requirements"]["dialogue_actors"], ["kai"])
        self.assertEqual(bd["missing_capabilities"], [])
        self.assertIn("breakdown", oddtown.load_project("t1"))

    def test_package_stays_blocked_until_approvals_and_commercial_stamp_exist(self):
        _, d = self.project()
        pkg = oddtown.project_package("t1", write=True)
        self.assertFalse(pkg["ready_for_manual_publish"])
        self.assertTrue(pkg["blockers"])
        self.assertTrue((d / "publishing_package.json").is_file())
        (d / "out.mp4").write_bytes(b"mp4")
        (d / "audio").mkdir()
        (d / "audio" / "vo.wav").write_bytes(b"wav")
        for sc, words_ in (("look", "yes look ok"), ("audio", "yes audio ok"), ("final", "yes final ok")):
            oddtown.approve("t1", sc, words_)
        (d / "out.provenance.json").write_text(json.dumps({
            "mode": "commercial", "publishable_assets": True, "problems": [],
            "out_sha256": oddtown.sha(d / "out.mp4"),
        }), encoding="utf-8")
        pkg2 = oddtown.project_package("t1")
        self.assertTrue(pkg2["ready_for_manual_publish"])
        self.assertEqual(pkg2["blockers"], [])

    def test_series_check_catches_unknown_cast_and_unrecompiled_prop(self):
        sd = oddtown.SERIES / "s1"
        sd.mkdir(parents=True)
        (sd / "characters.json").write_text(json.dumps({"s02:kai": {"role": "student"}}), encoding="utf-8")
        (sd / "continuity.json").write_text(json.dumps({"episodes": []}), encoding="utf-8")
        _, d = self.project()
        (d / "plan.json").write_text(json.dumps({
            "cast": {"kai": "s02:kai", "ghost": "s02:unknown"},
            "beats": [
                {"text": "Kai holds the roll book.", "set": "classroom", "props": [{"prop": "roll_book"}]},
                {"text": "The roll book opens.", "set": "classroom", "props": []},
            ],
        }), encoding="utf-8")
        res = oddtown.series_check("s1", "t1")
        self.assertFalse(res["ok"])
        self.assertTrue(any("s02:unknown" in x for x in res["problems"]))
        self.assertTrue(any("roll_book" in w for w in res["warnings"]))
        oddtown.series_record("s1", "t1")
        self.assertEqual(len(json.loads((sd / "continuity.json").read_text())["episodes"]), 1)


class ProvenanceAndLegacyGuards(Sandbox):
    def test_provenance_cli_resolves_clip_name_and_rejects_missing_clip(self):
        import io
        from contextlib import redirect_stderr, redirect_stdout
        out_buf, err_buf = io.StringIO(), io.StringIO()
        with redirect_stdout(out_buf), redirect_stderr(err_buf):
            rc = provenance.main(["present_roll", "--mode", "commercial"])
        self.assertEqual(rc, 1)
        self.assertIn("voice:", out_buf.getvalue().lower())   # the narration audio is not shipped
        with redirect_stdout(io.StringIO()), redirect_stderr(err_buf):
            rc2 = provenance.main(["no_such_clip_xyz", "--mode", "commercial"])
        self.assertEqual(rc2, 2)

    def test_legacy_standalone_run_refuses_commercial_and_project_partial(self):
        from bounce import run
        from unittest import mock
        _, d = self.project()
        sc = d / "story.py"
        sc.write_text("# stub", encoding="utf-8")
        with mock.patch.dict(os.environ, {"ODDTOWN_MODE": "commercial"}):
            with mock.patch.object(sys, "argv", ["run.py", str(sc)]):
                with self.assertRaises(SystemExit):
                    run.main()
        with mock.patch.dict(os.environ, {"ODDTOWN_MODE": "diagnostic"}):
            with mock.patch.object(sys, "argv", ["run.py", str(sc), "--frames", "1-2"]):
                with self.assertRaises(SystemExit):
                    run.main()

    def test_post_final_lifecycle_and_tamper_protection(self):
        _, d = self.project()
        (d / "out.mp4").write_bytes(b"preview-mp4")
        (d / "audio").mkdir()
        (d / "audio" / "vo.wav").write_bytes(b"wav")
        for sc, words_ in (("look", "yes look ok"), ("audio", "yes audio ok"), ("final", "yes final ok")):
            oddtown.approve("t1", sc, words_)
        oddtown.set_state("t1", "final_authorized")
        # Simulate final 1080p render overwriting out.mp4 and writing commercial out.provenance.json
        (d / "out.mp4").write_bytes(b"final-1080p-mp4")
        (d / "out.provenance.json").write_text(json.dumps({
            "mode": "commercial", "publishable_assets": True, "problems": [],
            "out_sha256": oddtown.sha(d / "out.mp4"),
        }), encoding="utf-8")
        oddtown.set_state("t1", "final_completed")
        oddtown.set_state("t1", "delivery_ready")
        pkg = oddtown.project_package("t1")
        self.assertTrue(pkg["ready_for_manual_publish"])
        # Replacing out.mp4 after stamp must fail package + gate
        (d / "out.mp4").write_bytes(b"diagnostic-overwrite")
        self.assertFalse(oddtown.project_package("t1")["ready_for_manual_publish"])

    def test_script_lock_refuses_to_overwrite_missing_original_and_sfx_lists_parse(self):
        _, d = self.project()
        oddtown.script_lock("t1")
        (d / "script.original.txt").unlink()
        with self.assertRaises(SystemExit):
            oddtown.script_lock("t1")
        (d / "plan.json").write_text(json.dumps({
            "beats": [{"text": "Hello there.", "set": "classroom", "sfx": [["thud", 0.5, 0.8]]}]
        }), encoding="utf-8")
        bd = oddtown.project_breakdown("t1")
        self.assertEqual(bd["sound_requirements"]["sfx"], ["thud"])
        self.assertEqual(bd["missing_capabilities"], [])

    def test_voicetxn_failed_commit_clears_ready_and_provenance_prefix_checks(self):
        d = self.tmp / "vclip"
        (d / "audio").mkdir(parents=True)
        (d / "script.txt").write_text("one two three", encoding="utf-8")
        voicetxn.transact(d, lambda a: (a / "vo_raw.wav").write_bytes(b"RIFFg1") or (a / "voice_provenance.json").write_text("{}"),
                          lambda st: (st / "audio" / "vo.wav").write_bytes(b"p1") and None or (st / "timings.json").write_text('{"g":1}'))
        real = os.replace
        from unittest import mock

        def flaky(src, dst):
            if str(dst).endswith("timings.json") and "old" not in str(src):
                raise PermissionError("held open")
            return real(src, dst)

        with mock.patch.object(voicetxn.os, "replace", flaky):
            with self.assertRaises(PermissionError):
                voicetxn.transact(d, lambda a: (a / "vo_raw.wav").write_bytes(b"RIFFg2") or (a / "voice_provenance.json").write_text("{}"),
                                  lambda st: (st / "audio" / "vo.wav").write_bytes(b"p2") and None or (st / "timings.json").write_text('{"g":2}'))
        self.assertIsNone(voicetxn.recover(d))
        self.assertEqual((d / "timings.json").read_text(), '{"g":1}')

        # extra_ok prefix must not match sibling directory or .. traversal
        man = provenance.Manifest()
        allowed = self.tmp / "blender"
        sibling = self.tmp / "blender_evil"
        allowed.mkdir()
        sibling.mkdir()
        evil = sibling / "x.png"
        evil.write_bytes(b"x")
        self.assertIsNotNone(provenance.check_path(man, evil, extra_ok=(allowed,)))
        self.assertIsNotNone(provenance.check_path(man, allowed / ".." / "blender_evil" / "x.png", extra_ok=(allowed,)))

        # register_own_audio with invalid rights must not leave vo_raw behind
        import make_voice
        src_wav = self.tmp / "bad_own.wav"
        src_wav.write_bytes(b"RIFFx")
        out_audio = self.tmp / "own_out"
        with self.assertRaises(ValueError):
            make_voice.register_own_audio(str(src_wav), str(out_audio), "I do not own this")
        self.assertFalse((out_audio / "vo_raw.wav").exists())


class DragonAssetsAndSet(unittest.TestCase):
    def test_dragon_props_captain_rooftop_and_creature_are_indexed_and_cleared(self):
        recs = {r["id"]: r for r in oddtown.build_index()}
        for aid in ("s02:captain", "set:guild_rooftop", "prop:dragon_scale", "prop:dragon_collar", "prop:dragon_collar_broken"):
            self.assertIn(aid, recs)
            self.assertEqual(recs[aid]["style"], "style_02")
            self.assertIs(recs[aid]["commercial"], True)
        import creatures
        import proplib
        self.assertIn("iron_dragon", creatures.STYLES)
        for pname in ("dragon_scale", "dragon_collar", "dragon_collar_broken"):
            self.assertIn(pname, proplib.BUILDERS)

    def test_contract_one_project_lock_and_asset_gate_consistent(self):
        oddtown.script_check("contract_one", require_plan=True)
        bd = oddtown.project_breakdown("contract_one")
        self.assertEqual(bd["missing_capabilities"], [])
        self.assertEqual(bd["blocked_commercial"], [])


if __name__ == "__main__":
    unittest.main()
