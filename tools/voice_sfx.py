"""Little voice sounds for characters: "Ugh!", "Hmph.", "Hey!", "Aww". Made with the free voice that reads the narration.

plan.json:   "voice_sfx": {"voice_ugh": {"say": "Ugh!", "voice": "en-US-AnaNeural"}}
             and in a beat:  "sfx": [["voice_ugh", "w2", 0.9]]

    python tools/voice_sfx.py <clip folder>       makes every one that is not in Sounds/ yet (`make_video.py voice` runs this)

The sound lands in Sounds/<name>.wav. A sound the user put there themselves is never replaced. These voices are for
previews, like the free narrator: a video to be published needs them recorded or licensed (the final render says so).
"""
import asyncio
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def wanted(clip):
    try:
        with open(os.path.join(clip, "plan.json"), encoding="utf8") as f:
            v = json.load(f).get("voice_sfx") or {}
    except (OSError, ValueError, AttributeError):
        return {}
    return v if isinstance(v, dict) else {}


def _make(text, voice, out):
    import edge_tts
    with tempfile.TemporaryDirectory() as tmp:
        mp3 = os.path.join(tmp, "v.mp3")
        asyncio.run(asyncio.wait_for(edge_tts.Communicate(text, voice).save(mp3), 40))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp3, "-ac", "1", "-ar", "48000", "-af",
                        "silenceremove=start_periods=1:start_threshold=-42dB,loudnorm=I=-15:TP=-2", "-ar", "48000",
                        "-c:a", "pcm_s16le", out + ".part.wav"], check=True)
    os.replace(out + ".part.wav", out)


def build(clip, root=ROOT, make=_make):
    """-> lines to show the user. Never raises for a sound it could not make: the video still works without it."""
    out = []
    for name, spec in wanted(clip).items():
        if not re.fullmatch(r"voice_[A-Za-z0-9_]+", str(name)):
            out.append("voice sound %r skipped: the name must look like voice_ugh" % (name,))
            continue
        path = os.path.join(root, "Sounds", name + ".wav")
        if os.path.exists(path):
            continue
        spec = spec if isinstance(spec, dict) else {"say": spec}
        text = str(spec.get("say") or "").strip()
        if not text:
            out.append("voice sound %s skipped: it has no \"say\"" % name)
            continue
        os.makedirs(os.path.dirname(path), exist_ok=True)
        try:
            make(text, str(spec.get("voice") or "en-US-AnaNeural"), path)
        except Exception as e:  # noqa: BLE001  offline, no edge-tts, no ffmpeg
            out.append("voice sound %s could not be made (%s). Put your own recording at Sounds/%s.wav instead." % (name, e, name))
            continue
        out.append("voice sound %s made: %r" % (name, text))
    return out


if __name__ == "__main__":
    for line in build(os.path.abspath(sys.argv[1])):
        print(line)
