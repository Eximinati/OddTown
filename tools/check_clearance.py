"""Does any actor's body sweep through classroom furniture?  (make_video check only tests actor against actor.)

    python tools/check_clearance.py [clip] [--png renders/phase_1a/classroom/clearance_paths.png]

Every baked frame: torso footprint (2.0 x 1.0 studs, turned with the actor) and the wider arm footprint
(3.96 x 1.0) are tested against the "obstacles" in bounce/render/setlib/classroom.json. A torso hit is a failure;
an arm-only hit is a warning (arms are often raised or swung clear).
"""
import argparse
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SET = os.path.join(ROOT, "bounce", "render", "setlib", "classroom.json")
ROOM_X, ROOM_Y = (-10.8, 10.8), (-9.8, 9.8)


def corners(x, y, yaw, w, d):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return [(x + c * i * w / 2 - s * j * d / 2, y + s * i * w / 2 + c * j * d / 2)
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def overlap(poly, box_x, box_y):
    """Penetration depth of a convex quad and an axis-aligned rectangle (separating axis test), 0 if apart."""
    rect = [(box_x[0], box_y[0]), (box_x[1], box_y[0]), (box_x[1], box_y[1]), (box_x[0], box_y[1])]
    axes = [(1.0, 0.0), (0.0, 1.0)]
    for a, b in ((poly[0], poly[1]), (poly[1], poly[2])):
        n = math.hypot(b[0] - a[0], b[1] - a[1])
        axes.append((-(b[1] - a[1]) / n, (b[0] - a[0]) / n))
    depth = float("inf")
    for ax, ay in axes:
        p = [ax * x + ay * y for x, y in poly]
        q = [ax * x + ay * y for x, y in rect]
        d = min(max(p) - min(q), max(q) - min(p))
        if d <= 0:
            return 0.0
        depth = min(depth, d)
    return depth


def sweep(clip, fps=12, tolerance=0.12):
    """-> (paths {beat: {actor: [(x, y)]}}, failures, warnings)."""
    sys.path[:0] = [os.path.join(ROOT, "bounce", d) for d in ("tools", "core", "moves", "camera")]
    import plan_story
    with open(SET, encoding="utf-8") as f:
        obstacles = json.load(f)["obstacles"]
    _, segments, _, build = plan_story.load(os.path.join(ROOT, "bounce", "clips", clip))
    paths, fails, warns = {}, {}, {}
    for i in range(len(segments)):
        scene = build(i)
        data = scene.bake(fps)
        cast = {a.name for a in scene.actors if not getattr(a, "extra", False) and not a.name.startswith("_")}
        for k, frame in enumerate(data["frames"]):
            for name, a in frame["actors"].items():
                if name not in cast or not a.get("vis", True):
                    continue
                x, y, z = a["loc"]
                yaw = math.degrees(a["yaw"])
                paths.setdefault(i, {}).setdefault(name, []).append((x, y))
                if not (ROOM_X[0] < x < ROOM_X[1] and ROOM_Y[0] < y < ROOM_Y[1]):
                    warns.setdefault((i, name, "outside the room"), k / fps)
                for ob in obstacles:
                    if z >= ob["h"]:                        # flying or standing above it
                        continue
                    if overlap(corners(x, y, yaw, 2.0, 1.0), ob["x"], ob["y"]) > tolerance:
                        fails.setdefault((i, name, ob["id"]), k / fps)
                    elif overlap(corners(x, y, yaw, 3.96, 1.0), ob["x"], ob["y"]) > tolerance:
                        warns.setdefault((i, name, ob["id"]), k / fps)
    return paths, fails, warns


def draw(paths, png):
    from PIL import Image, ImageDraw
    with open(SET, encoding="utf-8") as f:
        obstacles = json.load(f)["obstacles"]
    s, pad = 40, 30
    img = Image.new("RGB", (int(23 * s), int(21 * s)), "#1d1f24")
    d = ImageDraw.Draw(img)
    # picture coordinates as the story camera sees it from above: +x on the left, teaching wall at the top
    pt = lambda x, y: (pad + (11.0 - x) * s, pad + (y + 10.0) * s)
    d.rectangle([pt(ROOM_X[1], ROOM_Y[0]), pt(ROOM_X[0], ROOM_Y[1])], outline="#8a8f99", width=3)
    d.line([pt(4.8, -9.8), pt(-4.8, -9.8)], fill="#4ade80", width=8)
    for ob in obstacles:
        d.rectangle([pt(ob["x"][1], ob["y"][0]), pt(ob["x"][0], ob["y"][1])], outline="#c9a66b", width=2)
        d.text(pt(ob["x"][1] - 0.1, ob["y"][0] + 0.1), ob["id"], fill="#c9a66b")
    colours = {"kai": "#dca128", "nora": "#a97fd0", "teacher": "#e0636f"}
    for beat, actors in paths.items():
        for name, pts in actors.items():
            col = colours.get(name, "#ffffff")
            q = [pt(*p) for p in pts]
            if len(q) > 1:
                d.line(q, fill=col, width=3)
            d.ellipse([q[0][0] - 6, q[0][1] - 6, q[0][0] + 6, q[0][1] + 6], outline=col, width=2)
            d.text((q[0][0] + 8, q[0][1] - 6), "%s b%d" % (name, beat), fill=col)
    os.makedirs(os.path.dirname(png), exist_ok=True)
    img.save(png)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clip", nargs="?", default="blackboard_s02")
    ap.add_argument("--png")
    args = ap.parse_args()
    paths, fails, warns = sweep(args.clip)
    for (beat, name, what), t in sorted(fails.items()):
        print("FAIL beat %d: %s body is inside %s at %.2fs" % (beat, name, what, t))
    for (beat, name, what), t in sorted(warns.items()):
        print("warn beat %d: %s arm reaches %s at %.2fs" % (beat, name, what, t))
    print("%d failure(s), %d warning(s)" % (len(fails), len(warns)))
    if args.png:
        draw(paths, os.path.join(ROOT, args.png))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
