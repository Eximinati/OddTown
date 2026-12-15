from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zlib

from bounce.core import joblock, segcache


HOLD = """
import time
from pathlib import Path
import sys
from bounce.core import joblock

joblock.JobLock.heartbeat_interval = 3600
with joblock.JobLock(Path(sys.argv[1]), 'render story') as project:
    with joblock.JobLock(Path(sys.argv[2]), 'render on GPU') as gpu:
        project._write(dict(project._info, heartbeat=1, started_at=time.time() - 7200))
        print(gpu.child_token(), flush=True)
        time.sleep(60)
"""

CONTEND = """
import sys
from bounce.core.joblock import JobLock, LockBusy

try:
    with JobLock(sys.argv[1], 'contender'):
        print('acquired')
except LockBusy as exc:
    sys.exit(str(exc))
"""

ACCEPT = """
import os
import sys
from bounce.core.joblock import accepts_child, GPU_TOKEN

print(accepts_child(sys.argv[1], os.environ[GPU_TOKEN]))
"""


def png_chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


def png_bytes():
    header = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    return (segcache.PNG + png_chunk(b"IHDR", header) + png_chunk(b"IDAT", zlib.compress(b"\x00" * 4))
            + segcache.IEND)


class JobLockTests(unittest.TestCase):
    def child(self, code, *args, **kwargs):
        return subprocess.run([sys.executable, "-B", "-c", code, *map(str, args)], capture_output=True, text=True,
                              timeout=10, **kwargs)

    def test_two_processes_exclude_and_kill_releases_both_scopes(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / ".job.lock"
            gpu = Path(tmp) / ".gpu.lock"
            with subprocess.Popen([sys.executable, "-B", "-u", "-c", HOLD, str(project), str(gpu)],
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as holder:
                try:
                    token = holder.stdout.readline().strip()
                    self.assertTrue(token, holder.stderr.read() if not token else "")
                    for path, command in ((project, "render story"), (gpu, "render on GPU")):
                        with self.subTest(path=path):
                            result = self.child(CONTEND, path)
                            self.assertNotEqual(result.returncode, 0)
                            self.assertIn(f"PID {holder.pid} running {command} for", result.stderr)
                    self.assertGreaterEqual(joblock.status(project)["age"], 7200)
                    self.assertEqual(joblock.status(project)["heartbeat"], 1)
                    env = dict(os.environ, **{joblock.GPU_TOKEN: token})
                    self.assertEqual(self.child(ACCEPT, gpu, env=env).stdout.strip(), "False")
                finally:
                    holder.kill()
                    holder.wait(timeout=10)
            self.assertEqual(self.child(ACCEPT, gpu, env=env).stdout.strip(), "False")
            for path in (project, gpu):
                self.assertEqual(self.child(CONTEND, path).stdout.strip(), "acquired")

    def test_only_direct_child_with_live_lease_and_matching_token_is_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            gpu = Path(tmp) / ".gpu.lock"
            with joblock.JobLock(gpu, "test GPU") as holder:
                token = holder.child_token()
                for value, expected in ((token, "True"), ("forged", "False")):
                    env = dict(os.environ, **{joblock.GPU_TOKEN: value})
                    child = self.child(ACCEPT, gpu, env=env)
                    self.assertEqual(child.stdout.strip(), expected, child.stderr)
            self.assertEqual(self.child(ACCEPT, gpu, env=dict(os.environ, **{joblock.GPU_TOKEN: token})).stdout.strip(),
                             "False")

    def test_metadata_alone_is_not_a_lock_and_exception_releases(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / ".job.lock"
            path.write_text(json.dumps(dict(pid=os.getpid(), started_at=1, heartbeat=1)), encoding="utf8")
            self.assertEqual(joblock.status(path)["state"], "free")
            with self.assertRaisesRegex(ValueError, "test interruption"):
                with joblock.JobLock(path, "test"):
                    raise ValueError("test interruption")
            self.assertEqual(self.child(CONTEND, path).stdout.strip(), "acquired")

    @unittest.skipUnless(os.name == "nt", "Windows job-object cleanup")
    def test_killing_supervisor_stops_managed_child(self):
        supervisor_code = ("import sys; from bounce.core.joblock import run_child; "
                           "run_child([sys.executable, '-B', '-u', '-c', "
                           "'import os, time; time.sleep(0.2); print(os.getpid()); time.sleep(60)'])")
        with subprocess.Popen([sys.executable, "-B", "-c", supervisor_code], stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True) as supervisor:
            try:
                child_pid = int(supervisor.stdout.readline())
                self.assertIsNotNone(joblock._process_start(child_pid))
            finally:
                supervisor.kill()
                supervisor.wait(timeout=10)
            deadline = time.monotonic() + 5
            while joblock._process_start(child_pid) and time.monotonic() < deadline:
                time.sleep(0.02)
            self.assertIsNone(joblock._process_start(child_pid))


class SegmentCacheTests(unittest.TestCase):
    def test_bake_settings_manifest_and_frames_invalidate_independently(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            clip = root / "clip"
            seg = clip / "segs/0"
            frame = seg / "frames/0001.png"
            frame.parent.mkdir(parents=True)
            frame.write_bytes(png_bytes())
            baked = b'{"actors":{"hero":"legacy"},"frames":[{}]}'
            (seg / "bake.json").write_bytes(baked)
            manifest = root / "assets/manifest.json"
            manifest.parent.mkdir()
            asset = dict(asset_id="roblox-bundled-avatars", version=1)
            manifest.write_text(json.dumps({"assets": [asset]}), encoding="utf8")
            opts = dict(res="1x1", frames=[1, 1], samples=8)
            source = segcache.SegmentInputs(root)
            original = source.snapshot(baked, opts)
            segcache.save_segment(seg, original, opts)
            self.assertIsNone(segcache.segment_reason(seg, original, opts))

            revised_opts = dict(opts, samples=12)
            self.assertEqual(segcache.segment_reason(seg, source.snapshot(baked, revised_opts), revised_opts),
                             "settings.samples")
            changed_bake = source.snapshot(baked + b"\n", opts)
            self.assertEqual(segcache.explain(clip, 0, changed_bake), ["bake.json"])
            (seg / "bake.json").write_bytes(baked + b"\n")
            self.assertEqual(segcache.segment_reason(seg, original, opts), "bake.json on disk is missing or changed")
            (seg / "bake.json").write_bytes(baked)

            manifest.write_text(json.dumps({"assets": [dict(asset, version=2)]}), encoding="utf8")
            changed_manifest = segcache.SegmentInputs(root).snapshot(baked, opts)
            self.assertEqual(segcache.segment_reason(seg, changed_manifest, opts), "manifest:roblox-bundled-avatars")
            frame.write_bytes(png_bytes()[:-12])
            self.assertEqual(segcache.segment_reason(seg, original, opts), "missing, extra or invalid PNG frames")
            frame.unlink()
            self.assertEqual(segcache.segment_reason(seg, original, opts), "missing, extra or invalid PNG frames")
            (seg / "cache_key.json").write_text("{", encoding="utf8")
            self.assertEqual(segcache.segment_reason(seg, original, opts), "missing or invalid cache record")

    def test_post_keys_only_invalidate_downstream_steps(self):
        inputs = dict(sources=["segment"], grade="none", captions="words", audio="music 1", encode="ffmpeg")
        original = segcache.post_keys(**inputs)
        for setting, affected in (("audio", {"audio-mix", "encode"}),
                                  ("captions", {"captions", "video", "encode"}),
                                  ("grade", {"grade", "captions", "video", "encode"}),
                                  ("sources", {"grade", "captions", "video", "encode"})):
            revised = segcache.post_keys(**dict(inputs, **{setting: "changed"}))
            self.assertEqual({key for key in original if original[key] != revised[key]}, affected)

    def test_music_only_refreshes_mix_and_mux_without_rewriting_joined_frames(self):
        from bounce.tools import story_render

        with tempfile.TemporaryDirectory() as tmp:
            clip = Path(tmp)
            seg = clip / "segs/0"
            source = seg / "frames/0001.png"
            source.parent.mkdir(parents=True)
            source.write_bytes(png_bytes())
            (clip / "audio").mkdir()
            music = clip / "audio/music.wav"
            music.write_bytes(b"first music")
            (clip / "timings.json").write_text('{"duration":1,"words":[],"times":[]}', encoding="utf8")
            segment = SimpleNamespace(index=0, key="baked", reason=None, baked=b'{"frames":[{}],"fps":24}',
                                      opts={"res": "1x1"})
            story = SimpleNamespace(FPS=24, SEGMENTS=[("part", 0, 1, "baseplate", None)],
                                    frames_of=lambda start, end: (start, end))
            args = SimpleNamespace(ambience=False, music_db="21", grade="none", list_changes=False)
            calls = []

            def fake_child(cmd, **kwargs):
                if cmd[0] == "ffmpeg":
                    calls.append("mux")
                    Path(cmd[-1]).write_bytes(b"movie")
                else:
                    calls.append("mix")
                    for name in ("mix.wav", "final_audio.wav"):
                        (clip / "audio" / name).write_bytes(b"audio")
                return subprocess.CompletedProcess(cmd, 0)

            with (patch.object(story_render.joblock, "run_child", side_effect=fake_child),
                  patch.object(story_render.post, "captions") as caption,
                  patch.object(story_render.shutil, "which", return_value=None),
                  patch.object(story_render.post, "sheet", side_effect=lambda *a, **kw:
                               (clip / "sheet_01.jpg").write_bytes(b"sheet")),
                  patch.object(story_render.post, "encode", side_effect=lambda folder, output, fps:
                               Path(output).write_bytes(b"video")) as video, redirect_stdout(io.StringIO())):
                story_render.post_process(clip, story, [segment], args)
                calls.clear()
                joined = clip / "frames/0001.png"
                stamp = joined.stat().st_mtime_ns
                story_render.post_process(clip, story, [segment], args)
                self.assertEqual(calls, [])
                music.write_bytes(b"replacement music")
                story_render.post_process(clip, story, [segment], args)
                self.assertEqual(calls, ["mix", "mux"])
                self.assertEqual(joined.stat().st_mtime_ns, stamp)
                caption.assert_called_once()
                video.assert_called_once()
