"""Does the wall clock agree with the narration?  python bounce/tools/clock_audit.py <clip>   (exit 1 on a mismatch)

Reads plan.json (the `clock` / `time_reset` fx of every beat) and timings.json (when each word is spoken).
For every narrated clock time ("three oh seven", "three oh eight") it checks that the clock shows that time at some moment
while the phrase is being spoken (a rewind that starts right after the word is fine), and reports a disagreement. Statements that are not about the clock right now ("what happens at
three oh eight", "I have never seen three oh eight") are not mismatches; list them in plan.json under "clock_waivers":
    "clock_waivers": [{"word": 126, "reason": "hypothetical: Kai asks about a time the clock never reaches"}]
(`word` = global index of the "oh"). A waiver without a reason is rejected. Pure Python: no Blender.
"""
import json
import os
import re
import sys

NUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
       "eleven": 11, "twelve": 12}


def _norm(w):
    return re.sub(r"[^a-z]", "", w.lower())


def beat_starts(plan):
    out, n = [], 0
    for b in plan["beats"]:
        out.append(n)
        n += len([w for w in b["text"].split() if w.strip()])
    return out, n


def _at(v, beat_t0, word_times, beat_w0):
    """plan 'at' (seconds from beat start, or "wN" / "wN+0.2") -> absolute seconds."""
    if isinstance(v, (int, float)):
        return beat_t0 + float(v)
    m = re.fullmatch(r"w(\d+)([+-][\d.]+)?", str(v))
    if not m:
        raise ValueError("cannot read time %r" % (v,))
    return word_times[beat_w0 + int(m.group(1))][0] + float(m.group(2) or 0)


DEFAULT = (1, 50)           # the clock prop's pose when a beat sets nothing (blender/school_props.py: hands at -54/62 degrees)


def _hm(txt):
    h, m = txt.split(":")[:2]
    return int(h) % 12 or 12, int(m)


def clock_events(plan, timings):
    """-> sorted [(t_start, t_end, from or None, to)] over the whole story (absolute seconds)."""
    starts, _ = beat_starts(plan)
    wt = timings["times"]
    ev = []
    for b, w0 in zip(plan["beats"], starts):
        t0 = wt[w0][0]
        first = next((e for e in b.get("fx", []) if e.get("kind") in ("clock", "time_reset") and ("to" in e or "from" in e)), None)
        # every beat is drawn in a fresh Blender scene and the first clock effect puts the hands on its `from` (or `to`) from frame 1
        start = _hm(first.get("from") or first["to"]) if first else DEFAULT
        ev.append((t0, t0, None, start, 0))
        for e in b.get("fx", []):
            if e.get("kind") not in ("clock", "time_reset") or not ("to" in e or "from" in e):
                continue
            t = _at(e.get("at", 0), t0, wt, w0)
            dur = float(e.get("dur", 0.9 if e["kind"] == "time_reset" else 0.6)) if "from" in e else 0.0
            ev.append((t, t + dur, _hm(e["from"]) if "from" in e else None, _hm(e["to"]), 1))
    return [e[:4] for e in sorted(ev, key=lambda x: (x[0], x[4]))]


def clock_at(events, t):
    """Time shown at t: the `to` of the last event that has finished (a rewind still running shows its `from`);
    None before the first event."""
    shown = None
    for t0, t1, fr, to in events:
        if t1 <= t:
            shown = to
        elif t0 <= t and fr is not None:
            shown = fr
    return shown


def shown_between(events, ta, tb):
    """Every time the clock shows at some moment of [ta, tb]."""
    out = {clock_at(events, ta)}
    for t0, t1, fr, to in events:
        if ta < t1 <= tb:
            out.add(to)
    out.discard(None)
    return out


def narrated_times(words):
    """-> [(index of 'oh', index of minute word, (h, m))] for 'three oh seven'-style phrases."""
    out = []
    for i in range(1, len(words) - 1):
        if _norm(words[i]) == "oh" and _norm(words[i - 1]) in NUM and _norm(words[i + 1]) in NUM and NUM[_norm(words[i + 1])] < 10:
            out.append((i, i + 1, (NUM[_norm(words[i - 1])], NUM[_norm(words[i + 1])])))
    return out


def audit(plan, timings):
    """-> list of problem strings (empty = the clock matches the narration everywhere it is stated)."""
    waivers = {}
    for w in plan.get("clock_waivers", []):
        if not str(w.get("reason", "")).strip():
            return ["clock_waivers entry for word %s has no reason" % w.get("word")]
        waivers[int(w["word"])] = w["reason"]
    ev = clock_events(plan, timings)
    problems = []
    for oh, mi, hm in narrated_times(timings["words"]):
        if oh in waivers:
            continue
        ta, tb = timings["times"][oh - 1][0], timings["times"][mi][1]      # while the phrase is spoken
        shown = shown_between(ev, ta, tb)
        if hm not in shown:
            problems.append("%.1fs: narration says %d:%02d but the clock shows %s while it is said (words %d-%d: %s)" % (
                ta, hm[0], hm[1], ", ".join("%d:%02d" % s for s in sorted(shown)) or "nothing set yet", oh - 1, mi,
                " ".join(timings["words"][oh - 1:mi + 1])))
    used = {oh for oh, _, _ in narrated_times(timings["words"])}
    for w in waivers:
        if w not in used:
            problems.append("clock_waivers names word %d, which is not a narrated clock time" % w)
    return problems


def main(clip):
    plan = json.load(open(os.path.join(clip, "plan.json"), encoding="utf-8"))
    timings = json.load(open(os.path.join(clip, "timings.json"), encoding="utf-8"))
    problems = audit(plan, timings)
    for p in problems:
        print("CLOCK:", p)
    n = len(narrated_times(timings["words"]))
    print("clock audit: %d narrated time(s), %d problem(s)" % (n, len(problems)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
