"""Video length formats (production/formats/lengths.json): the single source for every length rule (OT-ARC-01).

    import formats
    f = formats.get("standard_short")          # {"label", "min_s", "max_s", "target_s", "aspect", "words": (lo, hi)}
    f = formats.get("custom", target=75)        # explicit duration: +/- 10 %
    formats.fit(58.0, f)                        # -> None, or "over by 3.0 s (about 8 words to cut)"
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PATH = os.path.join(ROOT, "production", "formats", "lengths.json")


def load():
    with open(PATH, encoding="utf8") as f:
        return json.load(f)


def names():
    return sorted(load()["formats"]) + ["custom"]


def get(name=None, target=None):
    data = load()
    name = name or data["default"]
    wps = float(data["words_per_second"])
    if name == "custom":
        if not target:
            raise ValueError("--format custom needs --target <seconds>")
        f = {"label": "Custom", "min_s": round(target * 0.9, 1), "max_s": round(target * 1.1, 1), "target_s": float(target),
             "aspect": "9:16" if target <= 90 else "16:9"}
    elif name in data["formats"]:
        f = dict(data["formats"][name])
        if target:                                    # an explicit target inside a named format
            f["target_s"] = float(target)
    else:
        raise ValueError("unknown format %r (known: %s)" % (name, ", ".join(names())))
    f["name"] = name
    f["words"] = (int(f["min_s"] * wps), int(f["max_s"] * wps))
    f["words_per_second"] = wps
    return f


def fit(seconds, f):
    """None when the narration length fits the format, else a sentence the user can act on."""
    wps = f.get("words_per_second", 3.0)
    if seconds > f["max_s"]:
        over = seconds - f["max_s"]
        return "over the %s maximum (%d s) by %.1f s: cut about %d words" % (f["label"], f["max_s"], over, round(over * wps))
    if seconds < f["min_s"]:
        short = f["min_s"] - seconds
        return "under the %s minimum (%d s) by %.1f s: about %d words of story are missing" % (
            f["label"], f["min_s"], short, round(short * wps))
    return None


def speed_for(raw_seconds, target, allow_speed=None):
    """Tempo for the narration: 1.0 (unchanged) unless the user allowed a faster read with a ceiling such as 1.05; then
    just enough to reach target and never above that ceiling (OT-AUD-04)."""
    if not allow_speed or not target:
        return 1.0
    return round(min(float(allow_speed), max(1.0, raw_seconds / float(target))), 4)
