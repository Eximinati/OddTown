"""Face-only timing preview: transitions, blinks, gaze, speech and a silent listener, dialogue handoff, 24 fps.

    python tools/face_transition_preview.py            -> renders/phase_1a/expressions/transitions_dialogue.mp4
"""
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "bounce", "core"))
import face_state as FS  # noqa: E402

FPS, SECONDS, SIZE = 24, 9.0, 480
SCRIPT = {   # face keys, gaze keys, speech windows (that actor's own lines), accents
    "kai": ([(0, "happy"), (1.2, "excited"), (3.6, "curious"), (5.2, "scared@1"), (7.4, "relieved")],
            [(0, "center"), (0.6, "left"), (4.4, "up"), (6.8, "left")], [(1.3, 3.4), (5.4, 6.6)], []),
    "nora": ([(0, "neutral"), (2.2, "curious"), (3.8, "suspicious"), (5.8, "worried"), (7.6, "happy@0.5")],
             [(0, "center"), (0.9, "right"), (4.8, "up"), (6.2, "right")], [(3.9, 5.1), (7.7, 8.6)], [(6.0, "sweat")]),
}


def main():
    actors = {}
    for cid, (faces, gazes, speech, accents) in SCRIPT.items():
        rec = FS.load_record(cid)
        actors[cid] = (rec, FS.states(rec, faces, gazes, speech, SECONDS, FPS, 0.0, accents))
    out = os.path.join(ROOT, "renders", "phase_1a", "expressions", "transitions_dialogue.mp4")
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(int(SECONDS * FPS)):
            frame = Image.new("RGB", (SIZE * 2, SIZE + 40), "#22242a")
            d = ImageDraw.Draw(frame)
            for n, (cid, (rec, seq)) in enumerate(actors.items()):
                face = Image.open(FS.compose(rec, *seq[i])).convert("RGBA").resize((SIZE, SIZE), Image.LANCZOS)
                skin = Image.new("RGBA", (SIZE, SIZE), rec["skin"]["color"])
                skin.alpha_composite(face)
                frame.paste(skin.convert("RGB"), (n * SIZE, 40))
                talking = any(a <= i / FPS < b for a, b in SCRIPT[cid][2])
                d.text((n * SIZE + 12, 14), "%s  %s%s" % (cid, "|".join(str(v) for v in seq[i][:3]),
                                                       "   SPEAKING" if talking else ""), fill="white")
            frame.save(os.path.join(tmp, "%04d.png" % i))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i",
                        os.path.join(tmp, "%04d.png"), "-pix_fmt", "yuv420p", out], check=True)
    print("wrote", out)


if __name__ == "__main__":
    main()
