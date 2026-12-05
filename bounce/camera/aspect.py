"""Frame shape of a project: 9:16 portrait (Shorts, default) or 16:9 landscape (long-form).

plan.json may say  "aspect": "16:9"  at its top level. plan_story.load() calls apply(); that sets the frame width/height ratio that
the shot planner (shots.py), the cinematography checks (cine.py) and the composition checker (shot_check.py) use. The renderer needs
nothing: its camera already uses a fixed vertical field of view (sensor_fit VERTICAL), so only --res changes (RESOLUTIONS below).
"""
import sys

ASPECTS = {"9:16": 9 / 16.0, "16:9": 16 / 9.0}
RESOLUTIONS = {                      # profile -> {aspect: "WxH"}   (final is unqualified on the Intel HD 4600 in both shapes)
    "draft": {"9:16": "360x640", "16:9": "640x360"},
    "preview": {"9:16": "540x960", "16:9": "960x540"},
    "final": {"9:16": "1080x1920", "16:9": "1920x1080"},
}
DEFAULT = "9:16"


def ratio(name):
    if name not in ASPECTS:
        raise ValueError("aspect must be one of %s, not %r" % (", ".join(ASPECTS), name))
    return ASPECTS[name]


def apply(name=None):
    """Sets ASPECT in every camera module that is loaded (and records the name). Returns the width/height ratio."""
    name = name or DEFAULT
    r = ratio(name)
    for mod in ("shots", "cine", "shot_check"):
        m = sys.modules.get(mod)
        if m is not None and hasattr(m, "ASPECT"):
            m.ASPECT = r
    sys.modules[__name__].CURRENT = name
    return r


def resolution(profile, name=None):
    return RESOLUTIONS[profile][name or getattr(sys.modules[__name__], "CURRENT", DEFAULT)]


CURRENT = DEFAULT
