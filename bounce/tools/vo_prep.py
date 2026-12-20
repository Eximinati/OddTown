"""Prepare an external voiceover: tighten pauses, force-align every word, and report how the length fits the format.

    python bounce/tools/vo_prep.py <clip_dir> <script.txt> [target_seconds] [max_pause=0.35]
                                   [--format standard_short] [--allow-speed 1.05] [--strict]

Reads <clip_dir>/audio/vo_raw.(mp3|wav). Writes <clip_dir>/audio/vo.wav (48 kHz mono) and
<clip_dir>/timings.json = {"words": [...], "times": [[start, end], ...]}.

The approved narration keeps its own pace: the tempo is never changed unless --allow-speed names a ceiling (OT-AUD-04).
A narration that does not fit the format (production/formats/lengths.json) is reported with the seconds and words to
cut or add (OT-AUD-08); --strict makes that an error.
"""
import argparse
import json
import os
import subprocess
import sys
import wave

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "audio_tools"))
sys.path.insert(0, os.path.join(ROOT, "bounce", "core"))
import narrate as N  # noqa: E402
import whisper_times  # noqa: E402  (this folder)
import formats  # noqa: E402


ap = argparse.ArgumentParser()
ap.add_argument("clip")
ap.add_argument("script")
ap.add_argument("target", nargs="?", type=float, default=None)
ap.add_argument("max_pause", nargs="?", type=float, default=0.35)
ap.add_argument("--target", dest="target_opt", type=float, default=None)
ap.add_argument("--max-pause", dest="max_pause_opt", type=float, default=None)
ap.add_argument("--format", default=None)
ap.add_argument("--allow-speed", type=float, default=None, help="largest tempo change allowed (e.g. 1.05); off by default")
ap.add_argument("--strict", action="store_true", help="exit with an error when the narration does not fit the format")
args = ap.parse_args()
clip, script = args.clip, args.script
maxp = args.max_pause_opt if args.max_pause_opt is not None else args.max_pause
want = args.target_opt if args.target_opt is not None else args.target   # 0 is refused, not replaced
errors, warnings = formats.validate(args.format, want, args.allow_speed)
if errors:
    sys.exit("format: " + "; ".join(errors))
for w in warnings:
    print("format warning: " + w)
fmt = formats.get(args.format, want)
target = fmt["target_s"]
A = os.path.join(clip, "audio")
raw = [os.path.join(A, f) for f in os.listdir(A) if f.startswith("vo_raw")][0]
SR = N.SR


def read(path, sr):
    tmp = os.path.join(A, "_tmp.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-ar", str(sr), "-ac", "1", tmp], check=True)
    f = wave.open(tmp)
    a = np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32) / 32768
    f.close()
    return a


def write(path, a, sr):
    w = wave.open(path, "w")
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()


a = read(raw, SR)
a = N.tidy(a, SR, maxp)
d0 = len(a) / SR
speed = formats.speed_for(d0, target, args.allow_speed)
tight = os.path.join(A, "_tight.wav")
write(tight, a, SR)
out48 = os.path.join(A, "vo.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tight, "-filter:a", "atempo=%.4f" % speed, "-ar", "48000",
                "-ac", "1", out48], check=True)
a = read(out48, SR)
dur = len(a) / SR
toks = open(script, encoding="utf8").read().split()
heard = whisper_times.times(out48, toks, dur)          # None when Whisper is missing or heard something else
miss = 0
if heard:
    T = heard
else:
    align = N.aligner()
    T = N.fill(align(a, toks), toks, dur)
TAIL = 1.0                                                    # quiet after the last word, so the ending can land
write(os.path.join(A, "vo.wav"), np.concatenate([a, np.zeros(int(TAIL * SR), np.float32)]), SR)
json.dump(dict(words=toks, times=[[round(s, 3), round(e, 3)] for s, e in T], duration=round(dur + TAIL, 3)),
          open(os.path.join(clip, "timings.json"), "w"), indent=0)
if not heard:
    miss = sum(1 for x in align(a, toks) if x is None)
    if miss > max(3, 0.2 * len(toks)):
        sys.exit("only %d of %d script words were found in the narration: it does not match this script" % (len(toks) - miss, len(toks)))
print("timings: %s" % ("Whisper (at least 80% of the script words heard)" if heard else "built-in aligner"))
print("raw %.1fs  tidy %.1fs  speed %.3f  final %.1fs  words %d%s" % (
    len(read(raw, SR)) / SR, d0, speed, dur + TAIL, len(toks), "" if heard else "  unaligned %d" % miss))
problem = formats.fit(dur + TAIL, fmt)
if problem:
    print("LENGTH: %s (narration was not sped up)" % problem)
    if args.strict:
        sys.exit("narration does not fit the %s format" % fmt["label"])
else:
    print("LENGTH: fits %s (%d-%d s)" % (fmt["label"], fmt["min_s"], fmt["max_s"]))
