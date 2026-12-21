"""Phase 3B run 3 on the owner's PC: the job list and the free-RAM guard (no Blender, nothing drawn)."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import p3b_pc_run  # noqa: E402
import p3b_ramguard  # noqa: E402


class PcRun(unittest.TestCase):
    def test_jobs_redraw_only_what_changed(self):
        names = [n for n, _ in p3b_pc_run.jobs()]
        self.assertEqual(len(names), 16)
        for n in ("characters", "dialogue", "hug", "hands", "catch", "duo_clip", "env_lanternfall_moonlit"):
            self.assertIn(n, names)
        self.assertFalse([n for n in names if n.startswith("env_") and "lanternfall" not in n])
        for n, spec in p3b_pc_run.jobs():                 # only single stills are 1080x1350
            if spec.get("res") == "1080x1350":
                self.assertTrue(spec.get("only"))

    def test_guard_refuses_to_start_below_the_floor(self):
        with self.assertRaises(p3b_ramguard.LowMemory):
            p3b_ramguard.run([sys.executable, "-c", "pass"], 1e6)

    def test_guard_stops_a_running_job(self):
        vals = iter([8.0, 1.0])
        orig = p3b_ramguard.free_gb
        p3b_ramguard.free_gb = lambda: next(vals, 1.0)
        try:
            with self.assertRaises(p3b_ramguard.LowMemory):
                p3b_ramguard.run([sys.executable, "-c", "import time; time.sleep(20)"], 1.5, poll=0.2)
        finally:
            p3b_ramguard.free_gb = orig

    def test_guard_off_runs_through(self):
        code, out, _, _ = p3b_ramguard.run([sys.executable, "-c", "print('RENDERED')"], 0)
        self.assertEqual((code, out.strip()), (0, "RENDERED"))


if __name__ == "__main__":
    unittest.main()
