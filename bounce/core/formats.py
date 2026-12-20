"""Video length formats (production/formats/lengths.json): the single source for every length rule (OT-ARC-01).

    import formats
    f = formats.get("standard_short")          # {"label", "min_s", "max_s", "target_s", "aspect", "words": (lo, hi)}
    f = formats.get("custom", target=75)        # explicit duration: +/- 10 %
    formats.fit(58.0, f)                        # -> None, or "over by 3.0 s (about 8 words to cut)"
"""
import json
import math
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PATH = os.path.join(ROOT, "production", "formats", "lengths.json")


def load():
    with open(PATH, encoding="utf8") as f:
        return json.load(f)


def names():
    return sorted(load()["formats"]) + ["custom"]


def _bad_target(target):
    """Why an explicit duration is unusable (zero, negative, NaN, infinite, not a number), or None when it is fine."""
    try:
        t = float(target)
    except (TypeError, ValueError):
        return "--target must be a number of seconds, not %r" % (target,)
    if not math.isfinite(t):
        return "--target must be a finite number of seconds (got %r)" % (target,)
    if t <= 0:
        return "--target must be more than 0 seconds (got %g)" % t
    return None


def get(name=None, target=None):
    if target is not None and _bad_target(target):
        raise ValueError(_bad_target(target))      # never silently fall back to the format's own target
    data = load()
    name = name or data["default"]
    wps = float(data["words_per_second"])
    if name == "custom":
        if target is None:
            raise ValueError("--format custom needs --target <seconds>")
        f = {"label": "Custom", "min_s": round(target * 0.9, 1), "max_s": round(target * 1.1, 1), "target_s": float(target),
             "aspect": "9:16" if target <= 90 else "16:9"}
    elif name in data["formats"]:
        f = dict(data["formats"][name])
        if target is not None:                        # an explicit target inside a named format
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


MAX_ALLOW_SPEED = 1.25        # the old automatic cap; an explicit --allow-speed may not go past it


def validate(name=None, target=None, allow_speed=None):
    """-> (errors, warnings) for a format choice. Errors stop the command; warnings are printed and the work goes on."""
    errors, warnings = [], []
    if name is not None and name not in names():
        errors.append("unknown format %r (known: %s)" % (name, ", ".join(names())))
        return errors, warnings
    if target is not None:
        why = _bad_target(target)
        if why:
            errors.append(why)
        target = None if why else float(target)
    if name == "custom" and target is None and not errors:
        errors.append("--format custom needs --target <seconds>")
    if allow_speed is not None:
        try:
            allow_speed = float(allow_speed)
        except (TypeError, ValueError):
            errors.append("--allow-speed must be a number such as 1.05, not %r" % (allow_speed,))
            allow_speed = None
    if allow_speed is not None and not 1.0 <= allow_speed <= MAX_ALLOW_SPEED:
        errors.append("--allow-speed must be between 1.0 (no change) and %.2f (got %g); a slower read is a new recording, "
                      "not a tempo change" % (MAX_ALLOW_SPEED, allow_speed))
    if not errors and target and name not in (None, "custom"):
        f = get(name)
        if not f["min_s"] <= target <= f["max_s"]:
            warnings.append("--target %g s is outside %s (%d-%d s): use --format custom --target %g, or another format"
                            % (target, f["label"], f["min_s"], f["max_s"], target))
    elif not errors and target and name is None:
        f = get()
        if not f["min_s"] <= target <= f["max_s"]:
            warnings.append("--target %g s is outside the default %s (%d-%d s); pass --format" % (
                target, f["label"], f["min_s"], f["max_s"]))
    return errors, warnings


SAVED_IN = ("project.json", "plan.json")


def saved(clip):
    """(format, target_s) stored with a video (project.json first, then plan.json), or (None, None)."""
    for fname in SAVED_IN:
        path = os.path.join(str(clip), fname)
        if os.path.isfile(path):
            try:
                with open(path, encoding="utf8") as fh:
                    data = json.load(fh)
            except (OSError, ValueError):
                continue
            if isinstance(data, dict) and isinstance(data.get("format"), str) and data["format"]:
                t = data.get("target_s")
                ok = isinstance(t, (int, float)) and not isinstance(t, bool) and _bad_target(t) is None
                return data["format"], (float(t) if ok else None)
    return None, None


def save(clip, name, target=None):
    """Store the chosen format (and an explicit target) in project.json, or plan.json when the video has no project
    record, so later commands reuse it. -> the file written, or None when the video has neither file yet."""
    for fname in SAVED_IN:
        path = os.path.join(str(clip), fname)
        if os.path.isfile(path):
            with open(path, encoding="utf8") as fh:
                data = json.load(fh)
            data["format"] = name
            if target is not None:
                why = _bad_target(target)
                if why:
                    raise ValueError(why)
                data["target_s"] = float(target)
            else:
                data.pop("target_s", None)
            with open(path, "w", encoding="utf8") as fh:
                json.dump(data, fh, indent=2)
                fh.write("\n")
            return path
    return None


def aspect_warning(clip, name):
    """An actionable warning when a format's usual aspect differs from the plan's. The plan's own "aspect" always wins
    (camera framing is staged for it), so nothing is changed automatically."""
    if not name:
        return None
    f = get(name, 60 if name == "custom" else None)
    plan_path = os.path.join(str(clip), "plan.json")
    aspect = "9:16"
    explicit = False
    if os.path.isfile(plan_path):
        try:
            with open(plan_path, encoding="utf8") as fh:
                p = json.load(fh)
            explicit = bool(p.get("aspect"))
            aspect = p.get("aspect") or "9:16"
        except (OSError, ValueError, AttributeError):
            pass
    if name == "custom" or aspect == f["aspect"]:
        return None
    if explicit:
        return ("%s is normally %s; this plan sets \"aspect\": \"%s\", which is kept" % (f["label"], f["aspect"], aspect))
    return ("%s is normally %s but this plan has no \"aspect\" (so %s): add \"aspect\": \"%s\" to plan.json before staging, "
            "or choose a Shorts format" % (f["label"], f["aspect"], aspect, f["aspect"]))
