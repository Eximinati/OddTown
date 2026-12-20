"""Three.js render profiles (Phase 3A): what each quality level draws, fixed for a whole render.

    resolve(name, overrides=None) -> dict    the profile with any per-effect switch applied (bloom, grade, dof)
    PROFILES                                  fast | balanced | high, plus "preview" = the exact Phase 2 picture (no post
                                              effects), kept as the regression baseline
    FINAL_PROFILES                            the profiles a commercial final may use

The resolved profile is decided once in Python, written into the scene file and part of the segment cache key. The player
never changes quality while recording: no adaptive resolution, no frame-time based switching (a test checks the player).
Each expensive effect can be switched off on its own (`--threejs-effects bloom=off,dof=on`), so its cost and look can be
measured separately; a switched-off effect that the story's look asks for is listed as missing, never dropped silently.

Bloom and the colour grade follow the Blender look of the set and lighting preset (sets.LOOKS + lighting_presets look_mix:
bloom strength, threshold and size; saturation, contrast and lift in display space). Depth of field follows Blender's
automatic f-stop table (blender_render.auto_fstop). Glow, motes and the glyph burst are story effects, not quality: they are
always drawn.
"""
import copy
import json

PROFILES = {
    # Phase 2's "preview" drawing path (no post effects): the regression baseline. Since Phase 3A it also draws the glow,
    # motes and glyph burst a bake asks for, so frames with those effects differ from Phase 2's.
    "preview": dict(msaa=True, shadow=2048, bloom=False, grade=False, dof=False, bloom_res=0.5, dof_taps=0),
    # Fast: drafts and timing checks. No antialiasing, small shadows, the cheap grade only.
    "fast": dict(msaa=False, shadow=1024, bloom=False, grade=True, dof=False, bloom_res=0.5, dof_taps=0),
    # Balanced: the default for Three.js previews. The Blender look (bloom + grade) at half-resolution bloom.
    "balanced": dict(msaa=True, shadow=2048, bloom=True, grade=True, dof=False, bloom_res=0.5, dof_taps=0),
    # High: finals. Full-resolution bloom, larger shadow map and depth of field.
    "high": dict(msaa=True, shadow=4096, bloom=True, grade=True, dof=True, bloom_res=1.0, dof_taps=48),
}
DEFAULT = "balanced"
FINAL_PROFILES = ("balanced", "high")
SWITCHES = ("bloom", "grade", "dof")


class ProfileError(ValueError):
    pass


def parse_overrides(text):
    """'bloom=off,dof=on' -> {'bloom': False, 'dof': True}. Unknown names or values are an error, never ignored."""
    out = {}
    for part in [p.strip() for p in str(text or "").split(",") if p.strip()]:
        name, _, value = part.partition("=")
        name, value = name.strip().lower(), value.strip().lower()
        if name not in SWITCHES or value not in ("on", "off"):
            raise ProfileError("--threejs-effects takes %s each =on or =off (got %r)" % ("/".join(SWITCHES), part))
        out[name] = value == "on"
    return out


def resolve(name=None, overrides=None):
    name = name or DEFAULT
    if name not in PROFILES:
        raise ProfileError("three.js quality must be one of %s (got %r)" % (", ".join(sorted(PROFILES)), name))
    p = copy.deepcopy(PROFILES[name])
    for k, v in (overrides or {}).items():
        if k not in SWITCHES:
            raise ProfileError("unknown effect switch %r" % k)
        p[k] = bool(v)
    if p["dof"] and not p["dof_taps"]:
        p["dof_taps"] = 32
    p["name"] = name
    p["overrides"] = dict(sorted((overrides or {}).items()))
    return p


def key(profile):
    """Stable text for cache keys."""
    return json.dumps(profile, sort_keys=True, separators=(",", ":"))
