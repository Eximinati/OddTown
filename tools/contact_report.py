"""Check a scene's physical contacts frame by frame, without rendering (Phase 3B).

    python tools/contact_report.py bounce/scenes/p3b_interactions.py [--scene hug] [--fps 24] [--json out.json]

For every contact constraint (bounce/core/contact.py) at full weight: the largest and mean distance between the hand
(or foot) and its target, and the deepest penetration into a box it must avoid. For every actor: frames whose lowest
body point is off the floor while ground contact is on (floating) or below it (sinking), and frames where a forearm
passes through the actor's own torso. Distances in studs; a hand is about 0.4 studs across.
"""
import argparse
import importlib.util
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "bounce", d) for d in ("core", "moves", "camera")]
import anim  # noqa: E402
import contact as C  # noqa: E402

HAND_OK = 0.25          # a contact closer than this reads as touching (half a hand)


def load(path, scene=None):
    if scene:
        os.environ["SCENE"] = scene
    spec = importlib.util.spec_from_file_location("scene_under_test", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.build()


def report(S, fps=24):
    data = S.bake(fps)
    out = {"scene": S.name, "frames": len(data["frames"]), "contacts": {}, "actors": {}}
    for a in S.actors:
        log = getattr(a, "contact_log", {}) or {}
        by = {}
        for (t, name), (dist, pen, k) in log.items():
            e = by.setdefault(name, dict(full=0, max_dist=0.0, sum_dist=0.0, max_pen=0.0))
            e["max_pen"] = max(e["max_pen"], pen)
            if dist is not None:
                e["full"] += 1
                e["max_dist"] = max(e["max_dist"], dist)
                e["sum_dist"] += dist
        for name, e in by.items():
            e["mean_dist"] = round(e.pop("sum_dist") / e["full"], 4) if e["full"] else None
            e["touching"] = e["full"] > 0 and e["max_dist"] <= HAND_OK
            out["contacts"]["%s / %s" % (a.name, name)] = e
        floating = sinking = through = 0
        for i in range(len(data["frames"])):
            t = i / fps
            w = a.world(t)
            if w["pose"]["root.ground"] >= 0.999:
                low = anim.lowest_point(w["eul"], segmented=a.jointed) + w["loc"][2]
                floating += low > 0.03
                sinking += low < -0.03
            if a.jointed:
                box = ((0.0, 0.0, anim.TORSO_H), [tuple(r) for r in zip(*anim._euler(w["eul"]["Torso"]))], (0.95, 0.45, 0.95))
                for limb in ("Left Arm", "Right Arm"):
                    _, pts = C._segment_points(w["eul"], limb)
                    if any(C._penetration(p, box) > 0.05 for p in pts[1::2]):
                        through += 1
                        break
        out["actors"][a.name] = dict(floating_frames=floating, sinking_frames=sinking, forearm_through_own_torso=through)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("scene_file")
    ap.add_argument("--scene")
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    r = report(load(a.scene_file, a.scene), a.fps)
    text = json.dumps(r, indent=1)
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            f.write(text)
    print(text)
    bad = [k for k, e in r["contacts"].items() if not e["touching"]]
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
