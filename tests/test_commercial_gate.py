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

    def test_roblox_origin_avatars_are_blocked(self):
        for who in ("red", "mia", "classic_blue"):
            self.assertIn("Roblox-origin", P.check_actor(self.man, who))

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
                f = next((ROOT / p).glob("*.png"))
            self.assertIsNone(P.check_path(self.man, f), p)

    def test_bundled_roblox_avatar_files_are_blocked(self):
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
        self.assertIn("blocked-plan-terms-unrecorded", P.check_voice(self.man, self.clip_with_voice("elevenlabs")))

    def test_a_cleared_provider_passes_and_a_tampered_file_does_not(self):
        man = copy.deepcopy(self.man)
        man.by_id["voice-provider-kokoro"].update(commercial_usage_status="cleared-apache-2.0", file_hash="sha256:" + "0" * 64)
        self.assertIsNone(P.check_voice(man, self.clip_with_voice("kokoro")))
        self.assertIn("changed after", P.check_voice(man, self.clip_with_voice("kokoro", tamper=True)))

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
        bake = {"set": "classroom", "actors": {"a": "red"}}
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
        man.by_id["voice-provider-kokoro"].update(commercial_usage_status="cleared-apache-2.0", file_hash="sha256:" + "0" * 64)
        rep = P.preflight(self.clip_with_voice("kokoro"), [self.BAKE], P.COMMERCIAL, man=man)
        self.assertTrue(rep.ok, rep.text())
        rep.enforce()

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
