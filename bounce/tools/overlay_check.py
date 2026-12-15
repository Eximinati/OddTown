"""Things drawn in front of the story: System windows and hand-held items. Run by `make_video.py check`.

    msgs = check(S)          # S = an anim.Scene built by story.build(i)

  WINDOW  a System window covers a face, is cut off by the frame, is read from behind, is too small, is never seen,
          or sits on top of another window
  HELD    something in a character's hand hides over 30% of someone's face for 3 frames or more. A deliberate sip or bite: add
          "face_cover_ok": {"nora": "she drinks"} to the beat (check prints it so the user sees it).
          Long thin things (sword, staff, spear) are not judged: a straight box cannot measure a diagonal pole, so look at those frames
"""
import ast
import functools
import json
import math
import os

import anim
import propinfo
import syswin
from bounce.core import styles

FPS = 24
MIN_RUN = 3                  # frames in a row before it is a problem (shorter is not seen)


def _rect(points):
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)


def _overlap(a, b):
    return max(0.0, min(a[2], b[2]) - max(a[0], b[0])) * max(0.0, min(a[3], b[3]) - max(a[1], b[1]))


def _faces(S, t, cam):
    """Screen rectangles of the faces the camera can see: [(name, rect, depth)]."""
    out = []
    for a in S.actors:
        if getattr(a, "extra", False) or not a.visible_at(t):
            continue
        head = a.bounds(t)["head"]
        x, y, d = syswin.project(cam, head)
        if d <= 0.8:
            continue
        fx, fy = a.forward(t)
        to = (cam["pos"][0] - head[0], cam["pos"][1] - head[1])
        if (fx * to[0] + fy * to[1]) / (math.hypot(*to) or 1.0) < 0.25:
            continue                                                     # back or side of the head: nothing to hide
        r = 0.55 / (2 * math.tan(math.radians(cam["fov"]) / 2) * d)
        if abs(x) < syswin.aspect() / 2 and abs(y) < 0.5:
            out.append((a.name, (x - r, y - r, x + r, y + r), d))
    return out


def _window(S, p, t):
    """-> dict(rect, depth, cam, behind, cut) of one window at time t, or None if it is not in the picture."""
    wu, above, below = syswin.extents(p["text"], p.get("style"))
    if syswin.is_screen(p):
        g = syswin.layout(S, p, t)
        if g is None:
            return None
        rect = (g["x"] - wu * g["s"] / 2, g["y"] - below * g["s"], g["x"] + wu * g["s"] / 2, g["y"] + above * g["s"])
        return dict(rect=rect, depth=g["d"], cam=g["cam"], behind=False, cut=False)
    cam = S.camera_at(t).sample(t)
    x, y, z = p["pos"]
    sz = p.get("size", 1.0)
    yaw = math.radians(float(p.get("yaw", 0.0)))
    side, front = (math.cos(yaw), math.sin(yaw)), (-math.sin(yaw), math.cos(yaw))
    corners = [syswin.project(cam, (x + i * wu * sz / 2 * side[0], y + i * wu * sz / 2 * side[1], z + k))
               for i in (-1, 1) for k in (-below * sz, above * sz)]
    if any(c[2] <= 0.1 for c in corners):
        return None
    rect = _rect(corners)
    to = (cam["pos"][0] - x, cam["pos"][1] - y)
    half = syswin.aspect() / 2
    if rect[2] < -half or rect[0] > half or rect[3] < -0.5 or rect[1] > 0.5:
        return None
    return dict(rect=rect, depth=syswin.project(cam, (x, y, z))[2], cam=cam,
                behind=(front[0] * to[0] + front[1] * to[1]) / (math.hypot(*to) or 1.0) < 0.15,
                cut=rect[0] < -half - 0.012 or rect[2] > half + 0.012 or rect[3] > 0.51 or rect[1] < -0.51)


def _windows(S):
    return [p for p in S.props if p.get("kind") == "sign" and (p.get("style") in syswin.STYLES or syswin.is_screen(p))]


def window_problems(S):
    wins = _windows(S)
    n = int(round(S.duration * FPS))
    runs, worst, msgs = {}, {}, []
    seen = {id(p): [0, 0] for p in wins}                                 # [frames on, frames it should be on]

    def hit(key, on, i, message):                     # MIN_RUN frames in a row, not just that many in total
        count, last = runs.get(key, (0, -9))
        if on:
            count = count + 1 if last == i - 1 else 1
            runs[key] = (count, i)
            if count >= MIN_RUN and key not in worst:
                worst[key] = message.replace("@T@", "%.2f" % ((i - MIN_RUN + 1) / FPS))
        else:
            runs[key] = (0, last)

    for i in range(n):
        t = i / FPS
        now = {}
        for p in wins:
            if not syswin.shown(p, t):
                continue
            seen[id(p)][1] += 1
            g = _window(S, p, t)
            label = str(p["text"]).replace("\n", " / ")
            if g is not None:
                seen[id(p)][0] += 1
                now[id(p)] = (label, g)
            settled = t - float(p.get("show", 0.0)) > 0.35
            hit((id(p), "behind"), bool(g and g["behind"]), i,
                "WINDOW \"%s\" is read from behind at @T@s: use \"follow\" or \"hud\", or set \"yaw\"" % label)
            hit((id(p), "cut"), bool(g and g["cut"] and settled), i,
                "WINDOW \"%s\" is cut off by the frame at @T@s: use \"follow\" or \"hud\"" % label)
            hit((id(p), "tiny"), bool(g and g["rect"][3] - g["rect"][1] < 0.045), i,
                "WINDOW \"%s\" is too small to read at @T@s: bring it closer or make it bigger" % label)
            adrift = False
            if g and p.get("follow"):                       # pushed aside by the frame edge: it reads as somebody else's
                who = next(a for a in S.actors if a.name == p["follow"])
                head_x = syswin.project(g["cam"], who.bounds(t)["head"])[0]
                adrift = abs((g["rect"][0] + g["rect"][2]) / 2 - head_x) > 0.3 * (g["rect"][2] - g["rect"][0])
            hit((id(p), "adrift"), bool(adrift and settled), i,
                "WINDOW \"%s\" is not over %s's head at @T@s (they are at the edge of the picture): frame them fully"
                % (label, p.get("follow")))
            for name, face, depth in (_faces(S, t, g["cam"]) if g else []):
                area = (face[2] - face[0]) * (face[3] - face[1])
                hit((id(p), "face", name), settled and g["depth"] < depth and _overlap(g["rect"], face) > 0.25 * area, i,
                    "WINDOW \"%s\" covers %s's face at @T@s: use a wider shot (more room above the head)" % (label, name))
        ids = sorted(now)
        for k, a in enumerate(ids):
            for b in ids[k + 1:]:
                ra, rb = now[a][1]["rect"], now[b][1]["rect"]
                small = min((ra[2] - ra[0]) * (ra[3] - ra[1]), (rb[2] - rb[0]) * (rb[3] - rb[1]))
                hit((a, "stack", b), _overlap(ra, rb) > 0.2 * small, i,
                    "WINDOW \"%s\" sits on top of \"%s\" at @T@s: show them one after the other" % (now[a][0], now[b][0]))
    msgs += list(worst.values())
    for p in wins:
        on, due = seen[id(p)]
        if due >= 6 and on < 0.5 * due:
            msgs.append("WINDOW \"%s\" is out of the picture for most of its time: show it in a shot that has %s"
                        % (str(p["text"]).replace("\n", " / "), p.get("follow") or "room for it"))
    return msgs


# the jointed storybook bodies keep their own arm lengths in the Blender builders: style prefix -> (file, dict name)
_JOINTED = {"s01": ("style01_blocky", "DIMS"), "s03": ("style03_fantasy", "DIMS"), "s04": ("style04_robot", "DIMS"),
            "s05": ("style05_hero", "DIMS"), "s06": ("style06_hero", "DIMS"), "s08": ("murim_cast", None)}
_HEAD_Z = 4.58                   # blender/jointed_rig.py scales every design so its head sits here


@functools.lru_cache(maxsize=None)
def rig_dims(avatar):
    """Arm and body lengths in studs of a jointed character ("s08:mei"), or None for a block character.
    Read from the builder's own `NAME = dict(...)`, so the check cannot drift from what is drawn."""
    parsed = styles.parse(avatar)
    if not parsed or parsed[0] not in _JOINTED:
        return None
    with open(styles.record_path(avatar), encoding="utf-8") as fh:
        if not str(json.load(fh).get("body", {}).get("rig", "")).startswith("jointed"):
            return None
    module, name = _JOINTED[parsed[0]]
    name = name or parsed[1].upper()
    with open(os.path.join(styles.ROOT, "blender", module + ".py"), encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(x, "id", None) == name for x in node.targets):
            d = {kw.arg: ast.literal_eval(kw.value) for kw in node.value.keywords}
            k = _HEAD_Z / (d["thigh"] + d["shin"] + d["torso"] + d["neck"] + d["head_half"])
            return dict({key: value * k for key, value in d.items()}, k=k)
    raise ValueError("no %s = dict(...) in blender/%s.py for %s" % (name, module, avatar))


def item_corners(a, item, t):
    """World corners of a library item in actor a's right hand, placed the way blender_render grips it."""
    w = a.world(t)
    eul = w["eul"]
    torso = anim._euler(eul["Torso"])
    arm = anim._mm(torso, anim.joint_matrix("Right Arm", eul["Right Arm"]))
    d = rig_dims(a.avatar)
    if d:                                                       # elbow bends by itself, as blender/jointed_rig.py
        centre_z = d["thigh"] + d["shin"] + d["torso"] / 2
        pivot = anim._mv(torso, (d["shoulder_x"], 0.0, d["torso"] / 2 - d["shoulder_drop"]))
        elbow = anim._mv(arm, (0.0, 0.0, -d["upper"]))
        swing = a.value("rarm.swing", t)
        bend = (8.0 + 0.22 * max(0.0, min(swing, 120.0)) if swing < 140.0 else 10.0) + a.value("rarm.bend", t)
        hand = anim._mm(arm, anim._mm(anim._rz(math.radians(a.value("rarm.fold", t))), anim._rx(math.radians(bend))))
        grip = anim._mv(hand, (0.0, 0.0, -(d["fore"] - 0.16 * d["k"]) + 0.8))
        origin = [pivot[i] + elbow[i] + grip[i] for i in range(3)]
    else:                                                       # block arm: the hand mesh's origin is its centre
        centre_z = anim.TORSO_H
        pivot = anim._mv(torso, anim.PARTS["Right Arm"][0])
        off = anim._mv(arm, (0.5, 0.0, -0.5))
        origin = [pivot[i] + off[i] for i in range(3)]
        hand = arm
    loc, rot = propinfo.grip(item)
    rot = propinfo.PROPS.get(item, {}).get("grip_rot", rot)            # as blender_render: the item's own way of being held
    turn = anim._euler([math.radians(v) for v in rot])
    size = propinfo.PROPS.get(item, {}).get("size", (0.5, 0.5, 0.5))
    # a long thin item (sword, staff, spear) is measured by its core: its whole box would flag a pole crossing a face
    order = sorted(size)
    thin = 0.35 if order[2] / max(order[1], 0.01) >= 3.0 else 1.0
    longest = size.index(order[2])
    half = [size[a] / 2 * (1.0 if a == longest or thin == 1.0 else thin) for a in range(3)]
    centre = (0.0, 0.0, size[2] / 2)                                      # prop origin: bottom centre
    c, s = math.cos(w["yaw"]), math.sin(w["yaw"])
    out = []
    for i in (-1, 1):
        for j in (-1, 1):
            for k in (-1, 1):
                local = anim._mv(turn, (centre[0] + i * half[0], centre[1] + j * half[1], centre[2] + k * half[2]))
                v = anim._mv(hand, (loc[0] + local[0], loc[1] + local[1], loc[2] + local[2]))
                px, py, pz = origin[0] + v[0], origin[1] + v[1], origin[2] + v[2] + centre_z
                out.append((w["loc"][0] + px * c - py * s, w["loc"][1] + px * s + py * c, w["loc"][2] + pz))
    return out


FACE_HIDDEN = 0.30


def _long_thin(item):
    order = sorted(propinfo.PROPS.get(item, {}).get("size", (0.5, 0.5, 0.5)))
    return order[2] / max(order[1], 0.01) >= 3.0


def held_problems(S):
    msgs = []
    n = int(round(S.duration * FPS))
    allowed = getattr(S, "face_cover_ok", None) or {}
    for a in S.actors:
        for item, t0, t1 in getattr(a, "held", None) or []:
            if a.name in allowed:                                          # the beat says this is on purpose
                continue
            if item in ("phone", "camera"):                              # a selfie or a photo covers the face on purpose
                continue
            if _long_thin(item):
                continue
            try:
                rig_dims(a.avatar)
            except (OSError, ValueError, KeyError, AttributeError, SyntaxError, TypeError) as why:
                msgs.append("HELD: could not measure %s's arm (%s): look at the frames where they hold the %s" % (a.name, why, item))
                continue
            runs, told = {}, set()
            for i in range(max(0, int(t0 * FPS)), min(n, int(t1 * FPS) + 1)):
                t = i / FPS
                if not a.visible_at(t):
                    continue
                cam = S.camera_at(t).sample(t)
                pts = [syswin.project(cam, q) for q in item_corners(a, item, t)]
                near, box = min(p[2] for p in pts), _rect(pts)
                for name, face, depth in _faces(S, t, cam):              # the holder's face, or anyone's behind it
                    area = (face[2] - face[0]) * (face[3] - face[1])
                    hidden = near < depth and _overlap(box, face) > FACE_HIDDEN * area      # a mug at the mouth is flagged too: say "face_cover_ok" in the beat if it is on purpose
                    count, last = runs.get(name, (0, -9))
                    count = (count + 1 if last == i - 1 else 1) if hidden else 0
                    runs[name] = (count, i if hidden else last)
                    if count >= MIN_RUN and name not in told:
                        told.add(name)
                        msgs.append("HELD: the %s in %s's hand covers %s's face at %.2fs: hold it lower "
                                    "(\"arm\": \"down\", then a pose) or move the camera. This is a rough box: look at the frame, and if the face is clear "
                                    "or it is on purpose, add \"face_cover_ok\": {\"%s\": \"why\"} to the beat"
                                    % (item, a.name, name, (i - MIN_RUN + 1) / FPS, a.name))
    return msgs


def check(S):
    S.prepare()
    return window_problems(S) + held_problems(S)
