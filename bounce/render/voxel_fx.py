"""Cube effects for the Voxel style (dispatched by fx.py): people coming apart and back together, and memory cubes.

    cube_burst   pieces fly off and turn grey ("mode": "gather" runs it the other way: grey pieces build something)
    cube_ring    a slowly turning wheel of empty cube outlines around one lit cube
    memory_cube  a gold cube with a little moving picture on its front (a red kite, two children)
"""
import math

import bpy
from mathutils import Vector

from fx import _ease, _pos, _rng, _sets, _timeline

GREY = "#8c8f99"


def _block(name, size):
    me = bpy.data.meshes.get(name)
    if me:
        return me
    h = size / 2
    v = [(x, y, z) for x in (-h, h) for y in (-h, h) for z in (-h, h)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    return me


def _new(name, mesh):
    ob = _sets()._link(bpy.data.objects.new(name, mesh))
    ob.visible_shadow = False
    return ob


def _tint(mat, color, frame):
    s = _sets()
    node = mat.node_tree.nodes["Principled BSDF"]
    for key in ("Base Color", BC_IN("Emission Color")):
        node.inputs[key].default_value = s.hexcol(color)
        node.inputs[key].keyframe_insert("default_value", frame=frame)


def cube_burst(e, fps):
    s = _sets()
    rng = _rng(e)
    f0, n = _timeline(e, fps, 1.4)
    uid = "%s_%d" % (e.get("id", "burst"), f0)
    center = _pos(e)
    ext = e.get("extent", (0.4, 0.4, 0.8))
    drift = Vector(e.get("drift", (0.0, 0.0, 2.2)))
    colors = e.get("colors") or [e.get("color", "#7a3f68")]
    count, size = int(e.get("n", 60)), e.get("size", 0.16)
    gather = e.get("mode") == "gather"
    mats = []
    for i, c in enumerate(colors):                                      # one material per colour: keyed together
        m = s.mat("fx_cube_%s_%d" % (uid, i), c, rough=0.55, emit=0.45)
        m["no_haze"] = True
        if gather:
            _tint(m, GREY, f0)
            _tint(m, c, f0 + int(n * 0.7))
        else:
            _tint(m, c, f0)
            _tint(m, c, f0 + int(n * 0.35))
            _tint(m, GREY, f0 + int(n * 0.85))
        mats.append(m)
    base = _block("fx_cube_mesh", size)
    for i in range(count):
        me = base.copy()
        me.materials.clear()
        me.materials.append(mats[i % len(mats)])
        ob = _new("fx_cube", me)
        home = center + Vector((rng.uniform(-ext[0], ext[0]), rng.uniform(-ext[1], ext[1]), rng.uniform(-ext[2], ext[2])))
        away = home + drift * rng.uniform(0.4, 1.3) + Vector((rng.uniform(-1.3, 1.3), rng.uniform(-0.9, 0.9),
                                                             rng.uniform(-0.9, 1.3)))
        delay = int(rng.uniform(0.0, 0.3) * n)
        life = max(5, n - delay)
        spin = Vector((rng.uniform(-5, 5), rng.uniform(-5, 5), rng.uniform(-5, 5)))
        s._key_life(ob, f0 + delay, f0 + delay + life)
        for k in range(life + 1):
            u = k / life
            p = away.lerp(home, _ease(u, "inout")) if gather else home.lerp(away, _ease(u, "out"))
            ob.location = p
            ob.rotation_euler = spin * ((1 - u) if gather else u)
            sc = 1.0 if gather or u < 0.6 else max(0.05, 1 - (u - 0.6) / 0.4)
            ob.scale = (sc, sc, sc)
            for path in ("location", "rotation_euler", "scale"):
                ob.keyframe_insert(path, frame=f0 + delay + k)


def _outline(size, mat):
    """The twelve edges of a cube as one mesh."""
    h, t = size / 2, size * 0.07
    verts, faces = [], []
    for axis in range(3):
        for a in (-h, h):
            for b in (-h, h):
                lo = [-h, -h, -h]
                hi = [h, h, h]
                o1, o2 = [i for i in range(3) if i != axis]
                lo[o1], hi[o1] = a - t, a + t
                lo[o2], hi[o2] = b - t, b + t
                base = len(verts)
                verts += [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
                faces += [tuple(base + i for i in f) for f in
                          ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
    me = bpy.data.meshes.new("fx_outline_mesh")
    me.from_pydata(verts, [], faces)
    me.materials.append(mat)
    return me


def cube_ring(e, fps):
    s = _sets()
    f0, n = _timeline(e, fps, 4.0)
    uid = "%s_%d" % (e.get("id", "ring"), f0)
    center, radius = _pos(e), e.get("radius", 3.4)
    count, size = int(e.get("n", 22)), e.get("size", 0.62)
    hollow = s.emit_mat("fx_ring_grey_%s" % uid, e.get("color", "#b9bfd4"), 1.3)
    mesh = _outline(size, hollow)
    hub = s._link(bpy.data.objects.new("fx_ring_hub", None))
    hub.location = center
    for i in range(count):
        a = math.tau * i / count
        lit = i == int(e.get("lit", 2)) and e.get("gold", True)
        if lit:
            me = _block("fx_ring_gold_mesh_%s" % uid, size * 1.15).copy()
            me.materials.clear()
            me.materials.append(s.emit_mat("fx_ring_gold_%s" % uid, "#ffc94d", 2.6))
        else:
            me = mesh
        ob = _new("fx_ring_cube", me)
        ob.parent = hub
        ob.location = (math.cos(a) * radius, 0.0, math.sin(a) * radius * e.get("squash", 1.0))
        ob.rotation_euler = (0.35, a, 0.45)
        s._key_life(ob, f0, f0 + n)
    for k in range(n + 1):
        u = k / n
        grow = _ease(min(1.0, k / max(1, int(0.45 * fps))), "out")
        hub.scale = (grow, grow, grow)
        hub.rotation_euler = (0.0, math.radians(e.get("turn", 55.0)) * u, 0.0)
        hub.keyframe_insert("scale", frame=f0 + k)
        hub.keyframe_insert("rotation_euler", frame=f0 + k)


def memory_cube(e, fps):
    """`pos` = centre, `size` = edge. Optional `to` [x,y,z] with `move` (seconds after start, duration): the cube is
    carried there and shrinks, then breaks into gold grains."""
    s = _sets()
    f0, n = _timeline(e, fps, 2.0)
    uid = "%s_%d" % (e.get("id", "memory"), f0)
    centre, size = _pos(e), e.get("size", 2.2)
    hub = s._link(bpy.data.objects.new("fx_memory", None))
    hub.location = centre
    u = size / 16.0                                                     # picture pixel

    def part(name, at, dims, color, emit):
        ob = _new(name, _block("fx_mem_%s" % name, 1.0).copy())
        ob.data.materials.append(s.emit_mat("fx_mem_%s_%s" % (name, uid), color, emit))
        ob.parent = hub
        ob.location, ob.scale = at, dims
        s._key_life(ob, f0, f0 + n)
        return ob

    part("body", (0, -size * 0.05, 0), (size, size * 0.9, size), "#e9a92c", 0.9)
    y = size * 0.42
    part("sky", (0, y, 0), (13 * u, u * 0.4, 13 * u), "#77bdf2", 0.85)
    part("grass", (0, y + u * 0.3, -5 * u), (13 * u, u * 0.4, 3 * u), "#6fae55", 0.8)

    def pixels(cells, color, layer, bob=False):
        obs = []
        for cx, cz in cells:
            obs.append(part("px%d_%d_%d" % (layer, cx + 20, cz + 20), (-cx * u, y + u * (0.4 + 0.1 * layer), cz * u),
                            (u * 0.98, u * 0.3, u * 0.98), color, 1.0))
        if bob:
            for ob in obs:
                base = Vector(ob.location)
                for k in range(n + 1):
                    ob.location = base + Vector((math.sin(k / fps * 5.0) * u * 0.7, 0, math.sin(k / fps * 7.0) * u * 0.9))
                    ob.keyframe_insert("location", frame=f0 + k)

    # seen from the front, +cx is to the right
    pixels([(3, 6), (2, 5), (3, 5), (4, 5), (1, 4), (2, 4), (3, 4), (4, 4), (5, 4), (2, 3), (3, 3), (4, 3), (3, 2)],
           "#e6443c", 1, bob=True)                                       # the kite
    pixels([(2, 1), (1, 0)], "#ffffff", 1)                              # string
    pixels([(-4, 1), (-3, 1), (-4, 0), (-3, 0)], "#f0c9a8", 1)           # boy's head
    pixels([(-4, 2), (-3, 2), (-5, 1)], "#4a2f22", 2)
    pixels([(-4, -1), (-3, -1), (-4, -2), (-3, -2), (-2, -1), (-1, -1)], "#5d7a45", 1)    # jumper and reaching arm
    pixels([(-4, -3), (-3, -3)], "#4a3428", 1)
    pixels([(0, -1), (1, -1), (0, 0), (1, 0)], "#f0c9a8", 2)             # girl's head
    pixels([(0, 1), (1, 1), (-1, 0), (2, 0)], "#c06a34", 2)
    pixels([(0, -2), (1, -2), (0, -3), (1, -3)], "#e8b93a", 2)
    to = e.get("to")
    move_at, move_dur = e.get("move", (0.0, 0.6))
    for k in range(n + 1):
        t = k / fps
        p, sc = centre, 1.0
        if to:
            m = max(0.0, min(1.0, (t - move_at) / max(move_dur, 1e-3)))
            m = _ease(m, "inout")
            p, sc = centre.lerp(Vector(to), m), 1.0 - 0.72 * m
        grow = _ease(min(1.0, (k + 1) / max(1, int(0.3 * fps))), "out")
        hub.location = p
        hub.scale = (sc * grow,) * 3
        hub.keyframe_insert("location", frame=f0 + k)
        hub.keyframe_insert("scale", frame=f0 + k)


KINDS = {"cube_burst": cube_burst, "cube_ring": cube_ring, "memory_cube": memory_cube}
