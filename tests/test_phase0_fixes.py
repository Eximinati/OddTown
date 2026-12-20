"""Phase 0 regression tests: each class names the audit issue (OddTown audit, 2026-12-19) it keeps closed."""
import copy
import importlib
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

UNLOCKED_S02 = ("cole", "finn", "grandpa", "mara", "mason", "rex", "tessa")
KAI = {"set": "classroom", "actors": {"kai": "s02:kai"}}
NORA = {"set": "classroom", "actors": {"nora": "s02:nora"}}


class CommercialScopeQA01(unittest.TestCase):
    """OT-QA-01: a clip is judged on what it uses; unrelated unreviewed assets warn, used ones block."""

    def setUp(self):
        self.man = P.Manifest()

    def test_unrelated_unlocked_records_warn_and_do_not_block(self):
        rep = P.preflight("unused", [KAI], P.COMMERCIAL, need_audio=False, man=self.man)
        self.assertTrue(rep.ok, rep.text())
        joined = "\n".join(rep.warnings)
        for cid in UNLOCKED_S02:
            self.assertIn("style02/cast/%s.json" % cid, joined)

    def test_an_unlocked_record_blocks_the_clip_that_casts_it(self):
        bake = {"set": "classroom", "actors": {"mara": "s02:mara"}}
        rep = P.preflight("unused", [bake], P.COMMERCIAL, need_audio=False, man=self.man)
        self.assertFalse(rep.ok)
        self.assertIn("actor s02:mara", rep.text())
        with self.assertRaises(RuntimeError):
            rep.enforce()

    def test_a_changed_texture_blocks_only_the_character_that_wears_it(self):
        man = copy.deepcopy(self.man)
        del man.lock["assets/style02/wardrobe/nora-torso--basecolor--1024.png"]       # an indirect dependency of nora
        kai = P.preflight("unused", [KAI], P.COMMERCIAL, need_audio=False, man=man)
        self.assertTrue(kai.ok, kai.text())
        self.assertTrue(any("nora-torso" in w for w in kai.warnings))
        nora = P.preflight("unused", [NORA], P.COMMERCIAL, need_audio=False, man=man)
        self.assertFalse(nora.ok)
        self.assertIn("nora-torso", nora.text())

    def test_shared_folders_always_block(self):
        man = copy.deepcopy(self.man)
        del man.lock["assets/sfx/amb_park.wav"]
        rep = P.preflight("unused", [KAI], P.COMMERCIAL, need_audio=False, man=man)
        self.assertFalse(rep.ok)
        self.assertIn("amb_park", rep.text())

    def test_an_unclaimed_file_in_a_scoped_folder_fails_closed(self):
        man = copy.deepcopy(self.man)
        use = P.ClipUse(man, ["s02:kai"], ["classroom"])
        self.assertTrue(use.depends_on(man, ROOT / "assets/style02/wardrobe/new_unknown.png", "assets/style02/wardrobe"))

    def test_old_check_dirs_signature_still_lists_everything(self):
        self.assertTrue(any("cole.json" in p for p in P.check_dirs(self.man)))

    def test_stamp_records_warnings(self):
        with tempfile.TemporaryDirectory() as d:
            rep = P.preflight("unused", [KAI], P.COMMERCIAL, need_audio=False, man=self.man)
            rec = P.stamp(d, P.COMMERCIAL, rep)
            self.assertTrue(rec["warnings"])


class CharacterApprovalCHR05(unittest.TestCase):
    """OT-CHR-05: one generated status table that always agrees with the gate; no blanket approval."""

    def test_committed_table_matches_the_gate(self):
        import character_status
        with redirect_stdout(io.StringIO()):
            self.assertEqual(character_status.main(["--check"]), 0)

    def test_the_seven_style02_records_stay_unapproved(self):
        lock = json.loads((ROOT / "assets" / "provenance_lock.json").read_text(encoding="utf-8"))
        table = json.loads((ROOT / "assets" / "character_status.json").read_text(encoding="utf-8"))["characters"]
        for cid in UNLOCKED_S02:
            self.assertNotIn("assets/style02/cast/%s.json" % cid, lock, "%s was locked without review" % cid)
            self.assertEqual(table["s02:" + cid]["status"], "awaiting-owner-review")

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

    def test_owner_tracks_are_pending_not_cleared(self):
        man = P.Manifest()
        for e in man.entries:
            if e["asset_id"].startswith("user-sound-"):
                self.assertEqual(e["commercial_usage_status"], "owner-supplied-verification-pending")
                self.assertFalse(man.usable(e))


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


if __name__ == "__main__":
    unittest.main()
