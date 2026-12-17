"""The publishing check looks at the music this render will play (not the last render's), and credits come from the video."""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(ROOT / "bounce" / "tools"), str(ROOT / "audio_tools")]
import sounds  # noqa: E402
from bounce.core import credits, provenance, videos  # noqa: E402


class Base(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        self.clip = self.root / "clip"
        (self.clip / "audio").mkdir(parents=True)
        (self.root / "assets" / "music").mkdir(parents=True)
        rows = [self.track("free.mp3", "happy", "cleared-cc0"), self.track("unknown.mp3", "suspense", "unverified-preview-only"),
                self.track("phonk_noVxce8ajD4.mp3", "sigma", "cleared-cc0")]
        manifest = self.root / "assets" / "manifest.json"
        manifest.write_text(json.dumps(dict(assets=rows)))
        for p in (mock.patch.object(sounds, "MANIFEST", manifest), mock.patch.object(sounds, "ROOT", self.root)):
            p.start()
            self.addCleanup(p.stop)
        self.man = provenance.Manifest()
        self.man.root, self.man.entries = self.root, rows
        self.man.by_hash = lambda h: [r for r in rows if r["file_hash"] == "sha256:" + h]

    def track(self, name, mood, status):
        f = self.root / "assets" / "music" / name
        f.write_bytes(name.encode())
        return dict(asset_id="music-" + name, category="music", moods=[mood], local_path="assets/music/" + name,
                    file_hash="sha256:" + hashlib.sha256(name.encode()).hexdigest(), commercial_usage_status=status)

    def plan(self, music=None, avatar="s02:kai", set_name="classroom"):
        p = dict(cast={"a": avatar}, beats=[dict(text="hi", set=set_name)])
        if music:
            p["music"] = music
        (self.clip / "plan.json").write_text(json.dumps(p))

    def last_render_used(self, name):
        (self.clip / "audio" / "beats.json").write_text(json.dumps(dict(sections=[dict(file="assets/music/" + name)])))


class Gate(Base):
    def test_an_unlicensed_file_swapped_in_after_a_clean_preview_is_refused(self):
        self.plan()
        self.last_render_used("free.mp3")
        (self.clip / "audio" / "music.mp3").write_bytes(b"a chart hit")
        self.assertIn("music.mp3 is not recorded as cleared", provenance.check_music(self.man, self.clip))

    def test_a_mood_changed_after_a_clean_preview_is_checked_as_it_is_now(self):
        self.plan(music="suspense")
        self.last_render_used("free.mp3")
        self.assertIn("unknown.mp3 is not recorded as cleared", provenance.check_music(self.man, self.clip))

    def test_a_first_render_that_was_never_previewed_is_checked_too(self):
        self.plan(music="suspense")
        self.assertIn("unknown.mp3", provenance.check_music(self.man, self.clip))

    def test_cleared_music_passes(self):
        self.plan(music="happy")
        self.last_render_used("unknown.mp3")
        self.assertIsNone(provenance.check_music(self.man, self.clip))


class Credits(Base):
    def test_our_own_look_with_free_music_needs_nothing(self):
        self.plan(music="happy")
        self.assertEqual(credits.text_for(self.clip), "")

    def test_phonk_gets_the_artists_exact_words(self):
        self.plan(music="sigma")
        self.assertEqual(credits.text_for(self.clip),
                         "Phonk Powerful | Ascend by Alex-Productions\nhttps://youtu.be/noVxce8ajD4\nMusic promoted by http://onsound.eu/\n")

    def test_an_old_roblox_character_gets_the_roblox_line(self):
        self.plan(avatar="red")
        self.assertIn("from Roblox", credits.text_for(self.clip))

    def test_an_old_roblox_place_gets_it_too(self):
        self.plan(set_name="school_front")
        self.assertIn("from Roblox", credits.text_for(self.clip))

    def test_our_cast_with_a_background_crowd_still_credits_roblox(self):
        (self.clip / "plan.json").write_text(json.dumps(dict(cast={"a": "s02:kai"},
            beats=[dict(text="hi", set="classroom", followers=[dict(leader="a", n=5)])])))
        self.assertIn("from Roblox", credits.text_for(self.clip))

    def test_the_render_says_who_was_really_on_screen(self):
        self.plan()
        seg = self.clip / "segs" / "0"
        seg.mkdir(parents=True)
        (seg / "bake.json").write_text(json.dumps(dict(set="classroom", actors={"a": "s02:kai", "x1": "zoe"})))
        self.assertIn("from Roblox", credits.text_for(self.clip))
        (seg / "bake.json").write_text(json.dumps(dict(set="classroom", actors={"a": "s02:kai"})))
        self.assertEqual(credits.text_for(self.clip), "")

    def test_the_text_file_is_written_next_to_the_video(self):
        self.plan(music="sigma")
        dest = self.root / "clip - final.mp4"
        videos._credits(self.clip, dest)
        self.assertIn("Alex-Productions", (self.root / "clip - final - paste in description.txt").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
