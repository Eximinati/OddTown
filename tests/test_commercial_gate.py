"""Commercial-production gate: every way an uncleared asset could reach a commercial render must be stopped."""
import copy
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "bounce" / "core")]
import provenance as P  # noqa: E402


def sha(b):
    return hashlib.sha256(b).hexdigest()


class Base(unittest.TestCase):
    def setUp(self):
        self.man = P.Manifest()
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        (self.tmp / "audio").mkdir()

    def clip_with_voice(self, provider, tamper=False):
        raw = self.tmp / "audio" / "vo_raw.wav"
        raw.write_bytes(b"RIFFfakevoice")
        side = {"provider": provider, "voice": "x", "sha256": sha(b"RIFFfakevoice")}
        if tamper:
            raw.write_bytes(b"RIFFother")
        (self.tmp / "audio" / "voice_provenance.json").write_text(json.dumps(side))
        return self.tmp


class Actors(Base):
    def test_style02_originals_are_cleared(self):
        for who in ("s02:kai", "s02:nora", "s02:vance"):
            self.assertIsNone(P.check_actor(self.man, who), who)

    def test_bundled_roblox_avatars_are_refused_commercially(self):
        # Phase 0 owner policy (2026-12-20): Roblox is inspiration only; legacy Roblox-origin avatars are diagnostic-only.
        # This replaces the 2026-12-16 "allowed with credit" test and matches blender_render.py (OT-CHR-10, OT-ENV-01).
        for who in ("red", "mia"):
            self.assertIn("Roblox-origin", P.check_actor(self.man, who))

    def test_roblox_avatars_outside_the_bundle_are_blocked(self):
        self.assertIn("Roblox-origin", P.check_actor(self.man, "someone_downloaded_later"))

    def test_unknown_style02_character_is_blocked(self):
        self.assertIn("no Style 02 identity record", P.check_actor(self.man, "s02:nobody"))

    def test_character_with_an_uncleared_dependency_is_blocked(self):
        man = copy.deepcopy(self.man)
        man.by_id["hair-s02-kai-layered"]["commercial_usage_status"] = "restricted-roblox-terms"
        self.assertIn("hair-s02-kai-layered", P.check_actor(man, "s02:kai"))

    def test_character_depending_on_an_id_missing_from_the_manifest_is_blocked(self):
        man = copy.deepcopy(self.man)
        del man.by_id["outfit-s02-kai-hoodie"]
        self.assertIn("not in the manifest", P.check_actor(man, "s02:kai"))


class Files(Base):
    def rel(self, p):
        return ROOT / p

    def test_style02_textures_and_faces_are_cleared(self):
        for p in ("assets/style02/wardrobe/kai-torso--basecolor--1024.png", "assets/style02/posters/poster_science.png",
                  "assets/style02/face_cache/kai"):
            f = ROOT / p
            if p.endswith("kai"):
                f = next((ROOT / p).glob("*.png"), None)
                if f is None:
                    continue   # face pictures are drawn on each computer, not shipped
            self.assertIsNone(P.check_path(self.man, f), p)

    def test_bundled_roblox_avatar_files_are_refused_commercially(self):
        # Phase 0 owner policy (2026-12-20): legacy Roblox-origin files are diagnostic-only (was: allowed with credit).
        f = next((ROOT / "assets" / "avatars_classic").rglob("*.png"), None)
        if f is None:
            self.skipTest("no bundled avatar on this machine")
        self.assertIn("restricted-roblox-terms", P.check_path(self.man, f))

    def test_a_file_with_no_manifest_entry_is_blocked(self):
        d = ROOT / "assets" / "textures"
        probe = d / "_gate_probe.png"
        probe.write_bytes(b"x")
        try:
            self.assertIn("no entry", P.check_path(self.man, ROOT / "assets/stray/new.png"))
        finally:
            probe.unlink()

    def test_system_and_personal_files_are_blocked(self):
        self.assertIn("outside the project", P.check_path(self.man, "C:/Windows/Fonts/arialbd.ttf"))
        self.assertIn("outside the project", P.check_path(self.man, Path.home() / ".cache" / "kokoro" / "voices.bin"))

    def test_pending_download_entries_do_not_clear_anything(self):
        man = copy.deepcopy(self.man)
        man.entries.append({"asset_id": "p", "local_path": "assets/props/quaternius_scifi/*", "commercial_usage_status": "cleared-cc0",
                            "file_hash": "pending-download"})
        self.assertIn("no verified file hash", P.check_path(man, ROOT / "assets/props/quaternius_scifi/x.glb"))

    def test_a_changed_file_fails_its_pinned_hash(self):
        f = self.tmp / "m.bin"
        f.write_bytes(b"one")
        man = copy.deepcopy(self.man)
        man.root = self.tmp
        man.entries.append({"asset_id": "pin", "local_path": "m.bin", "commercial_usage_status": "cleared-cc0",
                            "file_hash": "sha256:" + sha(b"one")})
        self.assertIsNone(P.check_path(man, f))
        f.write_bytes(b"two")
        self.assertIn("changed since it was cleared", P.check_path(man, f))

    def test_fonts(self):
        cands = [("C:/Windows/Fonts/arialbd.ttf", None), (str(ROOT / "assets/fonts/Fredoka-var.ttf"), (700, 100))]
        self.assertEqual(len(P.font_paths(cands, P.DIAGNOSTIC)), 2)
        self.assertEqual([Path(c[0]).name for c in P.font_paths(cands, P.COMMERCIAL)], ["Fredoka-var.ttf"])
        with self.assertRaises(RuntimeError):
            P.font_paths(cands[:1], P.COMMERCIAL)


class Voice(Base):
    def test_edge_is_blocked_for_commercial_use(self):
        self.assertIn("blocked-unverified-rights", P.check_voice(self.man, self.clip_with_voice("edge")))

    def test_kokoro_stays_blocked_until_its_review_is_recorded(self):
        self.assertIn("candidate-pending-review", P.check_voice(self.man, self.clip_with_voice("kokoro")))

    def test_elevenlabs_needs_a_recorded_plan(self):
        # Phase 0 review policy: ElevenLabs, Google AI Studio and Fish Audio imports need recorded usage evidence.
        self.assertIn("needs usage evidence", P.check_voice(self.man, self.clip_with_voice("elevenlabs")))

    def test_a_cleared_provider_passes_and_a_tampered_file_does_not(self):
        man = copy.deepcopy(self.man)
        man.by_id["voice-provider-kokoro"].update(commercial_usage_status="cleared-apache-2.0", file_hash="sha256:" + "0" * 64,
                                                  voice_files={"kokoro-v1.0.onnx": "aa", "voices-v1.0.bin": "bb"})
        clip = self.clip_with_voice("kokoro")
        side = json.loads((clip / "audio" / "voice_provenance.json").read_text())
        side["voice_files"] = {"kokoro-v1.0.onnx": "aa", "voices-v1.0.bin": "bb"}
        (clip / "audio" / "voice_provenance.json").write_text(json.dumps(side))
        self.assertIsNone(P.check_voice(man, clip))
        self.assertIn("changed after", P.check_voice(man, self.clip_with_voice("kokoro", tamper=True)))

    def test_a_cleared_local_model_without_pinned_hashes_fails_closed(self):
        """Flipping the status to cleared must not silently drop the model/voice-pack binding."""
        man = copy.deepcopy(self.man)
        man.by_id["voice-provider-kokoro"].update(commercial_usage_status="cleared-apache-2.0", file_hash="sha256:" + "0" * 64)
        self.assertIn("pins no model", P.check_voice(man, self.clip_with_voice("kokoro")))

    def test_missing_provenance_or_voice_is_blocked(self):
        self.assertIn("no narration", P.check_voice(self.man, self.tmp))
        (self.tmp / "audio" / "vo_raw.wav").write_bytes(b"x")
        self.assertIn("no voice_provenance.json", P.check_voice(self.man, self.tmp))

    def test_make_voice_records_the_provider_that_really_made_it(self):
        """The first choice can fail and fall back silently: the sidecar must name the one that produced the bytes."""
        sys.path.insert(0, str(ROOT))
        sys.path.insert(0, str(ROOT / "audio_tools"))
        import make_voice
        raw = self.tmp / "audio" / "vo_raw.mp3"
        raw.write_bytes(b"abc" * 1000)
        make_voice._write_provenance(str(self.tmp / "audio"), str(raw), "edge", "v", True)
        rec = json.loads((self.tmp / "audio" / "voice_provenance.json").read_text())
        self.assertEqual((rec["provider"], rec["fell_back_from_first_choice"], rec["sha256"]), ("edge", True, sha(b"abc" * 1000)))

    def test_music_must_be_recorded(self):
        (self.tmp / "audio" / "music.wav").write_bytes(b"song")
        self.assertIn("not recorded as cleared", P.check_music(self.man, self.tmp))
        man = copy.deepcopy(self.man)
        man.entries.append({"asset_id": "song", "commercial_usage_status": "cleared-cc0", "file_hash": "sha256:" + sha(b"song")})
        self.assertIsNone(P.check_music(man, self.tmp))


class Modes(Base):
    BAKE = {"set": "classroom", "actors": {"kai": "s02:kai"}}

    def test_diagnostic_never_blocks_and_commercial_does(self):
        bake = {"set": "classroom", "actors": {"a": "someone_downloaded_later"}}
        P.preflight(self.clip_with_voice("edge"), [bake], P.DIAGNOSTIC).enforce()
        with self.assertRaises(RuntimeError) as cm:
            P.preflight(self.tmp, [bake], P.COMMERCIAL).enforce()
        self.assertIn("Roblox-origin", str(cm.exception))
        self.assertIn("voice", str(cm.exception))

    def test_unknown_set_is_blocked(self):
        rep = P.preflight(self.tmp, [{"set": "maze", "actors": {}}], P.COMMERCIAL, need_audio=False)
        self.assertIn("set", rep.text())

    def test_a_fully_cleared_clip_passes(self):
        man = copy.deepcopy(self.man)
        man.by_id["voice-provider-kokoro"].update(commercial_usage_status="cleared-apache-2.0", file_hash="sha256:" + "0" * 64,
                                                  local_model=False)       # (the real entry pins hashes; this test is about the rest)
        rep = P.preflight(self.clip_with_voice("kokoro"), [self.BAKE], P.COMMERCIAL, man=man)
        self.assertTrue(rep.ok, rep.text())
        rep.enforce()

    def test_a_design_under_review_is_refused_when_used_and_ignored_when_not(self):
        bake = {"set": "school_courtyard", "actors": {"a": "s01:bram"}}
        text = P.preflight(self.tmp, [bake], P.COMMERCIAL, need_audio=False).text()
        self.assertIn("actor s01:bram", text)
        self.assertIn("school_courtyard", text)
        self.assertNotIn("bram", P.preflight(self.tmp, [self.BAKE], P.COMMERCIAL, need_audio=False).text())

    def test_bad_mode_value_is_an_error_not_a_silent_default(self):
        import os
        old = os.environ.get("ODDTOWN_MODE")
        os.environ["ODDTOWN_MODE"] = "commerical"
        try:
            with self.assertRaises(ValueError):
                P.mode_from_env()
        finally:
            os.environ.pop("ODDTOWN_MODE") if old is None else os.environ.__setitem__("ODDTOWN_MODE", old)

    def test_mode_is_part_of_the_segment_cache_key(self):
        src = (ROOT / "bounce" / "run.py").read_text(encoding="utf8")
        self.assertIn('mode=os.environ.get("ODDTOWN_MODE"', src)
        post = (ROOT / "bounce" / "tools" / "story_render.py").read_text(encoding="utf8")
        self.assertIn("post_code, getattr(args, \"mode\"", post)

    def test_enforced_in_every_stage(self):
        render = (ROOT / "bounce" / "render" / "blender_render.py").read_text(encoding="utf8")
        self.assertIn("provenance.check_blender(bpy, MODE)", render)
        self.assertIn("legacy Roblox-origin asset", render)
        sr = (ROOT / "bounce" / "tools" / "story_render.py").read_text(encoding="utf8")
        self.assertLess(sr.index("report.enforce()"), sr.index("render_segments(clip, selected"))


class CodexReviewRegressions(Base):
    """Each test is a hole found by the independent Codex review (2026-12-04) and now closed."""

    def fake(self, entries, lock=None):
        man = P.Manifest()
        man.root = self.tmp
        man.entries = entries
        man.by_id = {e["asset_id"]: e for e in entries}
        man.lock = lock or {}
        return man

    def test_a_specific_restriction_beats_a_broad_grant(self):
        (self.tmp / "art").mkdir()
        f = self.tmp / "art" / "a.png"
        f.write_bytes(b"x")
        broad = {"asset_id": "broad", "local_path": "art/*.png", "commercial_usage_status": "cleared-original", "file_hash": "procedural"}
        narrow = {"asset_id": "narrow", "local_path": "art/a.png", "commercial_usage_status": "restricted-third-party", "file_hash": "x"}
        man = self.fake([broad, narrow], {"art/a.png": sha(b"x")})
        self.assertIn("restricted-third-party", P.check_path(man, f))

    def test_files_under_a_wildcard_must_be_in_the_lock_with_the_same_bytes(self):
        (self.tmp / "art").mkdir()
        f = self.tmp / "art" / "a.png"
        f.write_bytes(b"x")
        entry = {"asset_id": "broad", "local_path": "art/*.png", "commercial_usage_status": "cleared-original", "file_hash": "procedural"}
        self.assertIn("not in assets/provenance_lock.json", P.check_path(self.fake([entry]), f))
        man = self.fake([entry], {"art/a.png": sha(b"x")})
        self.assertIsNone(P.check_path(man, f))
        f.write_bytes(b"third-party art")
        self.assertIn("changed since it was locked", P.check_path(man, f))

    def test_generated_at_render_time_files_are_exempt_from_the_lock(self):
        (self.tmp / "gen").mkdir()
        f = self.tmp / "gen" / "face.png"
        f.write_bytes(b"x")
        entry = {"asset_id": "g", "local_path": "x/none", "covers_unpinned": ["gen/*"], "commercial_usage_status": "cleared-original",
                 "file_hash": "procedural"}
        self.assertIsNone(P.check_path(self.fake([entry]), f))

    def test_a_stray_sound_in_the_sfx_folder_is_caught_even_if_unused(self):
        (self.tmp / "assets" / "sfx").mkdir(parents=True)
        (self.tmp / "assets" / "sfx" / "boom.wav").write_bytes(b"x")
        entry = {"asset_id": "sfx", "local_path": "assets/sfx/", "commercial_usage_status": "cleared-cc0", "file_hash": "bundled"}
        self.assertTrue(P.check_dirs(self.fake([entry]), ("assets/sfx",)))
        self.assertEqual(P.check_dirs(self.fake([entry], {"assets/sfx/boom.wav": sha(b"x")}), ("assets/sfx",)), [])

    def test_the_real_lock_covers_every_current_sfx_font_and_poster(self):
        self.assertEqual(P.check_dirs(self.man, ("assets/sfx", "assets/fonts", "assets/style02/posters", "assets/style02/wardrobe")), [])

    def test_a_role_that_changes_avatar_between_beats_is_checked_in_every_beat(self):
        bakes = [{"set": "classroom", "actors": {"hero": "someone_downloaded_later"}}, {"set": "classroom", "actors": {"hero": "s02:kai"}}]
        rep = P.preflight(self.tmp, bakes, P.COMMERCIAL, need_audio=False)
        self.assertIn("Roblox-origin", rep.text())

    def test_a_face_picture_on_a_later_frame_is_checked(self):
        bake = {"set": "classroom", "actors": {"k": "s02:kai"},
                "frames": [{"actors": {"k": {}}},
                           {"actors": {"k": {"face": str(self.tmp / "stolen.png")}}}]}
        rep = P.preflight(self.tmp, [bake], P.COMMERCIAL, need_audio=False)
        self.assertIn("stolen.png", rep.text())

    def test_roblox_model_props_are_blocked(self):
        bake = {"set": "classroom", "actors": {}, "props": [{"id": "10904552162", "kind": "model"}]}
        self.assertIn("model 10904552162", P.preflight(self.tmp, [bake], P.COMMERCIAL, need_audio=False).text())

    def test_character_record_fields_are_checked_not_only_its_dependency_list(self):
        man = copy.deepcopy(self.man)
        man.by_id["acc-s02-glasses"]["commercial_usage_status"] = "restricted-roblox-terms"
        rec = json.loads((ROOT / "assets/style02/cast/vance.json").read_text(encoding="utf-8"))
        ids = [a["asset_id"] for a in rec["accessories"]]
        if "acc-s02-glasses" not in ids:
            self.skipTest("vance does not wear the glasses record")
        self.assertIn("acc-s02-glasses", P.check_actor(man, "s02:vance"))

    def test_prepared_vo_wav_must_match_the_cleared_raw_file(self):
        man = copy.deepcopy(self.man)
        man.by_id["voice-provider-kokoro"].update(commercial_usage_status="cleared-apache-2.0", file_hash="sha256:" + "0" * 64,
                                                  local_model=False)
        clip = self.clip_with_voice("kokoro")
        (clip / "audio" / "vo.wav").write_bytes(b"an edge preview left over")
        self.assertIn("not the prepared version", P.check_voice(man, clip))
        (clip / "audio" / "vo_attest.json").write_text(json.dumps({"raw_sha256": sha(b"RIFFfakevoice"), "vo_sha256": sha(b"an edge preview left over")}))
        self.assertIsNone(P.check_voice(man, clip))

    def test_two_raw_narration_files_are_ambiguous(self):
        clip = self.clip_with_voice("edge")
        (clip / "audio" / "vo_raw.mp3").write_bytes(b"other")
        self.assertIn("ambiguous", P.check_voice(self.man, clip))

    def test_model_and_voice_pack_files_must_match_the_cleared_ones(self):
        man = copy.deepcopy(self.man)
        man.by_id["voice-provider-kokoro"].update(commercial_usage_status="cleared-apache-2.0", file_hash="sha256:" + "0" * 64,
                                                  voice_files={"kokoro-v1.0.onnx": "aa"})
        self.assertIn("not the ones cleared", P.check_voice(man, self.clip_with_voice("kokoro")))

    def test_failed_voice_run_keeps_the_old_narration(self):
        sys.path.insert(0, str(ROOT / "audio_tools"))
        import make_voice
        clip = self.clip_with_voice("edge")
        (clip / "script.txt").write_text("hello", encoding="utf-8")
        before = (clip / "audio" / "vo_raw.wav").read_bytes()
        old = dict(make_voice.PROVIDERS)
        make_voice.PROVIDERS.update({k: (lambda *a, **k: (_ for _ in ()).throw(RuntimeError("offline"))) for k in old})
        try:
            with self.assertRaises(SystemExit):
                make_voice.make(str(clip))
        finally:
            make_voice.PROVIDERS.update(old)
        self.assertEqual((clip / "audio" / "vo_raw.wav").read_bytes(), before)
        self.assertTrue((clip / "audio" / "voice_provenance.json").exists())

    def test_post_only_never_certifies_frames_drawn_in_another_mode(self):
        sys.path.insert(0, str(ROOT))                  # Phase 2 closeout: the check is now a function, tested by behaviour
        from bounce.tools import story_render
        drawn = dict(frames=[1, 114], mode="diagnostic")
        self.assertIsNone(story_render.post_reuse_refusal(drawn, dict(drawn)))
        self.assertRegex(story_render.post_reuse_refusal(drawn, dict(drawn, mode="commercial")), "diagnostic mode")

    def test_dry_run_does_not_write_subtitles_and_final_needs_authorization(self):
        src = (ROOT / "bounce/tools/story_render.py").read_text(encoding="utf8")
        self.assertIn('if not getattr(args, "list_changes", False)', src)
        out = subprocess.run([sys.executable, str(ROOT / "make_video.py"), "final", "blackboard_1b"], capture_output=True, text=True)
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("--authorize-1080p", out.stdout + out.stderr)

    def test_caption_font_cache_is_per_mode_and_segment_keys_know_the_blender_build_and_3d_fonts(self):
        self.assertIn("provenance.mode_from_env())", (ROOT / "bounce/tools/post.py").read_text(encoding="utf8"))
        self.assertIn("blender_build=", (ROOT / "bounce/run.py").read_text(encoding="utf8"))
        self.assertIn('"fonts"', (ROOT / "bounce/core/segcache.py").read_text(encoding="utf8"))



class CodexPass2Regressions(Base):
    def test_text_files_hash_the_same_with_windows_or_unix_line_endings(self):
        a, b = self.tmp / "a.md", self.tmp / "b.md"
        a.write_bytes(b"one\r\ntwo\r\n")
        b.write_bytes(b"one\ntwo\n")
        self.assertEqual(P.sha256_file(a), P.sha256_file(b))
        c, d = self.tmp / "c.wav", self.tmp / "d.wav"
        c.write_bytes(b"x\r\ny")
        d.write_bytes(b"x\ny")
        self.assertNotEqual(P.sha256_file(c), P.sha256_file(d))                    # binary files are exact

    def test_a_new_cast_record_cannot_borrow_cleared_component_ids(self):
        rec = ROOT / "assets" / "style02" / "cast" / "_probe.json"
        rec.write_text(json.dumps({"id": "probe", "dependencies": ["head-s02-h1"]}), encoding="utf-8")
        try:
            self.assertIn("identity record", P.check_actor(self.man, "s02:_probe"))
        finally:
            rec.unlink()

    def test_the_mixer_only_accepts_plain_sample_names(self):
        src = (ROOT / "audio_tools" / "mix.py").read_text(encoding="utf8")
        self.assertIn('re.fullmatch(r"[A-Za-z0-9_]+", str(name))', src)

    def test_voice_prep_and_the_gate_pick_the_narration_the_same_way(self):
        clip = self.clip_with_voice("edge")
        (clip / "audio" / "vo_raw-backup.wav").write_bytes(b"other")
        self.assertIn("ambiguous", P.check_voice(self.man, clip))

    def test_a_restricted_poster_is_caught_even_when_every_frame_is_cached(self):
        """Cached segments skip the Blender scan, so preflight (run every time) scans the Style 02 asset folders itself."""
        man = copy.deepcopy(self.man)
        man.entries.append({"asset_id": "poster-revoked", "local_path": "assets/style02/posters/poster_science.png",
                            "commercial_usage_status": "restricted-third-party", "file_hash": "x"})
        rep = P.preflight(self.tmp, [{"set": "classroom", "actors": {}}], P.COMMERCIAL, need_audio=False, man=man)
        self.assertIn("poster_science.png", rep.text())

    def test_models_check_the_geometry_file_and_normalise_the_mode(self):
        src = (ROOT / "blender" / "props.py").read_text(encoding="utf8")
        self.assertIn("provenance.mode_from_env()", src)
        self.assertIn('"model.npz"', src)


@unittest.skipUnless(Path("C:/Program Files/Blender Foundation/Blender 3.6/blender.exe").exists(), "Blender 3.6 not installed")
class InsideBlender(Base):
    """Real Blender: a texture loaded from outside the cleared set stops a commercial scene; a cleared one does not."""

    def run_blender(self, image, mode):
        script = self.tmp / "probe.py"
        script.write_text(
            "import sys, bpy\nsys.path.insert(0, %r)\nimport provenance\n"
            "bpy.data.images.load(%r)\n"
            "try:\n    bad = provenance.check_blender(bpy, %r)\n    print('RESULT ok', len(bad))\n"
            "except RuntimeError as e:\n    print('RESULT blocked')\n" % (str(ROOT / "bounce" / "core"), str(image), mode))
        out = subprocess.run(["C:/Program Files/Blender Foundation/Blender 3.6/blender.exe", "-b", "--python", str(script)],
                             capture_output=True, text=True, timeout=120).stdout
        return next(l for l in out.splitlines() if l.startswith("RESULT"))

    def test_scene_check(self):
        stray = self.tmp / "stray.png"
        shutil.copy(ROOT / "assets" / "style02" / "posters" / "poster_science.png", stray)
        self.assertEqual(self.run_blender(stray, "commercial"), "RESULT blocked")
        self.assertEqual(self.run_blender(stray, "diagnostic"), "RESULT ok 1")
        self.assertEqual(self.run_blender(ROOT / "assets/style02/posters/poster_science.png", "commercial"), "RESULT ok 0")


if __name__ == "__main__":
    unittest.main()
