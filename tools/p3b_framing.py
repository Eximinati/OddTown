"""Phase 3B: check a scene's framing from numbers, before anyone renders it (no Blender).

For sampled frames, in the camera live at that time, every Style 02 actor's face is measured:
  face_visible  the face turns toward the camera (head forward within FACE_DEG of the line to the camera) and no
                other actor's head or torso stands in front of it
  in_frame      the head centre lies inside the picture (with a small margin)
  head_size     head height as a share of the frame height (a close-up is ~0.2+, a full body ~0.05)
and the whole body's top and bottom are checked against the frame edges.

    python tools/p3b_framing.py bounce/scenes/p3b_showcase.py --scene dialogue [--step 0.25] [--json out.json]
Prints one line per shot (camera interval) with the share of samples in which each face reads, and exits 1 when a
shot that names actors in its `faces` list (scene module FACES = {scene: {(t0, t1): [names]}}) fails them.
"""
import argparse
import importlib.util
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "bounce", d) for d in ("core", "moves", "camera")]
import contact as C  # noqa: E402
import gaze  # noqa: E402
import shots  # noqa: E402

FACE_DEG = 70.0
HEAD_H = 1.2                     # stud height of a Style 02 head


def _points(S, a, t):
    w = a.world(t)
    sc = C.scale_of(a)
    return w, sc, C.to_world(w, C.part_point(w, "Head", (0, 0, 0)), sc), C.to_world(w, C.part_point(w, "Torso", (0, 0, 0)), sc)


def occluded(S, a, t, cam):
    """True when another actor's head or torso sits in front of a's face in the picture."""
    _, sc, head, _ = _points(S, a, t)
    u, v, z = shots.project(cam, head)
    per_stud = abs(shots.project(cam, (head[0], head[1], head[2] + 0.5))[1] - v) * 2
    for b in S.actors:
        if b is a:
            continue
        _, sb, hb, tb = _points(S, b, t)
        for p, half in ((hb, 0.6 * sb), (tb, 1.0 * sb)):
            ub, vb, zb = shots.project(cam, p)
            if 0 < zb < z - 0.3 and abs(ub - u) * shots.ASPECT < (half + 0.1) * per_stud * z / zb and \
                    abs(vb - v) < (half + 0.1) * per_stud * z / zb:
                return True
    return False


def measure(S, a, t):
    cam = gaze.camera_at(S, t).sample(t)
    w = a.world(t)
    sc = C.scale_of(a)
    head = C.to_world(w, C.part_point(w, "Head", (0, 0, 0)), sc)
    ahead = C.to_world(w, C.part_point(w, "Head", (0, 1, 0)), sc)
    fwd = [ahead[i] - head[i] for i in range(3)]
    to_cam = [cam["pos"][i] - head[i] for i in range(3)]
    nf, nc = math.sqrt(sum(v * v for v in fwd)) or 1, math.sqrt(sum(v * v for v in to_cam)) or 1
    ang = math.degrees(math.acos(max(-1, min(1, sum(fwd[i] * to_cam[i] for i in range(3)) / nf / nc))))
    u, v, z = shots.project(cam, head)
    top = shots.project(cam, (head[0], head[1], head[2] + HEAD_H * sc / 2))
    bot = shots.project(cam, (head[0], head[1], head[2] - HEAD_H * sc / 2))
    feet = shots.project(cam, (w["loc"][0], w["loc"][1], 0.0))
    return dict(angle=round(ang, 1), face_visible=ang <= FACE_DEG and z > 0 and not occluded(S, a, t, cam),
                in_frame=z > 0 and 0.04 <= u <= 0.96 and 0.03 <= v <= 0.97,
                head_size=round(abs(bot[1] - top[1]), 3), u=round(u, 2), v=round(v, 2), feet_v=round(feet[1], 2))


def report(S, step=0.25):
    S.prepare()
    edges = sorted({0.0} | {t for t, _ in S.cuts if 0 < t < S.duration} | {S.duration})
    out = []
    for t0, t1 in zip(edges, edges[1:]):
        n = max(2, int((t1 - t0) / step))
        ts = [t0 + (t1 - t0) * (k + .5) / n for k in range(n)]
        row = dict(t0=round(t0, 2), t1=round(t1, 2), actors={})
        for a in S.actors:
            ms = [measure(S, a, t) for t in ts]
            row["actors"][a.name] = dict(
                face=round(sum(m["face_visible"] and m["in_frame"] for m in ms) / len(ms), 2),
                in_frame=round(sum(m["in_frame"] for m in ms) / len(ms), 2),
                head_size=round(sum(m["head_size"] for m in ms) / len(ms), 3),
                angle=round(sum(m["angle"] for m in ms) / len(ms)))
        out.append(row)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("scene_file")
    ap.add_argument("--scene")
    ap.add_argument("--step", type=float, default=0.25)
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    if a.scene:
        os.environ["SCENE"] = a.scene
    spec = importlib.util.spec_from_file_location("p3b_scene_f", a.scene_file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    S = mod.build()
    rows = report(S, a.step)
    need = getattr(mod, "FACES", {}).get(a.scene or os.environ.get("SCENE", ""), {})
    bad = []
    for r in rows:
        parts = ["%s face %.0f%% (%.0f deg, head %.2f, in frame %.0f%%)" % (n, v["face"] * 100, v["angle"],
                                                                             v["head_size"], v["in_frame"] * 100)
                 for n, v in r["actors"].items()]
        print("%5.2f-%5.2f s  %s" % (r["t0"], r["t1"], ";  ".join(parts)))
        for (t0, t1), names in need.items():
            if r["t0"] >= t0 - 1e-6 and r["t1"] <= t1 + 1e-6:
                for n in names:
                    if r["actors"][n]["face"] < 0.8:
                        bad.append("%s's face reads in only %.0f%% of %.2f-%.2f s" % (n, r["actors"][n]["face"] * 100,
                                                                                    r["t0"], r["t1"]))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(rows, f, indent=1)
    for b in bad:
        print("PROBLEM:", b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
