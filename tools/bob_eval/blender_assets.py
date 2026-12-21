"""Bob evaluation: the three test assets built with OddTown's own Blender procedural kits, for comparison with Bob.

Experiment only (docs/bob_eval/BOB_FEASIBILITY.md). Nothing here is used by the engine, the renderers or any gate.
Run inside Blender (3.6 on the owner's PC, 4.x works too):

    blender -b --factory-startup --python tools/bob_eval/blender_assets.py -- --out OUT_DIR [--repeat 3] [--report r.json]

Each asset is built in an empty scene with the same kits the sets and props use (blender/set_kit.Set for the house,
bounce/render/proplib.Kit and blender/hero_kit for the round and swept parts), so the result shows what our current
system makes for the same brief, with its own limits (boxes, lofts and tubes, no booleans, flat Principled materials
without metallic or transmission). Same sizes and layout as tools/bob_eval/bob/*.pipe: metres, Z up, front faces +y,
base centred on the origin at z = 0.

Timing: build 1 in the process is the cold in-process build; builds 2..N (after clearing the scene) are warm. Each GLB
export is timed apart from the build. Process start-up and peak memory are measured outside (run_benchmark.py).
"""
import argparse
import builtins
import json
import math
import random
import sys
import time
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[2]
for sub in ("blender", "bounce/core", "bounce/render"):
    sys.path.insert(0, str(ROOT / sub))
_OLD_NAMES = {"Emission Color": "Emission", "Specular IOR Level": "Specular", "Subsurface Weight": "Subsurface"}
builtins.BC_IN = lambda name: _OLD_NAMES.get(name, name) if bpy.app.version < (4, 0, 0) else name

import hero_kit as K  # noqa: E402
import proplib  # noqa: E402
import set_kit  # noqa: E402


# ------------------------------------------------------------------ helpers

def spline(pts, n=8):
    """Catmull-Rom through the points, n steps per span (the same idea as Bob's spline())."""
    out = []
    p = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * (2 * b + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t2 + (-a + 3 * b - 3 * c + d) * t3)
                             for a, b, c, d in zip(p0, p1, p2, p3)))
    out.append(tuple(pts[-1]))
    return out


def lathe(col, name, profile, material, sides=48, at=(0.0, 0.0, 0.0)):
    """A round part from (r, z) rings with hero_kit.loft (our kit has no revolve)."""
    x, y, z = at
    return K.loft(col, name, [(x, y, z + pz, max(r, 1e-4), max(r, 1e-4)) for r, pz in profile], material, sides=sides)


def clear_scene():
    for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.curves, bpy.data.lights,
                 bpy.data.cameras, bpy.data.images):
        for item in list(coll):
            coll.remove(item)
    proplib._MATS.clear()


# ------------------------------------------------------------------ asset 1: modular fantasy townhouse

def townhouse():
    rng = random.Random(7)
    s = set_kit.Set("townhouse", rng)
    w, d, bays = 6.0, 5.0, 3
    xs = [-w / 2 + w / bays * (i + 0.5) for i in range(bays)]
    stone, mortar = ["#CDBEB4", "#BFAFA8", "#D9CCC0"], "#8E8088"
    timber = "#5A3B2A"

    s.soft((0, 0, 0.2), (w + 0.4, d + 0.4, 0.4), "#6F6670")
    s.box((0, 0, 1.9), (w - 0.1, d - 0.1, 3.0), stone[0])                              # ground-floor core
    s.bricks(-w / 2, w / 2, d / 2 - 0.05, 0.4, 3.4, stone, mortar, w=0.6, h=0.3, depth=0.14)
    for x in xs:                                                                        # openings drawn in front
        if x == xs[1]:
            s.box((x, d / 2 + 0.05, 1.3), (1.1, 0.12, 1.8), "#7E2438", rough=0.55)       # door
            s.disc((x, d / 2 + 0.115, 2.2), 0.55, s.mat("#7E2438", rough=0.55), sides=24)
            s.arch(x, d / 2 + 0.06, 2.2, 1.3, 0.22, 0.3, stone, n=11)
        else:
            s.lit((x, d / 2 + 0.05, 1.2), (0.9, 0.1, 1.4), "#FFCF7A", 2.5)
            s.arch(x, d / 2 + 0.06, 1.95, 1.15, 0.2, 0.3, stone, n=9)
    for k in range(7):                                                                  # quoins
        for sx in (-1, 1):
            for sy in (-1, 1):
                s.soft((sx * (w / 2 - 0.2) + (0.08 if k % 2 else 0) * sx, sy * (d / 2 - 0.2), 0.62 + k * 0.4), (0.5, 0.5, 0.36), "#E1D6CC")

    s.soft((0, 0, 3.55), (w + 0.5, d + 0.5, 0.3), timber)                              # jetty
    s.box((0, 0, 5.15), (w + 0.4, d + 0.4, 2.9), "#F1E6D0", rough=0.95)                 # upper floor
    fy = (d + 0.4) / 2 + 0.04
    for x in [-w / 2 - 0.11, w / 2 + 0.11] + [x + sg * 0.62 for x in xs for sg in (-1, 1)]:
        s.box((x, fy, 5.15), (0.18, 0.1, 2.9), timber)
    for z in (3.78, 4.22, 5.58, 6.52):
        s.box((0, fy, z), (w + 0.4, 0.1, 0.16), timber)
    for x, a in zip((-2.55, -1.45, 1.45, 2.55), (38, -38, 38, -38)):
        ob = s.soft((x, fy, 6.0), (0.12, 0.1, 1.1), timber)
        ob.rotation_euler = (0.0, math.radians(a), 0.0)
    for sx in (-1, 1):
        sx_ = sx * ((w + 0.4) / 2 + 0.04)
        for z in (3.78, 5.58, 6.52):
            s.box((sx_, 0, z), (0.1, d + 0.4, 0.16), timber)
        for y in (-1.6, 0, 1.6):
            s.box((sx_, y, 5.15), (0.1, 0.18, 2.9), timber)
        for y, a in ((-0.8, 40), (0.8, -40)):
            ob = s.soft((sx_, y, 4.7), (0.1, 0.12, 1.9), timber)
            ob.rotation_euler = (math.radians(a), 0.0, 0.0)
    for x in xs:                                                                        # windows, shutters, boxes
        y = (d + 0.4) / 2
        s.lit((x, y - 0.06, 4.9), (0.82, 0.04, 1.12), "#FFCF7A", 2.5)
        for dx, dz, sx_, sz in ((0, 0.62, 1.0, 0.08), (0, -0.62, 1.0, 0.08), (-0.47, 0, 0.08, 1.3), (0.47, 0, 0.08, 1.3), (0, 0, 0.06, 1.1), (0, 0, 0.8, 0.06)):
            s.box((x + dx, y - 0.02, 4.9 + dz), (sx_, 0.08, sz), "#3C2A22")
        for sg in (-1, 1):
            s.box((x + sg * 0.72, y + 0.05, 4.9), (0.45, 0.06, 1.2), "#3F6B5A")
            for dz in (-0.35, 0, 0.35):
                s.box((x + sg * 0.72, y + 0.085, 4.9 + dz), (0.3, 0.02, 0.06), "#2C4A3E")
        s.soft((x, y + 0.18, 4.15), (1.0, 0.35, 0.28), "#6B4532")
        for i in range(10):
            s.ball((x - 0.42 + 0.84 * rng.random(), y + 0.18 + 0.06 * (rng.random() - 0.5), 4.36 + 0.08 * rng.random()),
                   (0.1, 0.1, 0.1), "#B596E6", sides=8)
        for k in range(3):
            s.ball((x - 0.35 + 0.35 * k, y + 0.2, 4.36), (0.12, 0.12, 0.072), "#6F9A62", sides=8)

    s.gable((0, 0, 6.6), (w + 1.0, d + 1.4, 3.4), "#4B5A7A")                            # roof (one surface, no thickness)
    s.box((0, 0, 9.95), (w + 1.2, 0.22, 0.22), timber)
    s.box((0, 1.9, 7.6), (1.6, 1.6, 1.5), "#4B5A7A")                                    # dormer
    s.gable((0, 1.9, 8.35), (1.8, 2.0, 0.9), "#4B5A7A")
    s.lit((0, 2.72, 7.75), (0.82, 0.04, 0.82), "#FFCF7A", 2.5)
    for dx, dz, sx_, sz in ((0, 0.45, 1.0, 0.08), (0, -0.45, 1.0, 0.08), (-0.47, 0, 0.08, 0.9), (0.47, 0, 0.08, 0.9)):
        s.box((dx, 2.75, 7.75 + dz), (sx_, 0.08, sz), "#3C2A22")
    s.box((-1.7, -0.9, 9.6), (0.8, 0.8, 3.2), "#8C4A3C")                                # chimney
    s.box((-1.7, -0.9, 11.32), (1.0, 1.0, 0.25), "#8C4A3C")
    for x in (-1.85, -1.55):
        s.cyl((x, -0.9, 11.4), 0.15, 0.5, "#8C4A3C", sides=12)
    s.tube([(1.0, d / 2, 2.8), (1.0, d / 2 + 0.4, 2.8)], 0.03, "#2E2A34")                 # door lantern
    s.cyl((1.0, d / 2 + 0.38, 2.39), 0.14, 0.32, "#2E2A34", sides=6)
    s.cyl((1.0, d / 2 + 0.38, 2.71), 0.18, 0.18, "#2E2A34", r2=0.02, sides=6)
    s.lit((1.0, d / 2 + 0.53, 2.55), (0.18, 0.02, 0.24), "#FFD07A", 4.0)
    s.build()


# ------------------------------------------------------------------ asset 2: magical hourglass

FINISH = "flat"      # --finish metal_glass: the hourglass with sets.mat's metallic= and glass= (materials-metal-glass)


def _metal():
    return dict(metallic=1.0) if FINISH == "metal_glass" else {}


def _glass():
    return dict(glass=1.0) if FINISH == "metal_glass" else {}


def hourglass():
    k = proplib.Kit("hourglass")
    col = bpy.context.scene.collection
    m = proplib._m
    h = 0.46
    brass, dark, gold = m("#C9A24A", 0.28, **_metal()), m("#8A6A2E", 0.35, **_metal()), m("#E0BB66", 0.22, **_metal())
    plate = spline([(0.001, 0), (0.15, 0), (0.155, 0.012), (0.14, 0.022), (0.125, 0.03), (0.12, 0.04), (0.09, 0.045), (0.001, 0.045)], 6)
    for ob in (lathe(col, "hg_base", plate, brass, sides=64),
               lathe(col, "hg_top", [(r, h - z) for r, z in reversed(plate)], brass, sides=64)):
        ob.parent = k.root
    for z in (0.026, h - 0.026):
        k.torus(0.13, 0.008, (0, 0, z), "#C9A24A", seg=64, ring=10, rough=0.28, **_metal())
    for a in (30, 150, 270):
        k.sphere(0.016, (0.135 * math.cos(math.radians(a)), 0.135 * math.sin(math.radians(a)), 0.016), "#C9A24A", rough=0.28, **_metal())
    k.cyl(0.02, 0.03, (0, 0, h + 0.015), "#C9A24A", rough=0.28, sides=24, **_metal())
    k.sphere(0.026, (0, 0, h + 0.045), "#C9A24A", rough=0.28, **_metal())

    for a in (90, 210, 330):                                                            # posts: a core and a wound strand
        px, py = 0.112 * math.cos(math.radians(a)), 0.112 * math.sin(math.radians(a))
        K.tube(col, "hg_post", [(px, py, 0.04), (px, py, h - 0.04)], 0.009, dark, parent=k.root, sides=12)
        helix = [(px + 0.009 * math.cos(t * 0.5), py + 0.009 * math.sin(t * 0.5), 0.04 + (h - 0.08) * t / (4 * math.tau))
                 for t in [i * 0.25 for i in range(int(4 * math.tau / 0.25) + 1)]]
        K.tube(col, "hg_strand", helix, 0.004, dark, parent=k.root, sides=6)
        for z in (0.05, h - 0.05):
            k.sphere(0.017, (px, py, z), "#8A6A2E", rough=0.35, **_metal())

    def scroll(a, z, up):
        c = lambda r, da, dz: (r * math.cos(math.radians(a + da)), r * math.sin(math.radians(a + da)), z + up * dz)  # noqa: E731
        return spline([c(0.118, -40, 0), c(0.1, -20, 0.035), c(0.09, 0, 0.012), c(0.1, 20, 0.035), c(0.118, 40, 0)], 10)

    for a in (30, 150, 270):
        for z, up in ((0.05, 1), (h - 0.05, -1)):
            K.tube(col, "hg_scroll", scroll(a, z, up), 0.0035, gold, parent=k.root, sides=8)
        for z in (0.072, h - 0.072):
            k.torus(0.0105, 0.0028, (0.09 * math.cos(math.radians(a)), 0.09 * math.sin(math.radians(a)), z), "#E0BB66",
                    rot=(90, 0, a + 90), seg=16, ring=6, rough=0.22, **_metal())

    bulb = spline([(0.001, 0.045), (0.05, 0.05), (0.078, 0.09), (0.08, 0.14), (0.055, 0.19), (0.012, 0.225), (0.012, 0.235),
                   (0.055, 0.27), (0.08, 0.32), (0.078, 0.37), (0.05, 0.41), (0.001, 0.415)], 6)
    lathe(col, "hg_glass", bulb, m("#E8F4FF", 0.05, **_glass()), sides=48).parent = k.root
    sand = m("#FFD27A", 0.8, emit=1.6)
    lathe(col, "hg_sand", [(0.001, 0.052), (0.07, 0.07), (0.06, 0.1), (0.02, 0.125), (0.001, 0.13)], sand, sides=32).parent = k.root
    lathe(col, "hg_sand_top", [(0.001, 0.24), (0.012, 0.24), (0.05, 0.275), (0.068, 0.31), (0.001, 0.31)], sand, sides=32).parent = k.root
    k.cyl(0.0018, 0.13, (0, 0, 0.19), "#FFD27A", rough=0.8, emit=1.6, sides=8, bevel=0.0)
    k.torus(0.19, 0.0035, (0, 0, 0.23), "#7EE8FF", seg=96, ring=8, emit=3.0)
    for a in range(0, 360, 30):
        k.box((0.018, 0.004, 0.03), (0.19 * math.cos(math.radians(a)), 0.19 * math.sin(math.radians(a)), 0.23), "#7EE8FF",
              rot=(0, 0, a + 90), emit=3.0, bevel=0.0)


# ------------------------------------------------------------------ asset 3: park collection

def park_set():
    rng = random.Random(11)
    col = bpy.context.scene.collection
    m = proplib._m
    iron, wood = m("#2B2F2A", 0.55), m("#8A5A34", 0.7)

    bench = proplib.Kit("park_bench")                                                  # bench at x = -2.2
    for x in (-0.75, 0.75):
        bx = -2.2 + x
        leg = [(bx, -0.28, 0.0), (bx, -0.16, 0.38), (bx, 0.22, 0.38), (bx, 0.34, 0.0)]
        K.tube(col, "bench_end", leg, 0.03, iron, parent=bench.root, sides=8)
        K.tube(col, "bench_back", spline([(bx, 0.17, 0.44), (bx, 0.2, 0.7), (bx, 0.26, 0.9), (bx, 0.18, 0.92)], 6), 0.025, iron,
               parent=bench.root, sides=8)
        K.tube(col, "bench_arm", spline([(bx, -0.2, 0.44), (bx, -0.1, 0.62), (bx, 0.12, 0.64), (bx, 0.18, 0.6)], 6), 0.02, iron,
               parent=bench.root, sides=8)
    K.tube(col, "bench_bar", [(-2.98, -0.2, 0.2), (-1.42, -0.2, 0.2)], 0.018, iron, parent=bench.root, sides=8)
    for i in range(4):
        bench.box((1.7, 0.08, 0.035), (-2.2, -0.18 + 0.1 * i, 0.44), "#8A5A34", rough=0.7, bevel=0.008)
    for i in range(3):
        bench.box((1.7, 0.08, 0.035), (-2.2, 0.24, 0.58 + 0.1 * i), "#8A5A34", rot=(-75, 0, 0), rough=0.7, bevel=0.008)

    lamp = proplib.Kit("park_lamp")                                                    # street lamp at x = 0
    post = spline([(0.001, 0), (0.16, 0), (0.16, 0.08), (0.11, 0.14), (0.1, 0.4), (0.07, 0.5), (0.055, 0.55), (0.05, 2.9),
                   (0.07, 3.0), (0.04, 3.05), (0.001, 3.05)], 4)
    lathe(col, "lamp_post", post, iron, sides=24).parent = lamp.root
    K.tube(col, "lamp_arm", spline([(0, 0, 2.95), (0.15, 0, 3.15), (0.45, 0, 3.2), (0.62, 0, 3.08)], 10), 0.025, iron, parent=lamp.root)
    K.tube(col, "lamp_curl", spline([(0.05, 0, 2.7), (0.2, 0, 2.95), (0.12, 0, 3.0), (0.1, 0, 2.92)], 10), 0.012, iron,
           parent=lamp.root, sides=8)
    lamp.cyl(0.012, 0.16, (0.62, 0, 3.0), "#2B2F2A", sides=8, bevel=0.0)
    lamp.cyl(0.16, 0.04, (0.62, 0, 2.9), "#2B2F2A", sides=6)
    lamp.cyl(0.2, 0.16, (0.62, 0, 2.98), "#2B2F2A", r2=0.02, sides=6)
    lamp.cyl(0.12, 0.04, (0.62, 0, 2.52), "#2B2F2A", sides=6)
    for a in range(30, 360, 60):
        lamp.box((0.012, 0.012, 0.42), (0.62 + 0.11 * math.cos(math.radians(a)), 0.11 * math.sin(math.radians(a)), 2.7), "#2B2F2A", bevel=0.0)
    lamp.cyl(0.115, 0.36, (0.62, 0, 2.71), "#FFE2A0", sides=6, emit=5.0, bevel=0.0)

    tree = proplib.Kit("park_tree")                                                    # tree at x = 2.4
    bark = m("#6B5242", 0.95)
    for path, radii in (([(0, 0, -0.02), (0.05, 0.02, 1.2), (0, 0, 2.1)], (0.14, 0.09)),
                        ([(0.03, 0, 1.6), (0.4, 0.1, 2.2), (0.6, 0.15, 2.6)], (0.06, 0.035)),
                        ([(0, 0.02, 1.8), (-0.35, -0.1, 2.3), (-0.5, -0.2, 2.75)], (0.055, 0.03)),
                        ([(0, 0, 2.0), (0.05, -0.25, 2.6), (0.1, -0.35, 3.0)], (0.05, 0.028))):
        pts = [(x + 2.4, y, z) for x, y, z in spline(path, 6)]
        rr = [radii[0] + (radii[1] - radii[0]) * i / (len(pts) - 1) for i in range(len(pts))]
        K.tube(col, "tree_limb", pts, rr, bark, parent=tree.root)
    for i in range(22):
        x = 2.4 + rng.uniform(-0.3, 0.3) + 0.9 * math.cos(math.radians(i * 47)) * rng.random()
        y = 0.8 * math.cos(math.radians(i * 47 + 90)) * rng.random()
        r = rng.uniform(0.38, 0.6)
        tree.sphere(r, (x, y, 2.4 + 1.1 * rng.random()), "#6F9A62" if i % 2 else "#84AE6E", rough=0.85)

    bush = proplib.Kit("park_bush")                                                    # bush at x = 4.3
    for i in range(9):
        bush.sphere(rng.uniform(0.3, 0.42), (4.3 + rng.uniform(-0.25, 0.25), rng.uniform(-0.2, 0.2), rng.uniform(0.25, 0.5)),
                    "#5D8857", rough=0.85)

    flowers = proplib.Kit("park_flowers")                                              # flower clump at x = 5.5
    stem, petal = m("#4F7A34", 0.8), m("#9A6FE0", 0.6)
    for i in range(14):
        r = 0.3 * rng.random()
        a = math.radians(i * 37)
        top = (5.5 + 1.07 * r * math.cos(a), 1.07 * r * math.sin(a), 0.35 + 0.25 * rng.random())
        K.tube(col, "flower_stem", [(5.5 + r * math.cos(a), r * math.sin(a), 0.0), top], 0.008, stem, parent=flowers.root, sides=5)
        for j in range(5):
            b = math.radians(j * 72)
            K.ball(col, "flower_petal", (top[0] + 0.04 * math.cos(b), top[1] + 0.04 * math.sin(b), top[2]), (0.045, 0.045, 0.0225),
                   petal, parent=flowers.root, sides=8)


ASSETS = {"townhouse": townhouse, "hourglass": hourglass, "park_set": park_set}


# ------------------------------------------------------------------ main

def scene_stats():
    dg = bpy.context.evaluated_depsgraph_get()
    tris = verts = objs = 0
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH":
            continue
        objs += 1
        me = ob.evaluated_get(dg).to_mesh()
        me.calc_loop_triangles()
        tris += len(me.loop_triangles)
        verts += len(me.vertices)
        ob.evaluated_get(dg).to_mesh_clear()
    return dict(mesh_objects=objs, triangles=tris, vertices=verts, materials=len(bpy.data.materials))


def export_glb(path):
    kw = dict(filepath=str(path), export_format="GLB", export_apply=True, export_yup=True, use_selection=False)
    try:
        bpy.ops.export_scene.gltf(export_lights=False, **kw)
    except TypeError:
        bpy.ops.export_scene.gltf(**kw)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--assets", nargs="*", default=list(ASSETS))
    ap.add_argument("--repeat", type=int, default=3)
    ap.add_argument("--report")
    ap.add_argument("--finish", default="flat", choices=("flat", "metal_glass"))
    a = ap.parse_args(argv)
    global FINISH
    FINISH = a.finish
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    t_script = time.perf_counter()
    report = dict(blender=bpy.app.version_string, assets={})
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name in a.assets:
        runs = []
        for i in range(a.repeat):
            clear_scene()
            t0 = time.perf_counter()
            ASSETS[name]()
            bpy.context.view_layer.update()
            t1 = time.perf_counter()
            glb = out / ("%s.glb" % name)
            export_glb(glb)
            t2 = time.perf_counter()
            runs.append(dict(build_ms=round((t1 - t0) * 1000, 2), export_ms=round((t2 - t1) * 1000, 2)))
        report["assets"][name] = dict(runs=runs, stats=scene_stats(), glb=str(glb), glb_bytes=glb.stat().st_size)
        print("BLENDER_ASSET %s %s" % (name, json.dumps(report["assets"][name])))
    report["script_s"] = round(time.perf_counter() - t_script, 3)
    if a.report:
        Path(a.report).write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("BLENDER_REPORT " + json.dumps(report))


if __name__ == "__main__":
    main()
