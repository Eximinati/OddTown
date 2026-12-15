"""The one list of studio-made character styles. A cast entry "s05:<id>" in plan.json means: the identity record
assets/style05/cast/<id>.json, built by that style's Blender builder. Anything else is a legacy upstream avatar.

Cast ids are unique across styles (tests/test_styles.py), so face pictures can share one cache folder.
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# prefix -> (style id, Blender module with import_cast(cast_id, name, face_path))
STYLES = {
    "s01": ("style_01", "style01_blocky"),
    "s02": ("style_02", "style02_cast"),
    "s03": ("style_03", "style03_fantasy"),
    "s04": ("style_04", "style04_robot"),
    "s05": ("style_05", "style05_voxel"),
    "s06": ("style_06", "style06_faceless"),
    "s07": ("style_07", "style07_spirit"),
    "s08": ("style_08", "murim_cast"),           # a story cast that mixes art styles; not a look to pick
}
_AVATAR = re.compile(r"^(s\d\d):([a-z0-9_]+)$")


def parse(avatar):
    """"s05:pip" -> ("s05", "pip"); None for a legacy avatar or a prefix nobody registered."""
    m = _AVATAR.match(str(avatar))
    return (m.group(1), m.group(2)) if m and m.group(1) in STYLES else None


def style_of(avatar):
    p = parse(avatar)
    return STYLES[p[0]][0] if p else None


def cast_dir(prefix, root=ROOT):
    return os.path.join(str(root), "assets", "style" + prefix[1:], "cast")


def record_path(avatar, root=ROOT):
    prefix, cid = parse(avatar)
    return os.path.join(cast_dir(prefix, root), cid + ".json")


def find_record(cast_id, root=ROOT):
    """Bare id -> path of its identity record in whichever style has it, or None."""
    for prefix in STYLES:
        path = os.path.join(cast_dir(prefix, root), cast_id + ".json")
        if os.path.isfile(path):
            return path
    return None


def all_avatars(root=ROOT):
    """Every registered cast member as "sNN:id", sorted."""
    got = []
    for prefix in STYLES:
        d = cast_dir(prefix, root)
        if os.path.isdir(d):
            got += ["%s:%s" % (prefix, f[:-5]) for f in os.listdir(d) if f.endswith(".json")]
    return sorted(got)
