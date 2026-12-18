import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import novelist


class Runner(unittest.TestCase):
    def test_the_clip_goes_to_the_chosen_tool_as_one_argument(self):
        with mock.patch("shutil.which", return_value="/x/codex"):
            cmd = novelist.command("my_clip", "codex")
        self.assertEqual(cmd[:2], ["/x/codex", "exec"])
        self.assertIn("my_clip", cmd[-1])
        self.assertNotIn("\n", cmd[-1])

    def test_no_command_line_means_the_by_hand_way(self):
        with mock.patch("shutil.which", return_value=None):
            self.assertIsNone(novelist.command("my_clip", "codex"))
        self.assertIsNone(novelist.command("my_clip", None))


if __name__ == "__main__":
    unittest.main()
