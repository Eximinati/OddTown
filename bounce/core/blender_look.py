"""The Blender render look of a set and lighting preset, read without Blender (Phase 3A, for the three.js renderer).

bounce/render/sets.py (LOOKS, SET_LOOK, look_for) and bounce/render/lighting_presets.py (PRESETS, look_mix) import bpy, so
their tables are parsed here, not imported, and evaluated with the same merge rules:

    look(set_name, bake_look=None, lighting=None) -> dict
        base look = SET_LOOK[set] or the set's setlib/<set>.json "look" or "day"/"night"   (sets.look_for)
        bake "look": a look name replaces the base, a dict updates it                       (sets.look_for)
        lighting preset: its look_mix keys replace the look's                              (blender_render.py LOOK)

Only literals, dict(...), PRESETS[...]/LOOKS[...] references and the preset helper _p(...) are understood. Anything else in
those tables is an error here (a test parses every preset and look), so the three.js grade never silently differs.
"""
import ast
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class LookError(ValueError):
    pass


def _eval(node, env):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, (ast.Tuple, ast.List)):
        return tuple(_eval(e, env) for e in node.elts)
    if isinstance(node, ast.Dict):
        return {_eval(k, env): _eval(v, env) for k, v in zip(node.keys, node.values)}
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_eval(node.operand, env)
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Mult, ast.Add, ast.Sub, ast.Div)):
        a, b = _eval(node.left, env), _eval(node.right, env)
        op = type(node.op)
        return a * b if op is ast.Mult else a + b if op is ast.Add else a - b if op is ast.Sub else a / b
    if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name):
        return env[node.value.id][_eval(node.slice, env)]
    if isinstance(node, ast.Name) and node.id in env:
        return env[node.id]
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        kw = {k.arg: _eval(k.value, env) for k in node.keywords}
        if node.func.id == "dict":
            base = dict(_eval(node.args[0], env)) if node.args else {}
            base.update(kw)
            return base
        if node.func.id == "_p":                         # lighting_presets._p
            d = dict(env["PRESETS"][_eval(node.args[0], env)])
            mix = dict(d.get("look_mix", {}))
            mix.update(kw.pop("look_mix", {}))
            d.update(kw)
            d["look_mix"] = mix
            return d
    raise LookError("cannot read %s (line %s) without Blender" % (type(node).__name__, getattr(node, "lineno", "?")))


def _tables(path, names):
    env = {}
    tree = ast.parse(Path(path).read_text(encoding="utf-8"))
    for node in tree.body:
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        t = node.targets[0]
        if isinstance(t, ast.Name) and t.id in names:
            env[t.id] = _eval(node.value, env)
        elif isinstance(t, ast.Name) and t.id.isupper() or isinstance(t, ast.Name) and t.id.startswith("_"):
            try:                                          # module constants the tables refer to (sets._DOF)
                env[t.id] = _eval(node.value, env)
            except (LookError, KeyError, TypeError):
                pass
        elif isinstance(t, ast.Subscript) and isinstance(t.value, ast.Name) and t.value.id in names:
            env[t.value.id][_eval(t.slice, env)] = _eval(node.value, env)
    return env


_CACHE = {}


def tables(root=ROOT):
    root = Path(root)
    key = str(root)
    if key not in _CACHE:
        s = _tables(root / "bounce" / "render" / "sets.py", ("LOOKS", "SET_LOOK"))
        p = _tables(root / "bounce" / "render" / "lighting_presets.py", ("PRESETS", "ALIASES"))
        _CACHE[key] = dict(looks=s["LOOKS"], set_look=s["SET_LOOK"], presets=p["PRESETS"], aliases=p.get("ALIASES", {}))
    return _CACHE[key]


def look(set_name, bake_look=None, lighting=None, root=ROOT):
    t = tables(root)
    base = t["set_look"].get(set_name, "night" if str(set_name).endswith("night") else "day")
    jp = Path(root) / "bounce" / "render" / "setlib" / (str(set_name) + ".json")
    if set_name not in t["set_look"] and jp.is_file():
        base = json.loads(jp.read_text(encoding="utf-8")).get("look", base)
    override = bake_look
    if isinstance(override, str):
        base, override = override, None
    if base not in t["looks"]:
        raise LookError("look %r is not in bounce/render/sets.py LOOKS" % base)
    lk = {k: (dict(v) if isinstance(v, dict) else v) for k, v in t["looks"][base].items()}
    lk["name"] = base
    for k, v in (override or {}).items():
        if isinstance(v, dict) and isinstance(lk.get(k), dict):
            lk[k].update(v)
        else:
            lk[k] = v
    if lighting:
        name = t["aliases"].get(lighting, lighting)
        if name not in t["presets"]:
            raise LookError("unknown lighting preset %r" % lighting)
        lk["lighting"] = name
        lk.update(t["presets"][name].get("look_mix", {}))
    return lk


def grade(lk, legacy=True):
    """The compositor grade blender_render.py builds from a look. legacy=True is Blender 3.6 (the owner's PC):
    EEVEE bloom (intensity min(1, 0.6 x bloom), radius 6.5 x size), then saturation, contrast and lift x 0.5 in scene-linear
    light before the view transform."""
    lift = list(lk.get("lift") or (0, 0, 0))
    out = dict(sat=float(lk.get("sat", 1.0)), contrast=float(lk.get("contrast", 0.0)),
               lift=[float(v) * (0.5 if legacy else 1.0) for v in lift], space="linear" if legacy else "srgb")
    if lk.get("bloom"):
        out["bloom"] = dict(threshold=float(lk.get("bloom_threshold", 0.9)),
                            intensity=min(1.0, float(lk["bloom"]) * 0.6) if legacy else float(lk["bloom"]),
                            radius=6.5 * float(lk.get("bloom_size", 0.55)))
    else:
        out["bloom"] = None
    out["dof"] = [list(r) for r in lk.get("dof") or []]
    return out


LIGHTING_MODEL = 3      # 1: preset world as ambient + preset exposure (Phase 2 - section 10); 2: the look's ambient and
                        # exposure, as Blender 3.6 uses them (section 11); 3: the calibration scales the lights and ambient
                        # only, so emission (chalk, glows, sparks, the sky) stays in Blender's units and blooms the same


def _linear(hexcolor):
    h = hexcolor.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c]


def world_light(lk, world, legacy=True):
    """What lights the scene in blender_render.py, beyond the set's lamps:
    - ambient: sets.sky builds two world backgrounds, the camera's (first) and a flat ambient from the look's "ambient"
      for every other ray. lighting_presets.apply_color_management recolours only the first BACKGROUND node, so the
      preset's world colour is what the camera sees and the look's ambient is what lights the room (measured on the PC:
      night_interior faces were near black in three.js, which used the preset's dark blue world as its environment).
    - exposure: Blender 3.6's legacy compositor sets the view exposure to the look's exposure when it is not 0, after the
      preset set its own (build_compositor_legacy); Blender 4's compositor adds an Exposure node on top of the preset's.
    -> dict(ambient=[r, g, b] linear radiance, exposure=stops, sources)"""
    world = dict(world or {})
    amb = lk.get("ambient")
    if isinstance(amb, dict) and amb.get("color"):
        ambient = [round(v * float(amb.get("strength", 1.0)), 5) for v in _linear(amb["color"])]
        a_src = "look %s ambient" % lk.get("name")
    else:
        wc, ws = world.get("color") or [0.74, 0.84, 0.96], float(world.get("strength", 0.65))
        ambient, a_src = [round(c * ws, 5) for c in wc], "preset world"
    preset_ev, look_ev = float(world.get("exposure") or 0.0), float(lk.get("exposure") or 0.0)
    if legacy:
        ev, e_src = (look_ev, "look") if look_ev else (preset_ev, "preset")
    else:
        ev, e_src = preset_ev + look_ev, "preset + look"
    return dict(ambient=ambient, exposure=round(ev, 4), ambient_source=a_src, exposure_source=e_src, model=LIGHTING_MODEL)


if __name__ == "__main__":
    import sys
    s, light = (sys.argv[1:] + ["classroom", "bright_everyday"])[:2]
    print(json.dumps(grade(look(s, None, light)), indent=1))
