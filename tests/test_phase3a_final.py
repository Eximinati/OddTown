"""Phase 3A: the commercial safeguards a Three.js final must pass (bounce/core/threejs_final.py). Pure Python."""
import hashlib
import json
import shutil
import struct
import sys
import tempfile
import unittest
import zlib
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bounce" / "core"))
sys.path.insert(0, str(ROOT))
import renderer_choice  # noqa: E402
import threejs_final  # noqa: E402


def png(path, w=4, h=4, shade=0):
    raw = b"".join(b"\x00" + bytes([shade, shade, shade]) * w for _ in range(h))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    Path(path).write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) +
                           chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


class Tmp(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp(prefix="_p3a_"))
        self.addCleanup(shutil.rmtree, self.d, True)


FIXTURE_RECORD = {"id": "fixture_lead", "version": "1.0.0", "style": "style_02_roblox_like",
                  "status": "production-candidate-unapproved", "dependencies": []}
APPROVAL = {"user_said": "yes, approve the fixture lead for production", "date": "2026-12-21"}


def fixture_root(base, **records):
    """An isolated project root holding only made-up Style 02 records, so no test depends on the real cast's status."""
    root = Path(base) / "root"
    (root / "assets" / "style02" / "cast").mkdir(parents=True, exist_ok=True)
    for cid, rec in records.items():
        (root / "assets" / "style02" / "cast" / ("%s.json" % cid)).write_text(json.dumps(dict(rec, id=cid)))
    return root


class Characters(Tmp):
    def test_unapproved_characters_block_and_approved_ones_pass(self):
        root = fixture_root(self.d, fixture_lead=FIXTURE_RECORD,
                            fixture_ok=dict(FIXTURE_RECORD, status="production-approved", approval=APPROVAL))
        (self.d / "project.json").write_text(json.dumps({"renderer": "threejs"}))
        (self.d / "plan.json").write_text(json.dumps({"cast": {"a": "s02:fixture_lead"}}))
        with mock.patch.object(threejs_final.provenance, "check_actor", return_value=None):
            probs = threejs_final.static_problems(self.d, root=root)
            self.assertTrue(any("production-candidate-unapproved" in p for p in probs), probs)
            with mock.patch.object(threejs_final.static_problems, "__defaults__", (root,)):
                with self.assertRaisesRegex(renderer_choice.RendererError, "(?s)finals stay blocked.*not approved"):
                    renderer_choice.backend(self.d, final=True)
            self.assertEqual(threejs_final.character_problems(["s02:fixture_ok"], man=object(), root=root), [])
        self.assertTrue(threejs_final.character_problems(["kai_classic"]))          # legacy avatars never

    def test_an_approved_status_without_the_owners_words_is_refused(self):
        root = fixture_root(self.d, bare=dict(FIXTURE_RECORD, status="production-approved"),
                            unsure=dict(FIXTURE_RECORD, status="production-approved",
                                        approval={"user_said": "maybe later", "date": "2026-12-21"}))
        with mock.patch.object(threejs_final.provenance, "check_actor", return_value=None):
            self.assertRegex(threejs_final.character_problems(["s02:bare"], man=object(), root=root)[0],
                             "no owner approval block")
            self.assertRegex(threejs_final.character_problems(["s02:unsure"], man=object(), root=root)[0],
                             "do not read as a yes")

    def test_every_approved_real_record_carries_the_owners_words(self):
        """Holds whether or not the owner has approved anyone yet: code never writes an approval by itself."""
        import commercial_gate
        for f in (ROOT / "assets").glob("style*/cast/*.json"):
            rec = json.loads(f.read_text(encoding="utf-8"))
            if rec.get("status") in threejs_final.APPROVED_CHARACTER_STATUSES:
                self.assertIsNone(commercial_gate.approval_block_problem(rec), f.name)


class SceneChecks(Tmp):
    def scene(self, **kw):
        s = dict(render=dict(name="high"), missing=[], textures=[], chalk=[],
                 set=dict(lighting="emotional_closeup", calibration=dict(pipeline="post", pipeline_match=True,
                                                                         model_match=True)))
        s.update(kw)
        return s

    def test_a_clean_final_scene_passes(self):
        self.assertEqual(threejs_final.scene_problems(self.scene()), [])

    def test_a_calibration_from_an_older_lighting_model_is_refused(self):
        s = self.scene(set=dict(lighting="night_interior", calibration=dict(pipeline="post", pipeline_match=True,
                                                                             model_match=False)))
        self.assertRegex(threejs_final.scene_problems(s)[0], "older three.js lighting model")

    def test_each_diagnostic_shortcut_is_refused(self):
        tf = threejs_final
        self.assertRegex(tf.scene_problems(self.scene(render=dict(name="fast")))[0], "not a final profile")
        self.assertRegex(tf.scene_problems(self.scene(render=dict(name="preview")))[0], "not a final profile")
        self.assertRegex(tf.scene_problems(self.scene(), allow_missing=True)[0], "diagnostic acceptance")
        self.assertRegex(tf.scene_problems(self.scene(missing=["held item chalk"]))[0], "missing feature: held item")
        self.assertRegex(tf.scene_problems(self.scene(set=dict(lighting="x", calibration=None)))[0], "no measured")
        self.assertRegex(tf.scene_problems(self.scene(set=dict(lighting="x", calibration=dict(
            pipeline="plain", pipeline_match=False))))[0], "calibrated on the 'plain'")


class Frames(Tmp):
    def seg(self, mode="commercial", **kw):
        seg = self.d / "segs" / "0"
        (seg / "frames").mkdir(parents=True)
        shas = {}
        for n in (1, 2, 3):
            png(seg / "frames" / ("%04d.png" % n), shade=n * 40)
            shas["%04d.png" % n] = hashlib.sha256((seg / "frames" / ("%04d.png" % n)).read_bytes()).hexdigest()
        rec = dict(renderer="threejs", production_mode=mode, allow_missing=False, missing=[], software=False, errors=[],
                   frame_sha256=shas)
        rec.update(kw)
        (seg / "render_record.json").write_text(json.dumps(rec))
        return seg

    def test_complete_frames_that_match_the_capture_pass(self):
        self.assertEqual(threejs_final.frame_problems(self.seg(), 1, 3, (4, 4)), [])

    def test_a_changed_missing_or_diagnostic_frame_set_fails(self):
        seg = self.seg()
        png(seg / "frames" / "0002.png", shade=7)
        (seg / "frames" / "0003.png").unlink()
        probs = threejs_final.frame_problems(seg, 1, 3, (4, 4))
        self.assertTrue(any("0002.png differs" in p for p in probs) and any("0003.png is missing" in p for p in probs))
        shutil.rmtree(self.d / "segs")
        probs = threejs_final.frame_problems(self.seg(mode="diagnostic", software=True, gpu="llvmpipe"), 1, 3, (4, 4))
        self.assertTrue(any("diagnostic" in p for p in probs) and any("software" in p for p in probs))

    def test_the_draw_records_every_frame_it_wrote(self):
        from bounce.tools import threejs_render
        rep = self.d / "capture.json"
        rep.write_text(json.dumps(dict(frames=[dict(n=1, sha256="a"), dict(n=2, sha256="b")], gl=dict(renderer="HD 4600"))))
        scene = dict(render=dict(name="high"), assets={}, missing=[], set={}, fps=24)
        rec_path = self.d / "render_record.json"
        threejs_render.write_record(rec_path, scene, rep, False, "540x960")
        rep.write_text(json.dumps(dict(frames=[dict(n=3, sha256="c")], gl=dict(renderer="HD 4600"))))
        rec = threejs_render.write_record(rec_path, scene, rep, False, "540x960")
        self.assertEqual(rec["frame_sha256"], {"0001.png": "a", "0002.png": "b", "0003.png": "c"})
        self.assertEqual((rec["resolution"], rec["renderer"], rec["software"]), ([540, 960], "threejs", False))
        rec = threejs_render.write_record(rec_path, dict(scene, render=dict(name="fast")), rep, False, "540x960")
        self.assertEqual(rec["frame_sha256"], {"0003.png": "c"})              # other settings: a new record


class Output(Tmp):
    INFO = dict(streams=[dict(codec_type="video", codec_name="h264", width=1080, height=1920, avg_frame_rate="24/1",
                              pix_fmt="yuv420p"), dict(codec_type="audio", codec_name="aac")], format=dict(duration="4.75"))

    def test_the_encoded_video_is_checked(self):
        (self.d / "out.mp4").write_bytes(b"x")
        (self.d / ".post-cache").mkdir()
        (self.d / ".post-cache" / "captions.json").write_text("{}")
        tf = threejs_final
        self.assertEqual(tf.output_problems(self.d, (1080, 1920), 24, 4.75, self.INFO), [])
        bad = json.loads(json.dumps(self.INFO))
        bad["streams"] = bad["streams"][:1]
        bad["streams"][0].update(width=540, avg_frame_rate="30/1")
        probs = tf.output_problems(self.d, (1080, 1920), 24, 6.0, bad)
        for words in ("540x1920", "30.000 fps", "0 audio streams", "lasts 4.75 s"):
            self.assertTrue(any(words in p for p in probs), (words, probs))

    def test_diagnostic_output_is_never_certified_and_a_certificate_follows_the_file(self):
        (self.d / "out.mp4").write_bytes(b"video")
        rec = threejs_final.certify(self.d, "diagnostic", dict(frames=[], output=[]))
        self.assertFalse(rec["certified"])
        self.assertFalse(threejs_final.certified(self.d))
        self.assertTrue(threejs_final.certify(self.d, "commercial", dict(frames=[], output=[]))["certified"])
        self.assertTrue(threejs_final.certified(self.d))
        (self.d / "out.mp4").write_bytes(b"another video")
        self.assertFalse(threejs_final.certified(self.d))
        self.assertFalse(threejs_final.certify(self.d, "commercial", dict(frames=["x"]))["certified"])
        self.assertFalse((self.d / threejs_final.CERTIFICATE).exists())


class Wiring(unittest.TestCase):
    def test_story_render_runs_every_check_and_stamps_without_a_certificate_as_unpublishable(self):
        src = (ROOT / "bounce" / "tools" / "story_render.py").read_text(encoding="utf-8")
        for words in ("threejs_before_drawing(segments, args)", "threejs_frame_checks(clip, story, segments)",
                      "threejs_certify(clip, story, segments, args)", 'report.problems += ["three.js certification'):
            self.assertIn(words, src)
        self.assertLess(src.index("threejs_before_drawing(segments, args)\n"), src.index("render_segments(clip, selected"))


if __name__ == "__main__":
    unittest.main()
