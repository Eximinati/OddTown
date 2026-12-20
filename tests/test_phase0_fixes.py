"""Phase 0 regression tests: each class names the audit issue (OddTown audit, 2026-12-19) it keeps closed."""
import copy
import importlib
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import warnings
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "bounce" / "core", ROOT / "bounce" / "tools", ROOT / "tools", ROOT / "audio_tools"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
import provenance as P  # noqa: E402
import formats  # noqa: E402
import setinfo  # noqa: E402
import settings  # noqa: E402
import styles  # noqa: E402

KAI = {"set": "classroom", "actors": {"kai": "s02:kai"}}


class ApprovalFixture(unittest.TestCase):
    """A small fake project (its own manifest, lock and files) so approval rules are tested without depending on which
    real characters or tracks happen to be approved today."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(__import__("shutil").rmtree, self.root, True)
        cast = self.root / "assets" / "style02" / "cast"
        cast.mkdir(parents=True)
        (self.root / "assets" / "sfx").mkdir(parents=True)
        (self.root / "assets" / "style02" / "wardrobe").mkdir(parents=True)
        for cid, outfit in (("ana", "outfit-ana"), ("ben", "outfit-ben"), ("cy", "outfit-ana")):
            (cast / (cid + ".json")).write_text(json.dumps({"id": cid, "outfit": {"asset_id": outfit},
                                                            "dependencies": [outfit]}))
        (self.root / "assets" / "sfx" / "pop.wav").write_bytes(b"RIFFpop")
        (self.root / "assets" / "style02" / "wardrobe" / "ana-torso.png").write_bytes(b"PNGana")
        (self.root / "assets" / "style02" / "wardrobe" / "ben-torso.png").write_bytes(b"PNGben")
        entries = [
            {"asset_id": "cast-records", "category": "character", "commercial_usage_status": "cleared-original",
             "file_hash": "procedural", "covers": ["assets/style02/cast/*.json"]},
            {"asset_id": "outfit-ana", "category": "clothing", "commercial_usage_status": "cleared-original",
             "file_hash": "procedural", "dependencies": ["tex-ana"]},
            {"asset_id": "outfit-ben", "category": "clothing", "commercial_usage_status": "cleared-original",
             "file_hash": "procedural", "dependencies": ["tex-ben"]},
            {"asset_id": "tex-ana", "category": "texture", "commercial_usage_status": "cleared-original",
             "file_hash": "procedural", "covers": ["assets/style02/wardrobe/ana-*.png"]},
            {"asset_id": "tex-ben", "category": "texture", "commercial_usage_status": "cleared-original",
             "file_hash": "procedural", "covers": ["assets/style02/wardrobe/ben-*.png"]},
            {"asset_id": "sfx", "category": "audio", "commercial_usage_status": "cleared-cc0", "file_hash": "bundled",
             "covers": ["assets/sfx/"]},
            {"asset_id": "set-room", "category": "environment", "commercial_usage_status": "cleared-original",
             "file_hash": "procedural", "local_path": "bounce/render/setlib/room.py", "dependencies": []},
        ]
        man = P.Manifest()
        man.root, man.entries = self.root, entries
        man.by_id = {e["asset_id"]: e for e in entries}
        # "reviewed and locked": ana and ben and their textures; cy was never reviewed
        man.lock = {r: P.sha256_file(self.root / r) for r in (
            "assets/style02/cast/ana.json", "assets/style02/cast/ben.json", "assets/sfx/pop.wav",
            "assets/style02/wardrobe/ana-torso.png", "assets/style02/wardrobe/ben-torso.png")}
        self.man = man

    def pre(self, *actors):
        bake = {"set": "room", "actors": {a: "s02:" + a for a in actors}}
        return P.preflight(str(self.root), [bake], P.COMMERCIAL, need_audio=False, man=self.man)


class CommercialScopeQA01(ApprovalFixture):
    """OT-QA-01: a clip is judged on what it uses; unrelated unreviewed assets warn, used ones block."""

    def test_an_unreviewed_character_is_blocked(self):
        self.assertIn("provenance_lock.json", P.check_actor(self.man, "s02:cy"))
        rep = self.pre("cy")
        self.assertFalse(rep.ok)
        with self.assertRaises(RuntimeError):
            rep.enforce()

    def test_a_reviewed_and_locked_character_passes(self):
        self.assertIsNone(P.check_actor(self.man, "s02:ana"))
        self.assertTrue(self.pre("ana").ok, self.pre("ana").text())

    def test_an_unrelated_unresolved_character_only_warns(self):
        rep = self.pre("ana")
        self.assertTrue(rep.ok, rep.text())
        self.assertTrue(any("cast/cy.json" in w for w in rep.warnings))

    def test_reviewing_and_locking_a_character_lets_it_pass(self):
        self.assertFalse(self.pre("cy").ok)
        self.man.lock["assets/style02/cast/cy.json"] = P.sha256_file(self.root / "assets/style02/cast/cy.json")
        self.assertTrue(self.pre("cy").ok, self.pre("cy").text())

    def test_an_unauthorized_change_to_a_used_record_fails(self):
        (self.root / "assets/style02/cast/ana.json").write_text('{"id": "ana", "outfit": {"asset_id": "outfit-ben"}}')
        self.assertIn("changed since it was locked", P.check_actor(self.man, "s02:ana"))
        self.assertFalse(self.pre("ana").ok)

    def test_a_changed_texture_blocks_only_the_character_that_wears_it(self):
        (self.root / "assets/style02/wardrobe/ben-torso.png").write_bytes(b"PNGswapped")
        ana, ben = self.pre("ana"), self.pre("ben")
        self.assertTrue(ana.ok, ana.text())
        self.assertTrue(any("ben-torso" in w for w in ana.warnings))
        self.assertFalse(ben.ok)
        self.assertIn("ben-torso", ben.text())

    def test_shared_folders_always_block(self):
        (self.root / "assets/sfx/pop.wav").write_bytes(b"RIFFother")
        rep = self.pre("ana")
        self.assertFalse(rep.ok)
        self.assertIn("pop.wav", rep.text())

    def test_an_unclaimed_file_in_a_scoped_folder_fails_closed(self):
        (self.root / "assets/style02/wardrobe/mystery.png").write_bytes(b"?")
        rep = self.pre("ana")
        self.assertFalse(rep.ok)
        self.assertIn("mystery.png", rep.text())

    def test_old_check_dirs_signature_still_lists_everything(self):
        found = P.check_dirs(self.man, ("assets/style02/cast",))
        self.assertTrue(any("cy.json" in p for p in found))

    def test_stamp_records_warnings(self):
        rep = self.pre("ana")
        rec = P.stamp(str(self.root), P.COMMERCIAL, rep)
        self.assertTrue(rec["publishable_assets"])
        self.assertTrue(rec["warnings"])

    def test_the_real_repository_gate_still_passes_a_cleared_cast(self):
        rep = P.preflight("unused", [KAI], P.COMMERCIAL, need_audio=False)
        self.assertTrue(rep.ok, rep.text())


class MusicApprovalFixture(unittest.TestCase):
    """Commercial music: an unverified track is blocked, a properly cleared one passes, a changed file fails."""

    def setUp(self):
        self.clip = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(__import__("shutil").rmtree, self.clip, True)
        (self.clip / "audio").mkdir()
        self.track = self.clip / "audio" / "music.wav"
        self.track.write_bytes(b"RIFFsong")

    def man(self, status):
        m = P.Manifest()
        m.entries = [{"asset_id": "music-x", "category": "music", "commercial_usage_status": status,
                      "file_hash": "sha256:" + P.sha256_file(self.track), "local_path": "assets/music/x.wav"}]
        m.by_id = {e["asset_id"]: e for e in m.entries}
        return m

    def test_unverified_owner_track_is_blocked(self):
        self.assertIsNotNone(P.check_music(self.man("owner-supplied-verification-pending"), self.clip))

    def test_cleared_track_passes(self):
        self.assertIsNone(P.check_music(self.man("cleared-cc0"), self.clip))

    def test_a_changed_track_fails(self):
        m = self.man("cleared-cc0")
        self.track.write_bytes(b"RIFFedited")
        self.assertIsNotNone(P.check_music(m, self.clip))

    def test_adding_a_track_with_only_a_statement_is_not_cleared(self):
        import sounds
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "assets").mkdir()
            (root / "assets" / "manifest.json").write_text(json.dumps({"assets": []}))
            src = root / "song.wav"
            src.write_bytes(b"RIFFsong")
            with mock.patch.object(sounds, "ROOT", root), mock.patch.object(sounds, "MANIFEST", root / "assets" / "manifest.json"), \
                    redirect_stdout(io.StringIO()):
                sounds.add(src, "happy", "the uploader said it is free")
            rows = json.loads((root / "assets" / "manifest.json").read_text())["assets"]
            self.assertEqual(rows[0]["commercial_usage_status"], "owner-supplied-verification-pending")


class CharacterApprovalCHR05(unittest.TestCase):
    """OT-CHR-05: one generated status table that always agrees with the gate; no blanket approval."""

    def test_committed_table_matches_the_gate(self):
        import character_status
        with redirect_stdout(io.StringIO()):
            self.assertEqual(character_status.main(["--check"]), 0)

    def test_table_rows_follow_the_gate_for_each_status(self):
        import character_status
        self.assertEqual(character_status.classify(None), "cleared")
        self.assertEqual(character_status.classify("x is not in assets/provenance_lock.json (new file)"), "awaiting-owner-review")
        self.assertEqual(character_status.classify("x is candidate-pending-review (y)"), "design-under-review")
        self.assertEqual(character_status.classify("depends on uncleared assets"), "blocked")

    def test_style_files_do_not_claim_a_status_of_their_own(self):
        for f in sorted((ROOT / "production" / "styles").glob("style_0*.json")):
            status = json.loads(f.read_text(encoding="utf-8")).get("commercial_status", "")
            self.assertTrue(status.startswith("per-character"), f.name)


class LegacyAvatarsCHR10ENV01(unittest.TestCase):
    """OT-CHR-10 / OT-ENV-01: legacy Roblox-origin avatars fail in preflight, the same as at render time."""

    def test_preflight_refuses_a_legacy_avatar(self):
        rep = P.preflight("unused", [{"set": "classroom", "actors": {"a": "ben"}}], P.COMMERCIAL, need_audio=False)
        self.assertIn("Roblox-origin", rep.text())
        self.assertFalse(rep.ok)

    def test_studio_original_still_passes(self):
        self.assertIsNone(P.check_actor(P.Manifest(), "s02:kai"))

    def test_manifest_keeps_legacy_assets_out_of_the_cleared_library(self):
        e = P.Manifest().by_id["roblox-bundled-avatars"]
        self.assertEqual(e["commercial_usage_status"], "restricted-roblox-terms")
        self.assertIn("user_decision", e)                     # the owner's earlier decision is kept as a record


class PathsQA03(unittest.TestCase):
    def test_windows_and_unc_paths_are_outside_the_project(self):
        man = P.Manifest()
        for path in ("C:/Windows/Fonts/arialbd.ttf", "D:\\x\\y.png", "\\\\server\\share\\a.png"):
            self.assertIn("outside the project", P.check_path(man, path), path)

    def test_a_normal_posix_project_path_is_still_inside(self):
        self.assertEqual(P.Manifest().rel(ROOT / "assets" / "sfx" / "amb_park.wav"), "assets/sfx/amb_park.wav")


class ResourcesQA04(unittest.TestCase):
    def test_loading_a_plan_closes_its_files(self):
        import plan_story
        clip = ROOT / "bounce" / "clips" / "blackboard_1b"
        with warnings.catch_warnings():
            warnings.simplefilter("error", ResourceWarning)
            plan_story.Plan(str(clip))


class OptionalImportsQA02(unittest.TestCase):
    def test_post_does_not_need_opencv_to_import(self):
        src = (ROOT / "bounce" / "tools" / "post.py").read_text(encoding="utf8")
        self.assertIsNone(re.search(r"^import cv2", src, re.M))

    def test_ci_workflow_runs_the_suite(self):
        wf = (ROOT / ".github" / "workflows" / "tests.yml").read_text(encoding="utf8")
        self.assertIn("unittest discover tests", wf)
        self.assertIn("requirements.lock", wf)


class MusicENV02(unittest.TestCase):
    def test_romantic_cue_is_never_scored_as_happy(self):
        import bible_plan
        have = {m for row in bible_plan._sounds().library() for m in row["moods"]}
        if "romantic" in have:
            self.skipTest("the library now has a romantic track")
        self.assertIsNone(bible_plan._mood_for("soft romantic piano as they meet"))
        self.assertEqual(bible_plan._mood_missing("soft romantic piano as they meet"), "romantic")


class OwnerSoundsPolicy(unittest.TestCase):
    """Phase 0 audio policy: the Sounds folder is kept, and its tracks wait for licence evidence before commercial use."""

    def test_sounds_folder_is_preserved(self):
        names = sorted(p.name for p in (ROOT / "Sounds").iterdir())
        for f in ("background music", "break.wav", "whoosh-3.wav"):
            self.assertIn(f, names)


class SetsENV10SEC03(unittest.TestCase):
    def test_a_typo_is_refused_with_the_known_sets(self):
        with self.assertRaises(ValueError) as cm:
            setinfo.validate("pine_stret")
        self.assertIn("pine_street", str(cm.exception))

    def test_a_path_is_never_a_set_name(self):
        for bad in ("../../x", "setlib/../a", "A B", "", None):
            with self.assertRaises(ValueError):
                setinfo.validate(bad)

    def test_every_set_used_by_a_committed_plan_is_known(self):
        for plan in sorted((ROOT / "bounce" / "clips").glob("*/plan.json")):
            data = json.loads(plan.read_text(encoding="utf8"))
            for b in data.get("beats", []):
                self.assertTrue(setinfo.known(b.get("set", "baseplate")), "%s: %s" % (plan.parent.name, b.get("set")))

    def test_renderer_and_planner_validate_before_use(self):
        sets = (ROOT / "bounce" / "render" / "sets.py").read_text(encoding="utf8")
        self.assertLess(sets.index("setinfo.validate(name)"), sets.index("spec.loader.exec_module(mod)"))
        plan = (ROOT / "bounce" / "tools" / "plan_story.py").read_text(encoding="utf8")
        self.assertIn('setinfo.validate(b.get("set", "baseplate"))', plan)


class AmbienceENV14(unittest.TestCase):
    def test_every_set_ambience_has_a_sound_file(self):
        sfx = ROOT / "assets" / "sfx"
        for name, info in sorted(setinfo.SETS.items()):
            amb = info.get("ambience")
            if amb:
                self.assertTrue((sfx / (amb[0] + ".wav")).is_file() or list(sfx.glob(amb[0] + "_[0-9]*.wav")),
                                "%s: %s" % (name, amb[0]))

    def test_mixer_reports_a_missing_bed(self):
        self.assertIn("has no sound file in assets/sfx", (ROOT / "audio_tools" / "mix.py").read_text(encoding="utf8"))


class FormatsARC01(unittest.TestCase):
    def test_registry_has_the_owner_formats(self):
        want = {"micro_short": (15, 30), "standard_short": (40, 60), "extended_short": (60, 90), "long_form": (300, 600)}
        for name, (lo, hi) in want.items():
            f = formats.get(name)
            self.assertEqual((f["min_s"], f["max_s"]), (lo, hi))
        self.assertEqual(formats.get()["name"], "standard_short")
        self.assertEqual(formats.get("custom", 75)["target_s"], 75.0)
        with self.assertRaises(ValueError):
            formats.get("custom")

    def test_docs_no_longer_hard_code_old_lengths(self):
        docs = [ROOT / "AGENTS.md", ROOT / "CLAUDE.md", ROOT / "production" / "writing" / "craft.md",
                ROOT / "production" / "workflows" / "video.md"] + list((ROOT / ".claude" / "skills").glob("*/SKILL.md"))
        for f in docs:
            text = f.read_text(encoding="utf8")
            for old in ("66-120", "1:06 to 2:00", "200-360", "30-150"):
                self.assertNotIn(old, text, "%s still says %s" % (f.relative_to(ROOT), old))

    def test_make_video_has_no_hidden_120_s_default(self):
        src = (ROOT / "make_video.py").read_text(encoding="utf8")
        self.assertNotIn("default=120.0", src)
        self.assertIn('"--format"', src)


class NarrationAUD04AUD08(unittest.TestCase):
    def test_narration_is_never_sped_up_by_default(self):
        self.assertEqual(formats.speed_for(60.0, 50.0), 1.0)
        self.assertEqual(formats.speed_for(90.0, 50.0, None), 1.0)

    def test_an_allowed_ceiling_is_respected(self):
        self.assertEqual(formats.speed_for(60.0, 50.0, 1.05), 1.05)
        self.assertEqual(formats.speed_for(52.0, 50.0, 1.05), 1.04)

    def test_overrun_is_reported_in_seconds_and_words(self):
        msg = formats.fit(65.0, formats.get("standard_short"))
        self.assertIn("by 5.0 s", msg)
        self.assertIn("cut about 15 words", msg)
        self.assertIsNone(formats.fit(52.0, formats.get("standard_short")))
        self.assertIn("under", formats.fit(30.0, formats.get("standard_short")))

    def test_no_hidden_tempo_cap_is_left_in_the_voice_tools(self):
        for f in ("bounce/tools/vo_prep.py", "bounce/tools/dub.py"):
            self.assertNotIn("min(1.25", (ROOT / f).read_text(encoding="utf8"), f)

    def test_default_voice_reads_at_natural_speed(self):
        self.assertEqual(settings.DEFAULTS["voice"]["speed"], 1.0)


class RenderJobsRND03(unittest.TestCase):
    def test_default_is_one_blender_job(self):
        self.assertEqual(settings.DEFAULTS["render_jobs"], 1)
        self.assertEqual(json.loads((ROOT / "settings.example.json").read_text())["render_jobs"], 1)
        sr = (ROOT / "bounce" / "tools" / "story_render.py").read_text(encoding="utf8")
        self.assertIn('ap.add_argument("--jobs", type=int, default=1)', sr)
        mv = (ROOT / "make_video.py").read_text(encoding="utf8")
        self.assertNotIn('"--jobs", "4"', mv)
        self.assertNotIn('a.jobs or "4"', mv)


class BlenderVersionRND04(unittest.TestCase):
    def test_version_rules(self):
        self.assertIsNone(settings.version_problem((3, 6, 23), "3.6"))
        self.assertIn("pinned", settings.version_problem((5, 3), "3.6"))
        self.assertIn("not supported", settings.version_problem((4, 2), ""))
        self.assertIsNone(settings.version_problem((5, 3), "5"))
        self.assertIn("could not be read", settings.version_problem((0,), "3.6"))

    def test_the_pinned_version_wins_over_a_newer_install(self):
        with tempfile.TemporaryDirectory() as d:
            new = Path(d) / "Blender 5.3" / "blender"
            old = Path(d) / "Blender 3.6" / "blender"
            for f in (new, old):
                f.parent.mkdir()
                f.write_text("")
            cfg = dict(settings.DEFAULTS, blender=str(new), blender_version="3.6")
            with mock.patch.object(settings, "load", return_value=cfg), \
                    mock.patch.dict(os.environ, {"BLENDER": str(old)}), \
                    mock.patch.object(settings.shutil, "which", return_value=None):
                self.assertEqual(settings.blender_exe(), str(old))

    def test_only_an_unsupported_version_is_a_clear_error(self):
        with tempfile.TemporaryDirectory() as d:
            exe = Path(d) / "Blender 4.2" / "blender"
            exe.parent.mkdir()
            exe.write_text("")
            cfg = dict(settings.DEFAULTS, blender=str(exe), blender_version="")
            with mock.patch.object(settings, "load", return_value=cfg), mock.patch.dict(os.environ, {"BLENDER": ""}), \
                    mock.patch.object(settings.shutil, "which", return_value=None), \
                    mock.patch.object(settings.os.path, "isfile", side_effect=lambda p: p == str(exe)):
                with self.assertRaises(SystemExit) as cm:
                    settings.blender_exe()
            self.assertIn("Blender 4.2 is not supported", str(cm.exception))


class SetupSEC01SEC02(unittest.TestCase):
    def setUp(self):
        import setup_check
        self.sc = importlib.reload(setup_check)

    def test_python_3_10_is_refused(self):
        with mock.patch.object(sys, "version_info", (3, 10, 12)), redirect_stdout(io.StringIO()):
            self.sc.check_python()
        self.assertTrue(any("3.10 is too old" in p for p in self.sc.problems))

    def test_look_only_mode_installs_nothing(self):
        real = importlib.import_module

        def fake_import(name, *a, **k):
            if name == "edge_tts":
                raise ImportError(name)
            return real(name, *a, **k)
        with mock.patch.object(self.sc, "run") as run, mock.patch.object(self.sc.importlib, "import_module", fake_import), \
                mock.patch.object(settings, "load", return_value=dict(settings.DEFAULTS, voice={"provider": "kokoro"})), \
                redirect_stdout(io.StringIO()):
            self.sc.check_packages(False)
            self.sc.check_voice(False, False)
        run.assert_not_called()

    def test_a_tampered_kokoro_download_is_rejected(self):
        import make_voice
        with tempfile.TemporaryDirectory() as d, mock.patch.object(make_voice, "KOKORO_DIR", d), \
                mock.patch.object(make_voice.urllib.request, "urlretrieve", lambda url, dst: Path(dst).write_bytes(b"x")), \
                redirect_stdout(io.StringIO()):
            with self.assertRaises(RuntimeError):
                make_voice.kokoro_download()
            self.assertEqual(os.listdir(d), [])

    def test_zstd_needs_a_clear_message(self):
        src = (ROOT / "rbx" / "rbxm.py").read_text(encoding="utf8")
        self.assertIn("needs Python 3.14 or newer", src)

    def test_requirements_are_pinned(self):
        lines = [l for l in (ROOT / "requirements.lock").read_text().splitlines() if l and not l.startswith("#")]
        self.assertTrue(lines)
        for l in lines:
            self.assertRegex(l, r"^[A-Za-z0-9_.\-\[\]]+==[\w.]+$")


class BlenderPerMachineReview(unittest.TestCase):
    """Review item 2: each machine's configured Blender version is respected; nothing inconsistent is installed."""

    def setUp(self):
        import setup_check
        self.sc = importlib.reload(setup_check)

    def run_fix(self, pin, winget=True):
        cfg = dict(settings.DEFAULTS, blender_version=pin)
        with mock.patch.object(settings, "load", return_value=cfg), \
                mock.patch.object(settings, "blender_exe", return_value=None), \
                mock.patch.object(self.sc, "have_winget", return_value=winget), \
                mock.patch.object(self.sc, "run") as run, redirect_stdout(io.StringIO()) as out:
            self.sc.check_blender(True)
        return run, out.getvalue()

    def test_install_follows_the_machine_pin(self):
        run, _ = self.run_fix("3.6")
        self.assertIn("3.6.23", run.call_args[0][0])
        run, _ = self.run_fix("5.3.1")
        self.assertIn("5.3.1", run.call_args[0][0])
        self.assertNotIn("3.6.23", run.call_args[0][0])

    def test_a_pin_without_an_exact_release_installs_nothing(self):
        for pin in ("5.3", "5", ""):
            run, out = self.run_fix(pin)
            run.assert_not_called()
            self.assertIn("names no exact release", out)

    def test_without_winget_nothing_is_installed_silently(self):
        run, out = self.run_fix("3.6", winget=False)
        run.assert_not_called()
        self.assertIn("install Blender 3.6.23 yourself", out)

    def test_look_only_never_installs(self):
        with mock.patch.object(settings, "blender_exe", return_value=None), mock.patch.object(self.sc, "run") as run, \
                redirect_stdout(io.StringIO()):
            self.sc.check_blender(False)
        run.assert_not_called()

    def test_a_failed_probe_gives_a_clear_diagnostic(self):
        with mock.patch.object(settings.subprocess if hasattr(settings, "subprocess") else __import__("subprocess"),
                               "run", side_effect=OSError("permission denied")):
            v, why = settings.probe_version("/opt/odd/blender")
        self.assertEqual(v, (0,))
        self.assertIn("could not start", why)
        fake = mock.Mock(stdout="", stderr="libGL error: no driver\n", returncode=1)
        with mock.patch("subprocess.run", return_value=fake):
            v, why = settings.probe_version("/opt/odd/blender")
        self.assertIn("libGL error", why)
        timeout = __import__("subprocess").TimeoutExpired("blender", 60)
        with mock.patch("subprocess.run", side_effect=timeout):
            self.assertIn("did not answer", settings.probe_version("/opt/odd/blender")[1])

    def test_setup_reports_an_unreadable_version(self):
        fake = mock.Mock(stdout="garbage\n", stderr="Segmentation fault\n", returncode=139)
        with mock.patch.object(settings, "blender_exe", return_value="/opt/odd/blender"), \
                mock.patch.object(self.sc.subprocess, "run", return_value=fake), redirect_stdout(io.StringIO()) as out:
            self.sc.check_blender(False)
        self.assertIn("version could not be read", out.getvalue())
        self.assertIn("Segmentation fault", out.getvalue())

    def test_a_dedicated_gpu_machine_can_pin_5(self):
        self.assertIsNone(settings.version_problem((5, 3, 1), "5"))
        self.assertIsNone(settings.version_problem((5, 3, 1), "5.3"))
        self.assertIsNotNone(settings.version_problem((3, 6, 23), "5"))


class FormatPersistenceReview(unittest.TestCase):
    """Review item 3: the chosen format and an explicit duration are saved and reused; bad values are refused."""

    def setUp(self):
        self.clip = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(__import__("shutil").rmtree, self.clip, True)

    def args(self, **kw):
        base = dict(format=None, target=None, allow_speed=None)
        base.update(kw)
        return mock.Mock(**base)

    def choose(self, persist=True, **kw):
        import make_video
        with redirect_stdout(io.StringIO()) as out:
            got = make_video._format_choice(self.args(**kw), str(self.clip), persist=persist)
        return got, out.getvalue()

    def test_choice_is_saved_and_reused(self):
        (self.clip / "project.json").write_text(json.dumps({"name": "x"}))
        self.assertEqual(self.choose(format="custom", target=75)[0], ("custom", 75))
        self.assertEqual(formats.saved(self.clip), ("custom", 75.0))
        self.assertEqual(self.choose()[0], ("custom", 75.0))                  # a later command, no flags
        self.assertEqual(json.loads((self.clip / "project.json").read_text())["name"], "x")   # nothing else lost

    def test_plan_json_is_used_when_there_is_no_project_record(self):
        (self.clip / "plan.json").write_text(json.dumps({"beats": []}))
        self.choose(format="extended_short")
        self.assertEqual(formats.saved(self.clip), ("extended_short", None))
        self.assertIn("beats", json.loads((self.clip / "plan.json").read_text()))

    def test_old_videos_without_a_format_keep_working(self):
        (self.clip / "plan.json").write_text(json.dumps({"beats": []}))
        self.assertEqual(self.choose()[0], (None, None))
        self.assertEqual(formats.get()["name"], "standard_short")

    def test_invalid_and_contradictory_values_are_refused(self):
        for kw in (dict(format="custom"), dict(format="nope"), dict(target=-5), dict(allow_speed=0.9),
                   dict(allow_speed=1.6), dict(target="abc")):
            with self.assertRaises(SystemExit, msg=str(kw)):
                self.choose(**kw)

    def test_a_target_outside_the_named_format_warns(self):
        _, out = self.choose(persist=False, format="standard_short", target=80)
        self.assertIn("outside Standard Short", out)

    def test_aspect_mismatch_warns_and_explicit_aspect_is_kept(self):
        (self.clip / "plan.json").write_text(json.dumps({"beats": []}))
        _, out = self.choose(persist=False, format="long_form")
        self.assertIn('add "aspect": "16:9"', out)
        (self.clip / "plan.json").write_text(json.dumps({"beats": [], "aspect": "9:16"}))
        _, out = self.choose(persist=False, format="long_form")
        self.assertIn("which is kept", out)
        self.assertEqual(json.loads((self.clip / "plan.json").read_text())["aspect"], "9:16")
        (self.clip / "plan.json").write_text(json.dumps({"beats": [], "aspect": "16:9"}))
        self.assertIsNone(formats.aspect_warning(self.clip, "long_form"))


class ProductionVoicePolicyReview(unittest.TestCase):
    """Review item 4: Edge stays preview-only; Google AI Studio, Fish Audio and ElevenLabs need recorded evidence."""

    def setUp(self):
        self.man = P.Manifest()
        self.clip = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(__import__("shutil").rmtree, self.clip, True)
        (self.clip / "audio").mkdir()

    def imported(self, provider):
        import make_voice
        src = self.clip / "download.wav"
        src.write_bytes(b"RIFFvoice")
        make_voice.register_import(provider, str(src), str(self.clip / "audio"), "v1")
        return make_voice

    def test_providers_follow_one_policy(self):
        for pid in ("voice-provider-google-ai-studio", "voice-provider-fish-audio", "voice-provider-elevenlabs"):
            self.assertEqual(self.man.by_id[pid]["commercial_usage_status"], P.CONDITIONAL, pid)
            self.assertFalse(self.man.usable(self.man.by_id[pid]))
        self.assertFalse(self.man.usable(self.man.by_id["voice-provider-edge"]))

    def test_an_import_without_evidence_is_blocked(self):
        for provider in ("google-ai-studio", "fish-audio", "elevenlabs"):
            self.imported(provider)
            self.assertIn("needs usage evidence", P.check_voice(self.man, self.clip), provider)

    def test_recorded_evidence_lets_an_import_pass_and_tampering_fails(self):
        mv = self.imported("fish-audio")
        proof = self.clip / "plan.pdf"
        proof.write_bytes(b"%PDF plan page")
        mv.attach_usage_evidence(str(self.clip / "audio"), "Plus, monthly", str(proof), "provider terms page")
        self.assertIsNone(P.check_voice(self.man, self.clip))
        (self.clip / "audio" / "usage_evidence" / "plan.pdf").write_bytes(b"%PDF edited")
        self.assertIn("changed after it was recorded", P.check_voice(self.man, self.clip))

    def test_evidence_needs_a_plan_and_a_file(self):
        mv = self.imported("google-ai-studio")
        with self.assertRaises(ValueError):
            mv.attach_usage_evidence(str(self.clip / "audio"), "", str(self.clip / "download.wav"))
        with self.assertRaises(ValueError):
            mv.attach_usage_evidence(str(self.clip / "audio"), "Pro", str(self.clip / "missing.pdf"))

    def test_edge_preview_voice_is_never_commercial(self):
        raw = self.clip / "audio" / "vo_raw.mp3"
        raw.write_bytes(b"ID3edge")
        (self.clip / "audio" / "voice_provenance.json").write_text(json.dumps({"provider": "edge", "sha256": P.sha256_file(raw)}))
        self.assertIn("edge", P.check_voice(self.man, self.clip))


if __name__ == "__main__":
    unittest.main()


class Phase1AEdgeCases(unittest.TestCase):
    """Phase 1A closeout: exact Blender pins are checked against the real executable, and explicit durations persist or
    are refused (never silently replaced by a default)."""

    def setUp(self):
        self.clip = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(__import__("shutil").rmtree, self.clip, True)

    # --- Blender exact pins -------------------------------------------------------------------------------------
    FOLDER = r"C:\Program Files\Blender Foundation\Blender 3.6\blender.exe"

    def test_a_major_minor_folder_is_enough_for_a_major_minor_pin(self):
        with mock.patch("subprocess.run") as run:
            self.assertEqual(settings.probe_version(self.FOLDER, "3.6"), ((3, 6), None))
        run.assert_not_called()

    def test_an_exact_pin_runs_the_executable_when_the_folder_only_says_major_minor(self):
        fake = mock.Mock(stdout="Blender 3.6.5\n", stderr="", returncode=0)
        with mock.patch("subprocess.run", return_value=fake) as run:
            version, why = settings.probe_version(self.FOLDER, "3.6.23")
        run.assert_called_once()
        self.assertEqual(version, (3, 6, 5))
        self.assertIn("pinned", settings.version_problem(version, "3.6.23"))
        fake.stdout = "Blender 3.6.23\n"
        with mock.patch("subprocess.run", return_value=fake):
            version, why = settings.probe_version(self.FOLDER, "3.6.23")
        self.assertIsNone(settings.version_problem(version, "3.6.23"))

    def test_an_unconfirmable_exact_pin_is_refused_with_a_reason(self):
        with mock.patch("subprocess.run", side_effect=OSError("access denied")):
            version, why = settings.probe_version(self.FOLDER, "3.6.23")
        self.assertEqual(version, (0,))
        self.assertIn("could not start", why)
        self.assertIn("cannot confirm the exact pin 3.6.23", why)

    def test_blender_exe_refuses_a_wrong_patch_release_in_a_major_minor_folder(self):
        exe_dir = self.clip / "Blender 3.6"
        exe_dir.mkdir()
        exe = exe_dir / "blender"
        exe.write_text("")
        cfg = dict(settings.DEFAULTS, blender=str(exe), blender_version="3.6.23")
        fake = mock.Mock(stdout="Blender 3.6.5\n", stderr="", returncode=0)
        with mock.patch.object(settings, "load", return_value=cfg), mock.patch("subprocess.run", return_value=fake), \
                mock.patch("shutil.which", return_value=None), mock.patch("glob.glob", return_value=[]), \
                mock.patch.dict(os.environ, {"BLENDER": ""}):
            self.assertIsNone(settings.blender_exe(required=False))
            fake.stdout = "Blender 3.6.23\n"
            self.assertEqual(settings.blender_exe(required=False), str(exe))

    # --- durations ----------------------------------------------------------------------------------------------
    def choose(self, persist=True, **kw):
        import make_video
        base = dict(format=None, target=None, allow_speed=None)
        base.update(kw)
        with redirect_stdout(io.StringIO()) as out:
            got = make_video._format_choice(mock.Mock(**base), str(self.clip), persist=persist)
        return got, out.getvalue()

    def test_a_target_only_change_persists_with_the_saved_format(self):
        (self.clip / "project.json").write_text(json.dumps({"name": "x", "format": "extended_short"}))
        self.assertEqual(self.choose(target=70)[0], ("extended_short", 70.0))
        self.assertEqual(formats.saved(self.clip), ("extended_short", 70.0))
        self.assertEqual(self.choose()[0], ("extended_short", 70.0))          # a later command reuses it

    def test_a_target_only_change_with_no_saved_format_uses_the_default_format(self):
        (self.clip / "plan.json").write_text(json.dumps({"beats": []}))
        default = formats.load()["default"]
        f = formats.get(default)
        t = round((f["min_s"] + f["max_s"]) / 2)
        self.assertEqual(self.choose(target=t)[0], (default, float(t)))
        self.assertEqual(formats.saved(self.clip), (default, float(t)))

    def test_a_look_only_command_saves_nothing(self):
        (self.clip / "project.json").write_text(json.dumps({"format": "extended_short"}))
        self.choose(persist=False, target=70)
        self.assertEqual(formats.saved(self.clip), ("extended_short", None))

    def test_zero_negative_and_non_finite_targets_are_refused_not_replaced(self):
        (self.clip / "project.json").write_text(json.dumps({"format": "custom", "target_s": 75}))
        for bad in (0, 0.0, -3, float("nan"), float("inf"), float("-inf"), "abc"):
            with self.assertRaises(SystemExit, msg=repr(bad)):
                self.choose(target=bad)
            self.assertEqual(formats.saved(self.clip), ("custom", 75.0), repr(bad))   # saved choice untouched
        for bad in (0, -1, float("nan"), float("inf")):
            with self.assertRaises(ValueError, msg=repr(bad)):
                formats.get("standard_short", bad)
            with self.assertRaises(ValueError, msg=repr(bad)):
                formats.get("custom", bad)
            self.assertTrue(formats.validate("standard_short", bad)[0], repr(bad))

    def test_a_corrupt_saved_target_is_ignored(self):
        (self.clip / "project.json").write_text('{"format": "custom", "target_s": NaN}')
        self.assertEqual(formats.saved(self.clip), ("custom", None))
        with self.assertRaises(ValueError):
            formats.save(self.clip, "custom", float("inf"))

    @unittest.skipUnless(importlib.util.find_spec("scipy") and importlib.util.find_spec("numpy"),
                         "vo_prep needs numpy and scipy (installed from requirements.lock in CI)")
    def test_vo_prep_refuses_a_zero_target_instead_of_using_the_default(self):
        (self.clip / "audio").mkdir()
        (self.clip / "script.txt").write_text("Hello.")
        tool = Path(__file__).resolve().parent.parent / "bounce" / "tools" / "vo_prep.py"
        for bad in ("0", "-2", "nan", "inf"):
            r = subprocess.run([sys.executable, str(tool), str(self.clip), str(self.clip / "script.txt"),
                                "--format", "standard_short", "--target", bad], capture_output=True, text=True,
                               timeout=120)
            self.assertNotEqual(r.returncode, 0, bad)
            self.assertIn("--target must be", r.stderr, bad)
