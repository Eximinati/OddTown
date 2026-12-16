"""Classic avatars store a face as a bare NAME; the gate must check the picture it loads. And every voice provider has a row."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bounce" / "core"))
import provenance  # noqa: E402


class Names(unittest.TestCase):
    def test_face_name_is_checked_as_its_picture(self):
        bake = {"set": "school_hallway", "actors": {}, "frames": [{"actors": {"a": {"face": "happy"}}}]}
        rep = provenance.preflight(ROOT / "bounce" / "clips" / "aura_test", [json.dumps(bake)], provenance.COMMERCIAL,
                                   need_audio=False)
        self.assertNotIn("has no entry", str(vars(rep)))

    def test_every_voice_provider_has_a_manifest_row(self):
        man = provenance.Manifest()
        for row in provenance.VOICE_PROVIDERS.values():
            self.assertIn(row, man.by_id)


if __name__ == "__main__":
    unittest.main()
