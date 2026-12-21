"""Reusable story effects (Blender side, Phase 1B). Called from sets.build_effects for the kinds listed in KINDS.

A plan.json beat lists them under "fx" (bounce/tools/plan_story.py turns each into scene.effect(t, kind, **params)):

    "fx": [{"kind": "glyph_burst", "at": "w2", "region": [0, -9.7, 4.6, 4.2, 1.4], "color": "#ffd36e"},
           {"kind": "shockwave",   "at": "w11", "on": "prop:pizza", "radius": 5, "color": "#ffe6a8"},
           {"kind": "light_pulse", "at": "w11", "on": "prop:pizza", "peak": 900, "dur": 0.8, "color": "#ffd9a0"},
           {"kind": "motes",       "at": "w10", "on": "kai", "mode": "rise", "n": 24, "dur": 1.6},
           {"kind": "vanish_burst","at": "w6",  "on": "teacher", "color": "#9dd7ff"}]

Common params: id (stable name), at, dur (s), pos [x,y,z] or on (actor / prop:name), color "#rrggbb", intensity (0..2),
scale, curve ("out" | "in" | "inout"), tier ("low" | "high": how many particles; default by render quality).
Kinds: glow (soft disc), glyph_burst (magic writing wakes up), shockwave (ring), motes (energy particles: rise | burst |
inflow), light_pulse (a real light that flashes), vanish_burst, appear_burst, clock (hands go from one time to another,
`turns` extra backward revolutions = a rewind; with only `to` the clock is simply set), time_reset (clock rewind + cool
light + rings: the story's rewind moment). Every effect states WHAT happens and WHERE,
and keeps its own random seed from its id so a re-render looks the same.
"""
import math
import random

import bpy
from mathutils import Vector

import clockmath

KINDS = ("glow", "glyph_burst", "shockwave", "motes", "light_pulse", "vanish_burst", "appear_burst", "clock", "time_reset", "cube_burst", "cube_ring", "memory_cube")
CLOCK_POS = (0.0, -9.6, 8.46)         # the classroom wall clock (render/setlib/classroom.py)
_cache = {}
GLOW_STRENGTH = 1.1                    # peak emission of a glow disc (centre ~ 0.9 x this x intensity)
RING_PEAK = 2.5                        # peak brightness factor of a shockwave ring (was 6.0)
TIME_RESET_PEAK = 45.0                 # watts of the time_reset flash, 2 units from the wall (was 700: a white wall)


def _curve(ob, path, index):
    """The animation curve of one channel, or None (Blender 5 keeps curves in layers)."""
    act = ob.animation_data and ob.animation_data.action
    if not act:
        return None
    curves = act.fcurves if hasattr(act, "fcurves") else [
        fc for layer in act.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves]
    return next((fc for fc in curves if fc.data_path == path and fc.array_index == index), None)


def _sets():
    import sets
    return sets


def _ease(u, curve="out"):
    u = max(0.0, min(1.0, u))
    if curve == "in":
        return u * u
    if curve == "inout":
        return u * u * (3 - 2 * u)
    return 1 - (1 - u) ** 3


def _glow_mat(color, name="fx_glow"):
    """Soft radial disc: emission with alpha falling off from the centre; `fade` (Value node) and `power` are keyframable."""
    s = _sets()
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N, L = nt.nodes, nt.links.new
    out = N.new("ShaderNodeOutputMaterial")
    uv = N.new("ShaderNodeTexCoord")
    sub = N.new("ShaderNodeVectorMath")
    sub.operation = "SUBTRACT"
    sub.inputs[1].default_value = (0.5, 0.5, 0.0)
    ln = N.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    inv = N.new("ShaderNodeMath")
    inv.operation = "MULTIPLY_ADD"
    inv.inputs[1].default_value = -2.0
    inv.inputs[2].default_value = 1.0
    inv.use_clamp = True
    pw = N.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 2.2
    fade = N.new("ShaderNodeValue")
    fade.name = "fade"
    fade.outputs[0].default_value = 1.0
    mul = N.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = s.hexcol(color)
    em.inputs["Strength"].default_value = GLOW_STRENGTH      # was 3.0: whited out mugs and walls (see docs/phase_2/diagnosis_effects_clock.md)
    tr = N.new("ShaderNodeBsdfTransparent")
    mix = N.new("ShaderNodeMixShader")
    L(uv.outputs["UV"], sub.inputs[0])
    L(sub.outputs[0], ln.inputs[0])
    L(ln.outputs["Value"], inv.inputs[0])
    L(inv.outputs[0], pw.inputs[0])
    L(pw.outputs[0], mul.inputs[0])
    L(fade.outputs[0], mul.inputs[1])
    L(mul.outputs[0], mix.inputs[0])
    L(tr.outputs[0], mix.inputs[1])
    L(em.outputs[0], mix.inputs[2])
    L(mix.outputs[0], out.inputs["Surface"])
    try:
        m.surface_render_method = "BLENDED"
    except Exception:
        pass
    if hasattr(m, "blend_method") and bpy.app.version < (4, 2, 0):   # Blender 3.6 (old Intel card): alpha needs this
        m.blend_method = "BLEND"
        m.shadow_method = "NONE"
    m["no_haze"] = True
    return m, fade


def _disc(name, mat, r=1.0):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-r, -r, 0), (r, -r, 0), (r, r, 0), (-r, r, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name="UVMap")
    for lp, c in zip(me.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[lp.index].uv = c
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    _sets()._link(ob)
    ob.visible_shadow = False
    return ob


def _ring(name, mat, r0, r1, seg=48):
    me = bpy.data.meshes.new(name)
    vs, fs = [], []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        vs += [(math.cos(a) * r0, math.sin(a) * r0, 0.0), (math.cos(a) * r1, math.sin(a) * r1, 0.0)]
    for i in range(seg):
        j = (i + 1) % seg
        fs.append((2 * i, 2 * i + 1, 2 * j + 1, 2 * j))
    me.from_pydata(vs, [], fs)
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    _sets()._link(ob)
    ob.visible_shadow = False
    return ob


def _emit(color, strength):
    m = _sets().emit_mat("fx_emit", color, strength)
    m["no_haze"] = True
    return m


def _rng(e):
    return random.Random(str(e.get("id") or "%s@%s" % (e["kind"], e["t"])))


def _pos(e):
    return Vector(e.get("pos", (0, 0, 2)))


def _timeline(e, fps, default):
    f0 = int(round(e["t"] * fps)) + 1
    n = max(2, int(round(e.get("dur", default) * fps)))
    return f0, n


def _key_fade(fade, f, v):
    fade.outputs[0].default_value = v
    fade.outputs[0].keyframe_insert("default_value", frame=f)


def glow(e, fps, color=None, radius=None, dur=None):
    """Soft glowing disc facing the camera: rises quickly, falls slowly. Discovery glow / aura / flash core."""
    s = _sets()
    color = color or e.get("color", "#ffe9a8")
    r = radius or 1.8 * e.get("scale", 1.0)
    f0, n = _timeline(dict(e, dur=dur or e.get("dur", 1.0)), fps, 1.0)
    mat, fade = _glow_mat(color)
    ob = _disc("fx_glow", mat)
    ob.location = _pos(e)
    s._billboard(ob)
    s._key_life(ob, f0, f0 + n)
    peak = 0.9 * e.get("intensity", 1.0) * e.get("glow", 1.0)
    pulse = e.get("pulse", 0.0)
    for k in range(n + 1):
        u = k / n
        a = min(1.0, u / 0.18) if u < 0.18 else (1 - _ease((u - 0.18) / 0.82, "inout"))
        a *= 1.0 + pulse * 0.25 * math.sin(u * math.tau * 3)
        _key_fade(fade, f0 + k, peak * max(0.0, a))
        sc = r * (0.55 + 0.45 * _ease(u * 3, "out"))
        ob.scale = (sc, sc, sc)
        ob.keyframe_insert("scale", frame=f0 + k)
    return ob


def shockwave(e, fps):
    """A ring that races outward over the floor (default) or in the camera plane (plane: "billboard")."""
    s = _sets()
    f0, n = _timeline(e, fps, 0.7)
    rad = e.get("radius", 4.0) * e.get("scale", 1.0)
    ring = _ring("fx_shock", _ring_mat(e.get("color", "#fff1c8")), 0.86, 1.0)
    ring.location = _pos(e) if e.get("plane") == "billboard" else Vector((_pos(e).x, _pos(e).y, e.get("floor", 0.07)))
    if e.get("plane") == "billboard":
        s._billboard(ring)
    s._key_life(ring, f0, f0 + n)
    for k in range(n + 1):
        u = k / n
        sc = max(0.05, rad * _ease(u, "out"))
        ring.scale = (sc, sc, sc)
        ring.keyframe_insert("scale", frame=f0 + k)
        _key_ring(ring, f0 + k, (1 - u) ** 1.6 * RING_PEAK * e.get("intensity", 1.0))
    return ring


def _ring_mat(color):
    m = _sets().emit_mat("fx_ring", color, 4.0)
    m["no_haze"] = True
    return m


def _key_ring(ring, f, strength):
    nd = ring.data.materials[0].node_tree.nodes
    em = next(n for n in nd if n.type == "EMISSION")
    em.inputs["Strength"].default_value = strength
    em.inputs["Strength"].keyframe_insert("default_value", frame=f)


def motes(e, fps):
    """Energy particles (small emissive diamonds). mode rise: drift up around a spot (levitation, aura); burst: fly out
    and fall back; inflow: gather toward the spot (a thing is about to appear); fall: drift down and sideways
    (petals, snow; Phase 3B romance atmosphere, core/romance.py LIGHT)."""
    s = _sets()
    rng = _rng(e)
    f0, n = _timeline(e, fps, 1.2)
    cnt = e.get("n", 18)
    if e.get("tier") == "low":
        cnt = max(6, cnt // 2)
    mode = e.get("mode", "rise")
    center = _pos(e)
    spread = e.get("spread", 1.6) * e.get("scale", 1.0)
    mat = _emit(e.get("color", "#ffe9a8"), 6.0 * e.get("intensity", 1.0))
    me = s._star_mesh("fx_mote_mesh", inner=0.35)
    me.materials.append(mat)
    for i in range(cnt):
        ob = s._link(bpy.data.objects.new("fx_mote", me))
        ob.visible_shadow = False
        s._billboard(ob)
        a = rng.uniform(0, math.tau)
        rr = rng.uniform(0.2, 1.0) * spread
        off = Vector((math.cos(a) * rr, math.sin(a) * rr, rng.uniform(-0.6, 0.9)))
        delay = int(rng.uniform(0, 0.35) * n)
        life = max(4, n - delay)
        size = rng.uniform(0.08, 0.2) * e.get("scale", 1.0)
        if mode == "burst":
            d = Vector((math.cos(a), math.sin(a), rng.uniform(0.2, 1.1))).normalized() * spread * rng.uniform(1.2, 2.6)
            p0, p1, grav = center, center + d, 0.9
        elif mode == "inflow":
            p0, p1, grav = center + off * 2.2 + Vector((0, 0, 0.6)), center, 0.0
        elif mode == "fall":                           # petals or snow drifting down with a sideways sway
            p0 = center + off + Vector((0, 0, rng.uniform(2.4, 4.0)))
            p1, grav = p0 + Vector((rng.uniform(-1.2, 1.2), rng.uniform(-0.6, 0.6), -rng.uniform(3.0, 4.5))), 0.0
        else:
            p0, p1, grav = center + off, center + off + Vector((rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3),
                                                                rng.uniform(1.4, 2.8))), 0.0
        s._key_life(ob, f0 + delay, f0 + delay + life)
        for k in range(life + 1):
            u = k / life
            ou = _ease(u, "in" if mode == "inflow" else "out")
            p = p0.lerp(p1, ou)
            p.z -= grav * (u * u) * 1.2
            ob.location = p
            sc = size * (min(1.0, u / 0.15) * (1 - max(0.0, (u - 0.6) / 0.4)) if mode != "inflow"
                         else (0.4 + u) * (1.0 if u < 0.85 else (1 - u) / 0.15))
            sc *= 1.0 + 0.3 * math.sin((u * 6 + i) * 2)
            ob.scale = (max(sc, 0.001),) * 3
            ob.keyframe_insert("location", frame=f0 + delay + k)
            ob.keyframe_insert("scale", frame=f0 + delay + k)


def glyph_burst(e, fps):
    """Writing that wakes up: a glow behind the words, a thin frame that snaps out and fades, sparks along the edges.
    region = [cx, y, z_bottom, width, height] on the board; the words themselves are a chalk sign with a magic colour."""
    s = _sets()
    cx, y, zb, w, h = e["region"]
    f0, n = _timeline(e, fps, 1.1)
    col = e.get("color", "#ffd36e")
    g = dict(e, pos=(cx, y + 0.5, zb + h / 2), scale=max(w, h) * 0.5 * e.get("scale", 1.0), dur=n / fps, glow=0.38)
    ob = glow(g, fps, color=col, radius=max(w, h) * 0.75 * e.get("scale", 1.0))
    if e.get("billboard", False) is False:       # board glow lies flat against the wall instead of facing the camera
        for c in list(ob.constraints):
            ob.constraints.remove(c)
        ob.rotation_euler = (math.pi / 2, 0, 0)
        ob.location = (cx, y + 0.06, zb + h / 2)
        ob.scale = (w * 0.62, 1, h * 1.15)
        ob.keyframe_insert("rotation_euler", frame=f0)
        sx, sz = w * 0.62, h * 1.15
        for k in range(n + 1):
            u = k / n
            grow = 0.7 + 0.3 * _ease(u * 3)
            ob.scale = (sx * grow, 1.0, sz * grow)
            ob.keyframe_insert("scale", frame=f0 + k)
    # thin frame: four emissive bars whose light fades out
    t = 0.07
    for nm, loc, size in (("top", (cx, y + 0.08, zb + h), (w, 0.03, t)), ("bot", (cx, y + 0.08, zb), (w, 0.03, t)),
                          ("l", (cx - w / 2, y + 0.08, zb + h / 2), (t, 0.03, h)),
                          ("r", (cx + w / 2, y + 0.08, zb + h / 2), (t, 0.03, h))):
        mat = _emit(col, 7.0)
        bar = s.box("fx_frame_" + nm, loc, size, mat, bevel=0.002)
        s._key_life(bar, f0, f0 + n)
        em = next(q for q in mat.node_tree.nodes if q.type == "EMISSION")
        for k in range(n + 1):
            u = k / n
            em.inputs["Strength"].default_value = 8.0 * e.get("intensity", 1.0) * (1 - _ease(max(0.0, (u - 0.2) / 0.8), "inout"))
            em.inputs["Strength"].keyframe_insert("default_value", frame=f0 + k)
    motes(dict(e, kind="motes", pos=(cx, y + 0.5, zb + h * 0.5), mode="burst", n=e.get("n", 20), spread=w * 0.35,
               dur=n / fps, id=str(e.get("id", "gb")) + "m"), fps)


def light_pulse(e, fps):
    """A real light that flashes at an event (the way a magic effect should light its surroundings)."""
    s = _sets()
    f0, n = _timeline(e, fps, 0.9)
    ld = bpy.data.lights.new("fx_light", "POINT")
    ld.color = s.hexcol(e.get("color", "#ffd9a0"))[:3]
    ld.shadow_soft_size = 0.8
    ld.energy = 0.0
    try:
        ld.use_shadow = bool(e.get("shadow", False))
    except Exception:
        pass
    ob = bpy.data.objects.new("fx_light", ld)
    s._link(ob)
    ob.location = _pos(e)
    peak = e.get("peak", 600.0) * e.get("intensity", 1.0)
    rise = max(1, int(round(e.get("rise", 0.12) * fps)))
    for k in range(-1, n + 2):
        u = max(0.0, k / n)
        v = (min(1.0, max(0.0, k) / rise) if k < rise else 1 - _ease((k - rise) / max(1, n - rise), "inout")) if k <= n else 0.0
        ld.energy = peak * max(0.0, v)
        ld.keyframe_insert("energy", frame=f0 + k)
    return ob


def vanish_burst(e, fps):
    """Gone in a flash: bright core, ring, motes flying out and up. Pair with the actor's own `vanish` / `hide`."""
    base = dict(e, id=str(e.get("id", "vb")))
    glow(dict(base, scale=1.3, dur=0.55, intensity=1.3, id=base["id"] + "g"), fps, color="#ffffff", radius=2.4)
    glow(dict(base, scale=1.0, dur=1.0, id=base["id"] + "c"), fps, color=e.get("color", "#9dd7ff"), radius=3.4)
    shockwave(dict(base, radius=e.get("radius", 3.4), dur=0.6, color=e.get("color", "#9dd7ff"), floor=0.08,
                   pos=(_pos(e).x, _pos(e).y, 0.08)), fps)
    motes(dict(base, mode="burst", n=e.get("n", 26), dur=1.1, id=base["id"] + "m", spread=1.4), fps)


def appear_burst(e, fps):
    """A thing arrives: motes gather, then a pop of glow and a ring."""
    base = dict(e, id=str(e.get("id", "ab")))
    n = e.get("dur", 0.9)
    motes(dict(base, mode="inflow", n=e.get("n", 20), dur=n, id=base["id"] + "i", spread=1.6), fps)
    land = dict(base, t=e["t"] + n * 0.85)
    glow(dict(land, dur=0.8, id=base["id"] + "g", intensity=0.6 * e.get("intensity", 1.0)), fps, radius=2.6)
    shockwave(dict(land, radius=e.get("radius", 3.0), dur=0.5, floor=0.08, pos=(_pos(e).x, _pos(e).y, 0.08)), fps)


def _hands():
    return {n: bpy.data.objects[n] for n in ("Clock_Hand_Hour", "Clock_Hand_Minute", "Clock_Hand_Second")
            if n in bpy.data.objects}


def _hm(txt):
    h, m = txt.split(":")[:2]
    return int(h) % 12, float(m)


def clock(e, fps):
    """Set or move the wall clock's real hands. `from` / `to` are "H:MM"; `turns` extra backward turns of the minute hand
    during a rewind (default 1). Before the first key the hands sit at `from` (or `to`)."""
    hands = _hands()
    if not hands:
        return None
    to_h, to_m = _hm(e["to"])
    fr_h, fr_m = _hm(e.get("from", e["to"]))
    f0, n = _timeline(e, fps, 0.6)
    moving = "from" in e and e["from"] != e["to"]
    turns = e.get("turns", 1.0 if moving else 0.0)
    for k in range(n + 1 if moving else 1):
        u = _ease(k / n, "inout") if moving else 1.0
        hour, minute = clockmath.rewind_angles(fr_h, fr_m, to_h, to_m, turns, u)
        sec = (360 * turns * -4 * u) if moving else 0.0
        for nm, ang in (("Clock_Hand_Hour", hour), ("Clock_Hand_Minute", minute), ("Clock_Hand_Second", sec)):
            if nm in hands:
                hands[nm].rotation_euler.y = math.radians(clockmath.blender_y_deg(ang))
                hands[nm].keyframe_insert("rotation_euler", index=1, frame=f0 + k)
    if moving:                                        # hold the end pose: the next clock effect starts at the same pose written as
        for nm in hands:                              # a different number of turns, and Blender must not spin the hand between them
            fc = _curve(hands[nm], "rotation_euler", 1)
            if fc is None:
                print("WARNING: clock hand %s has no curve to hold" % nm)
                continue
            for kp in fc.keyframe_points:
                if abs(kp.co[0] - (f0 + n)) < 1e-6:
                    kp.interpolation = "CONSTANT"
    if not moving:                                    # a plain "set": also hold it from frame 1
        for nm, ang in (("Clock_Hand_Hour", to_h * 30 + to_m * 0.5), ("Clock_Hand_Minute", to_m * 6)):
            hands[nm].rotation_euler.y = math.radians(clockmath.blender_y_deg(ang))
            hands[nm].keyframe_insert("rotation_euler", index=1, frame=1)
    return hands


def time_reset(e, fps):
    """The story's rewind: optional clock hand whirl, cool pulse of light, rings in the camera plane."""
    base = dict(e, id=str(e.get("id", "tr")), pos=e.get("pos", CLOCK_POS))
    if "to" in e or "from" in e:
        clock(dict(base, dur=e.get("dur", 0.7)), fps)
    glow(dict(base, scale=1.2, dur=0.9, id=base["id"] + "g", intensity=0.7 * e.get("intensity", 1.0)), fps, color=e.get("color", "#8fd0ff"), radius=2.2)
    shockwave(dict(base, plane="billboard", radius=2.8, dur=0.7, id=base["id"] + "r"), fps)
    light_pulse(dict(base, peak=e.get("peak", TIME_RESET_PEAK), dur=0.8, shadow=False, id=base["id"] + "l",
                     pos=(base["pos"][0], base["pos"][1] + 2.0, base["pos"][2] - 1.0)), fps)


def build(e, fps):
    """Entry point from sets.build_effects: e = the baked effect dict (kind, t, params)."""
    if e["kind"] in ("cube_burst", "cube_ring", "memory_cube"):          # Voxel style effects
        import voxel_fx
        return voxel_fx.KINDS[e["kind"]](e, fps)
    fn = {"glow": glow, "glyph_burst": glyph_burst, "shockwave": shockwave, "motes": motes,
          "light_pulse": light_pulse, "vanish_burst": vanish_burst, "appear_burst": appear_burst,
          "clock": clock, "time_reset": time_reset}[e["kind"]]
    return fn(e, fps)
