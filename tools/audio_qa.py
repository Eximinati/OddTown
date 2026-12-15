"""Audio QA for story clips (Phase 1B). ffmpeg only; no extra packages. Measures, does not judge by ear.

    python tools/audio_qa.py <audio-or-video file> [--json out.json]

Reports integrated loudness (LUFS), loudness range, true peak (dBTP), sample peak, clipped-sample fraction, long silences
(> 0.8 s below -50 dB) and the duration. PASS/WARN/FAIL against the engine's target (-14 LUFS +/-1.5, true peak <= -1 dBTP).
A person still has to LISTEN: numbers cannot hear a mispronounced name or an awkward pause.
"""
import argparse
import json
import re
import subprocess
import sys


def _run(args):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats"] + args, capture_output=True, text=True)
    return r.stderr


def measure(path):
    out = {}
    s = _run(["-i", path, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"])
    tail = s[s.rfind("Summary:"):] if "Summary:" in s else ""
    for key, pat in (("lufs", r"I:\s+(-?[\d.]+) LUFS"), ("lra", r"LRA:\s+(-?[\d.]+) LU"),
                     ("true_peak_db", r"Peak:\s+(-?[\d.]+) dBFS")):
        m = re.search(pat, tail)
        out[key] = float(m.group(1)) if m else None
    a = _run(["-i", path, "-vn", "-af", "astats=metadata=0:measure_perchannel=none:measure_overall=Peak_level+Number_of_samples+Flat_factor+Peak_count",
              "-f", "null", "-"])
    ov = a[a.rfind("Overall"):] if "Overall" in a else ""
    m = re.search(r"Peak level dB:\s+(-?[\d.inf]+)", ov)
    out["sample_peak_db"] = float(m.group(1)) if m and m.group(1) not in ("-inf", "inf") else None
    m = re.search(r"Peak count:\s+([\d.]+)", ov)
    n = re.search(r"Number of samples:\s+(\d+)", ov)
    out["clipped_fraction"] = (float(m.group(1)) / float(n.group(1))) if (m and n and float(n.group(1)) > 0) else None
    sil = _run(["-i", path, "-vn", "-af", "silencedetect=noise=-50dB:d=0.8", "-f", "null", "-"])
    out["long_silences"] = [[float(x), float(y)] for x, y in re.findall(r"silence_start: (-?[\d.]+)[\s\S]*?silence_end: (-?[\d.]+)", sil)]
    d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", sil)
    out["duration"] = int(d.group(1)) * 3600 + int(d.group(2)) * 60 + float(d.group(3)) if d else None
    return out


def verdict(m):
    notes, level = [], "PASS"
    def bad(msg, lvl):
        nonlocal level
        notes.append(msg)
        level = "FAIL" if lvl == "FAIL" or level == "FAIL" else "WARN"
    if m["lufs"] is None:
        bad("loudness could not be measured", "FAIL")
    elif abs(m["lufs"] + 14) > 1.5:
        bad("integrated loudness %.1f LUFS is outside -14 +/- 1.5" % m["lufs"], "WARN")
    if m["true_peak_db"] is not None and m["true_peak_db"] > -1.0:
        bad("true peak %.1f dBTP is above -1" % m["true_peak_db"], "FAIL")
    if m["clipped_fraction"] and m["clipped_fraction"] > 1e-4:
        bad("%.3f %% of samples are at the peak (clipping?)" % (100 * m["clipped_fraction"]), "FAIL")
    for a, b in m["long_silences"]:
        if b - a > 1.5:
            bad("silence of %.1f s at %.1f s" % (b - a, a), "WARN")
    return level, notes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--json")
    a = ap.parse_args()
    m = measure(a.path)
    level, notes = verdict(m)
    m["verdict"], m["notes"] = level, notes
    print(json.dumps(m, indent=1))
    if a.json:
        json.dump(m, open(a.json, "w"), indent=1)
    sys.exit(0 if level != "FAIL" else 2)


if __name__ == "__main__":
    main()
