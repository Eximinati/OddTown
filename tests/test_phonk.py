"""Sound: main beats are a few, strong ones; a missing mood or effect is a problem, never a stand-in."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "bounce" / "tools"), str(ROOT / "tools"), str(ROOT / "audio_tools")]
import beats  # noqa: E402
import post  # noqa: E402
import sounds  # noqa: E402


class Sound(unittest.TestCase):
    def test_punch_starts_on_the_beat_and_fades(self):
        kicks = [dict(kind="beat", t=1.0, peak=1.0)]
        self.assertEqual(post._punch(kicks, 0.9)[0], 0.0)
        self.assertAlmostEqual(post._punch(kicks, 1.0)[0], 0.09)
        self.assertEqual(post._punch(kicks, 1.4), (0.0, 0.0))

    def test_main_beats_are_the_loud_bar_positions_only(self):
        x = np.zeros(beats.SR * 16, np.float32)
        click = np.sin(np.arange(400) / 4).astype(np.float32)
        for k in range(32):                                        # 120 bpm: loud every 4th, medium every 2nd, small between
            i = k * beats.SR // 2
            x[i:i + 400] += click * (1.0 if k % 4 == 0 else 0.6 if k % 2 == 0 else 0.2)
        bpm, _, main = beats.main_beats(x)
        self.assertAlmostEqual(bpm, 120, delta=2)
        self.assertLessEqual(len(main), 17)
        for t, _ in main:
            self.assertLess(min(t % 1.0, 1.0 - t % 1.0), 0.08)     # never on a small beat

    def test_missing_mood_and_effect_are_problems(self):
        with tempfile.TemporaryDirectory() as d:
            clip = Path(d)
            (clip / "plan.json").write_text(json.dumps(dict(music="suspense", beats=[dict(text="a b", sfx=[["kazoo", "w0"]])])))
            (clip / "timings.json").write_text(json.dumps(dict(times=[[0, 1], [1, 2]], duration=2)))
            empty = clip / "manifest.json"                         # its own empty library: songs added to the real one don't matter
            empty.write_text(json.dumps(dict(assets=[])))
            with mock.patch.object(sounds, "MANIFEST", empty):
                sections, punches, problems, _ = sounds.timeline(clip)
        self.assertEqual((sections, punches), ([], []))
        self.assertIn("kazoo", " ".join(problems))
        self.assertIn("suspense", " ".join(problems))


if __name__ == "__main__":
    unittest.main()
