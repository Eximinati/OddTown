"""Automatic staging: plan.json (beats: line, place, marks, actions, optional shots) -> animated segments.

A clip folder with plan.json gets this story.py (make_video.py writes it):

    import os, sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
    import plan_story
    FPS, SEGMENTS, frames_of, build = plan_story.load(os.path.dirname(os.path.abspath(__file__)))

plan.json
{
  "cast": {"leo": "red", "mia": "mia"},                 role -> avatar (assets/avatars_classic/<avatar> preferred)
  "beats": [
    {"text": "In this world, when you fall for someone, you literally fall.",   exact script words, in order
     "set": "school_front",                                                     render/sets.py, sets_school, setlib
     "place": {"leo": [-7, 0.5, -90], "mia": [9, -1.5, 90]},                    x, y, yaw (yaw 0 faces the camera +y)
     "signs": [{"text": "Lv. 1", "follow": "leo"},            System window above a head ("hud": true = top of screen)
               {"text": "3 DAYS", "pos": [0, -2, 6]}],        a sign standing in the world
     "do": [{"who": "leo", "do": "run", "to": [-0.5, 0.5], "at": "w0"},
            {"who": "leo", "do": "face", "face": "love", "at": "w5"},
            {"who": "leo", "do": "fall", "at": "w9"}],                          fall: the IMPACT lands at that word
     "shots": [{"at": "w0", "on": "leo", "size": "medium", "height": "chest", "az": 45, "follow": true}],  optional
     "life": [4, 2],            extras: walkers, idle groups (default from the set; [0, 0] = nobody)
     "bus": "w2",               a school bus passes behind (school_front)
     "sfx": [["sparkle", "w5", 0.5]],
     "look": "hall_night"}      optional look override
  ]
}

"at": "wN" = start of the beat's N-th word (0-based), "wN+0.3" / "wN-0.2" offsets, or seconds from the beat start.
Verbs: walk run scurry carry (to [x,y], "stop": false keeps walking), fall (face, direction), fall_back,
drop (height: falls out of the sky, impact at "at"), sink (to/by, slam), pop (out of the floor), slide (dist, after a fall), backwards (dist, dur), get_up,
help_up (target), jump (dx, dy, height), hop, pose (pose, face), look (turn, nod), nod, shock, wave (side),
point (xy), face (face), turn (yaw), alive (until), hide, show, sfx (name, gain), hold (item), sit (on: a seat, floor, or
another character's name = their lap / on top of them when they lie), stand,
struggle, trim, push_lamp (until), dragged/pull (to, dur), count (points, until), lie, sleep (on: bed), eat (item, until), ride (to, until), give (to, item). See STORY_PIPELINE "Using the set".
Actors with no actions in a beat stay alive (breathing). Shots: omitted -> automatic coverage (a cut every
<= 2.2 s, size/angle variety, follow on walkers, a low kick shot on every fall, a punch on reactions).
"""
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera")]
import anim  # noqa: E402
import walk as W  # noqa: E402
import jump as J  # noqa: E402
import fall as FL  # noqa: E402
import sit as SI  # noqa: E402
import act as A  # noqa: E402
import shots as C  # noqa: E402
import cine  # noqa: E402
import crowd  # noqa: E402
import setinfo  # noqa: E402
import propinfo  # noqa: E402
import syswin
import use as U  # noqa: E402
import face_state  # noqa: E402
import styles  # noqa: E402
import persona  # noqa: E402
import story_acts  # noqa: E402

F = anim.F30
FPS = 24
# neighbours differ by 30+ degrees (no jump cuts) and none goes behind the subject (the 180 degree line)
AUTO = [("medium", "chest", 35), ("wide", "chest", -30), ("close", "chest", 5), ("medium", "high", 45),
        ("medium", "ground", -35), ("wide", "high", 50), ("close", "chest", -40)]
AUTO_MOVES = ("push", "orbit", "crane", "push", "pull")      # the camera travels on every cut: that is what reads as 3D
PASSIVE = ("face", "look", "gaze", "say", "sfx", "nod", "alive", "accent")


# acting 2: what a face does to the body when the plan says nothing else. In place: nobody walks anywhere for a feeling.
FEELING_POSES = (("shock|terr|surpris|panic|scream|fluster", "recoil"), ("scared|afraid", "cower"),
                 ("cry|sob|teary", "wipe_eyes"), ("sad|tired", "slump"), ("worried|nervous", "guard_chest"),
                 ("shy|blush|embarrass|cooked", "shy"), ("disgust", "yuck"), ("angry|furious|annoyed|determined", "fists"),
                 ("confident", "proud"), ("smug|smirk|relieved", "hips"), ("confused", "shrug"),
                 ("curious|suspicious", "lean_inspect"))


def acting2(p, clip):
    """New videos act in place and are held to the direction check. Plans from before 2026-12-17 keep how they were drawn."""
    if isinstance(p.get("acting"), int):
        return p["acting"] >= 2
    try:
        with open(os.path.join(clip, "project.json"), encoding="utf8") as f:
            return json.load(f).get("bible_required") is True
    except (OSError, ValueError, AttributeError):
        return False


def auto_body(b, v2=False):
    """beat["do"] plus a whole-body reaction for every actor whose only direction is their face or voice.
    Turn off with "auto_body": false on the beat. v2: a pose in place; v1 (older videos): a step, often backwards."""
    do = list(b.get("do") or [])
    if b.get("auto_body") is False or re.search(r"\b(sat|sits?|sitting|froze|freezes|frozen|(perfectly|stood|held) still|lay|lying|asleep)\b",
                                                str(b.get("text") or "").lower()):     # the line says they hold still
        return do
    place = b.get("place") or {}
    skip = {d["who"] for d in do if "who" in d and d.get("do") not in PASSIVE}
    skip |= {d[k] for d in do for k in ("to", "target", "on") if isinstance(d.get(k), str)}      # hugged, lifted, ...
    skip |= set(b.get("flying") or {}) | {n for n, pl in place.items() if pl and len(pl) > 3 and pl[3]}
    skip |= {x for c in b.get("contacts") or [] for x in c[:2]}
    added, done = [], set()
    for d in do:
        who = d.get("who")
        if d.get("do") != "face" or who in skip or who in done or d.get("face") in ("neutral", "sleep"):
            continue
        done.add(who)
        face, at = str(d.get("face")), d.get("at", 0.0)

        def crowded(px, py, room):
            return any(math.hypot(px - o[0], py - o[1]) < room for n, o in place.items() if n != who and o)

        def step(dist, dur):     # along the actor's own facing (+ = back): they never turn their back to the lens
            x, y, yaw = ((list(place.get(who) or []) + [0.0, 0.0, 0.0])[:3])
            to = (x + math.sin(math.radians(yaw)) * dist, y - math.cos(math.radians(yaw)) * dist)
            if crowded(to[0], to[1], 4.0):
                return None                                                     # no room to step
            return {"who": who, "do": "backwards", "dist": dist, "dur": dur, "at": at}

        if v2 and not re.search("happy|joy|love|excited|laugh|starry|grin", face):
            name = next((p for pat, p in FEELING_POSES if re.search(pat, face)), None)
            if name:
                added.append({"who": who, "do": "pose", "pose": name, "at": at})
            continue
        if re.search("shock|terr|surpris|panic|scream|fluster", face):
            added.append(step(1.6, 0.45))
        elif re.search("cry|sad|sob|teary|scared|worried|afraid|nervous|shy|blush|cooked", face):
            added.append(step(0.9, 0.9))
        elif re.search("angry|furious|determined|annoyed", face):
            added.append(step(-1.5, 0.6))
        elif re.search("happy|joy|love|excited|laugh|starry|grin", face):
            x, y = (list(place.get(who) or []) + [0.0, 0.0])[:2]
            if not crowded(x, y, 5.0):                                          # a hop flings the arms out
                added.append({"who": who, "do": "hop", "at": at})
        else:                    # thinking, smug, confused...: a real shift of weight
            added.append(step(-0.8, 0.7))
    return [d for d in added if d] + do                                    # added first: the plan's own face keys win at the same time


def _words(text):
    return [w for w in text.split() if w.strip()]


def _norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower())


class Plan:
    def __init__(self, clip):
        self.clip = clip
        with open(os.path.join(clip, "plan.json"), encoding="utf8") as f:
            self.p = json.load(f)
        tp = os.path.join(clip, "timings.json")
        self.tm = None
        if os.path.exists(tp):
            with open(tp, encoding="utf8") as f:
                self.tm = json.load(f)
        self._time_beats()

    def _time_beats(self):
        beats = self.p["beats"]
        if self.tm:
            words, times = self.tm["words"], self.tm["times"]
            dur = self.tm["duration"]
        else:                                    # no voice yet: 2.6 words per second placeholder timing
            words = [w for b in beats for w in _words(b["text"])]
            times = [[i / 2.6, (i + 1) / 2.6] for i in range(len(words))]
            dur = len(words) / 2.6 + 0.5
        k = 0
        for b in beats:
            bw = _words(b["text"])
            b["_wt"] = []
            for w in bw:
                # tolerate small mismatches: search forward a few words for the same word
                j = k
                while j < min(len(words), k + 4) and _norm(words[j]) != _norm(w):
                    j += 1
                if j >= len(words) or _norm(words[j]) != _norm(w):
                    j = min(k, len(words) - 1)
                b["_wt"].append(times[j][0])
                k = j + 1
        for i, b in enumerate(beats):
            t0 = 0.0 if i == 0 else b["_wt"][0]
            t1 = beats[i + 1]["_wt"][0] if i + 1 < len(beats) else dur
            b["_t0"], b["_t1"] = t0, t1
        self.duration = dur

    def segments(self):
        return [("b%02d" % i, b["_t0"], b["_t1"], b.get("set", "baseplate"), None) for i, b in enumerate(self.p["beats"])]


def frames_of(t0, t1):
    return int(round(t0 * FPS)), int(round(t1 * FPS))


def _at(b, v, T0):
    """'wN[+-x]' or seconds-from-beat-start -> segment-local seconds."""
    if isinstance(v, (int, float)):
        return max(0.0, b["_t0"] - T0 + v)
    m = re.match(r"w(\d+)\s*([+-]\s*[\d.]+)?$", str(v).strip())
    if not m:
        return max(0.0, b["_t0"] - T0)
    i = min(int(m.group(1)), len(b["_wt"]) - 1)
    off = float(m.group(2).replace(" ", "")) if m.group(2) else 0.0
    return max(0.0, b["_wt"][i] - T0 + off)


# ------------------------------------------------------------------ story helpers (segment-local times)

def fall_now(S, a, t, face="love", direction=1):
    t0 = t - 5 * F
    if face:
        a.face(t0 - F, face)
    W.release(a, t0 - F)
    FL.trip_fall(a, t0, direction=direction, scene=S)


def drop_from(a, s, e, h):
    @a.layer
    def fn(actor, t):
        if t <= s:
            return {"root.z": h}
        if t >= e:
            return {}
        u = (t - s) / (e - s)
        return {"root.z": h * (1 - u * u)}


def slide(a, s, dist, dur=0.45):
    @a.layer
    def fn(actor, t):
        if t <= s:
            return {}
        u = min(1.0, (t - s) / dur)
        d = dist * (1 - (1 - u) ** 3)
        yaw = math.radians(actor.value("root.yaw", t))
        return {"root.x": -math.sin(yaw) * d, "root.y": math.cos(yaw) * d}


def backwards(a, s, e, dist):
    yaw = math.radians(a.value("root.yaw", s))
    x0, y0 = a.value("root.x", s), a.value("root.y", s)
    a.hold(s, ["root.x", "root.y"])
    a.ch["root.x"].key(e, x0 + math.sin(yaw) * dist, "linear")
    a.ch["root.y"].key(e, y0 - math.cos(yaw) * dist, "linear")

    @a.layer
    def fn(actor, t):
        if t < s or t > e:
            return {}
        k = math.sin(2 * math.pi * (t - s) / (10 * F))
        return {"lleg.swing": 26 * k, "rleg.swing": -26 * k, "larm.swing": -22 * k, "rarm.swing": 22 * k,
                "root.z": 0.05 * abs(k), "torso.pitch": -6}


def reach_down(a, t):
    W.release(a, t - F)
    A.pose(a, t, {"torso.pitch": 42, "head.nod": 18, "rarm.swing": 75, "larm.swing": 20, "rarm.raise": 6}, dur=2 * F)


def straighten(a, t, face=None):
    A.pose(a, t, {"torso.pitch": 0, "head.nod": 0, "rarm.swing": 0, "larm.swing": 0, "rarm.raise": 0}, dur=2 * F,
           face=face)


def bus_pass(S, t_mid, y=-9.5, speed=42.0, direction=1):
    span = 140.0
    ta, tb = t_mid - span / 2 / speed, t_mid + span / 2 / speed
    yaw = 0.0 if direction > 0 else 180.0
    S.props.append(dict(kind="bus", pos=(-direction * span / 2, y, 0.06), yaw=yaw,
                        path=[(ta, -direction * span / 2, y, yaw), (tb, direction * span / 2, y, yaw)]))
    S.effect(t_mid - 3.0, "sfx", name="bus_pass", gain=0.45)


# ------------------------------------------------------------------ creature props (turkey)

def _turkey_keys(start, legs, pecks, dur, speed=5.5, z0=0.0):
    """Waddle keys: start (t, x, y, yaw); legs [(t, x, y)] walk to each point from t; pecks [t]. Body bobs and
    rocks while walking, a peck pitches the whole bird forward. Keys every 1/12 s."""
    t0, x, y, yaw = start
    plan = []                         # (t_start, t_end, x0, y0, x1, y1)
    cx, cy, ct = x, y, t0
    for (t, x1, y1) in legs:
        ts = max(t, ct)
        d = math.hypot(x1 - cx, y1 - cy)
        plan.append((ts, ts + d / speed, cx, cy, x1, y1))
        cx, cy, ct = x1, y1, ts + d / speed
    keys = []
    n = int(dur * 12) + 1
    yw = yaw
    for i in range(n):
        t = i / 12.0
        px, py, z, rock, moving = x, y, 0.0, 0.0, False
        for (a, b_, x0, y0, x1, y1) in plan:
            if t >= b_:
                px, py = x1, y1
            elif t >= a:
                u = (t - a) / max(1e-6, b_ - a)
                px, py = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
                yw = math.degrees(math.atan2(-(x1 - x0), (y1 - y0)))
                z = 0.18 * abs(math.sin((t - a) * 14))
                rock = 8 * math.sin((t - a) * 14)
                moving = True
                break
        pitch = 0.0
        for pk in pecks:
            if 0 <= t - pk < 0.35:
                pitch = -28 * math.sin(math.pi * (t - pk) / 0.35)
        if not moving and pitch == 0.0:
            z = 0.03 * math.sin(t * 5)
        keys.append((t, px, py, yw + rock, z + z0, pitch))
        x, y = px, py
    return keys


def add_turkeys(S, b, at, actors):
    """beat["turkeys"]: [{"id": "t1", "at": [x, y, yaw] or actor name, "show": "w3" (default 0), "hide": "w9",
    "walk": [["w4", x, y], ...], "pecks": ["w12"], "scale": 1.0}] -> animated turkey props.
    Verbs: {"who": "dad", "do": "turkey", "id": "t1", "at": "w5"} hides the person and pops the turkey in at their
    spot; {"who": "jax", "do": "unturkey", "id": "t1", "at": ...} pops the person back and removes the turkey."""
    out = {}
    for tk in b.get("turkeys", []):
        show = at(tk["show"]) if "show" in tk else 0.0
        if isinstance(tk.get("at"), str) and tk["at"] in actors:
            a = actors[tk["at"]]
            x, y, yaw = a.value("root.x", show), a.value("root.y", show), a.value("root.yaw", show)
        else:
            x, y, yaw = (tk.get("at") or [0, 0, 0])[:3]
        vis = [[0.0, show <= 0.0]]
        if show > 0:
            vis.append([show, True])
        if "hide" in tk:
            vis.append([at(tk["hide"]), False])
        legs = [(at(w[0]), w[1], w[2]) for w in tk.get("walk", [])]
        keys = _turkey_keys((0.0, x, y, yaw), legs, [at(p) for p in tk.get("pecks", [])], S.duration,
                            speed=tk.get("speed", 5.5), z0=tk.get("z", 0.0))
        if tk.get("trail") in actors:                # glued to an actor's path (e.g. the person who poofed)
            src = actors[tk["trail"]]
            keys = [(t, src.value("root.x", t), src.value("root.y", t), src.value("root.yaw", t), z, pt)
                    for (t, _x, _y, _yw, z, pt) in keys]
        # cooties creatures: "z_keys" [["w3", -9], ["w5", 0]] (rise out of the sand / dive), "hover": 0.3 (buzzing
        # bob for fliers), "scale_keys" [["w9", 1], ["w11", 0.2]] (shrink / grow, x the base scale)
        zk = [(at(w), v) for w, v in tk.get("z_keys", [])]
        sk = [(at(w), v) for w, v in tk.get("scale_keys", [])]
        hov = tk.get("hover", 0.0)
        if zk or sk or hov:
            def _lerp(ks, t, dflt):
                if not ks:
                    return dflt
                if t <= ks[0][0]:
                    return ks[0][1]
                for (ta, va), (tb, vb) in zip(ks, ks[1:]):
                    if ta <= t <= tb:
                        u = (t - ta) / max(1e-6, tb - ta)
                        u = u * u * (3 - 2 * u)
                        return va + (vb - va) * u
                return ks[-1][1]
            base = tk.get("scale", 1.0)
            keys = [(t, x_, y_, yw, (_lerp(zk, t, z) if zk else z) + hov * math.sin(t * 2 * math.pi * 1.4), pt,
                     base * _lerp(sk, t, 1.0))
                    for (t, x_, y_, yw, z, pt) in keys]
        flap = tk.get("flap", 2.0 if str(tk.get("style", "")).startswith("iron_dragon") else 7.0)
        S.props.append(dict(kind="turkey", pos=(x, y, 0.0), yaw=yaw, scale=tk.get("scale", 1.0), path=keys,
                            vis=vis, style=tk.get("style", "turkey"), flap=flap))
        out[tk["id"]] = (x, y)
    return out


# ------------------------------------------------------------------ follower crowds

def add_followers(S, b, at, actors, cast, seed):
    """beat["followers"]: [{"leader": "jax", "n": 30, "cols": 5, "gap": 2.0, "row": 2.2, "back": 3.0,
    "leave": "w12", "gait": "walk", "avatars": [...]}] -> extras in a block BEHIND the leader that walk where he
    walks (same start/end, each a beat later), stand idle when he stands, and with "leave" turn around one by one
    and walk away. Formation is built against the leader's heading over the beat."""
    import random
    for k, fd in enumerate(b.get("followers", [])):
        L = actors[fd["leader"]]
        dur = S.duration
        x0, y0 = L.value("root.x", 0.0), L.value("root.y", 0.0)
        x1, y1 = L.value("root.x", dur), L.value("root.y", dur)
        moving = math.hypot(x1 - x0, y1 - y0) > 1.0
        hd = math.radians(L.value("root.yaw", 0.0)) if not moving else math.atan2(-(x1 - x0), (y1 - y0))
        fx, fy = -math.sin(hd), math.cos(hd)           # leader forward
        rx, ry = fy, -fx                               # leader right
        n, cols = fd.get("n", 20), fd.get("cols", 5)
        gap, row, back = fd.get("gap", 2.0), fd.get("row", 2.3), fd.get("back", 3.2)
        rng = random.Random(seed * 31 + k)
        pool = fd.get("avatars") or [a for a in crowd.EXTRAS if a not in set(cast.values())]
        leave = at(fd["leave"]) if "leave" in fd else None
        for i in range(n):
            r, c = i // cols, i % cols
            off_r = (c - (cols - 1) / 2) * gap + rng.uniform(-0.35, 0.35)
            off_b = back + r * row + rng.uniform(-0.3, 0.3)
            sx = x0 - fx * off_b + rx * off_r
            sy = y0 - fy * off_b + ry * off_r
            yaw = math.degrees(math.atan2(-fx, fy))
            a = S.actor(crowd._name(S), avatar=rng.choice(pool), x=sx, y=sy, yaw=yaw)
            a.extra = True
            a.face(0.0, rng.choice(("happy", "neutral", "joy", "smug")))
            if "appear" in fd:                          # pops in on a cue (one by one, front rows first)
                ta = at(fd["appear"]) + i * fd.get("appear_step", 0.03)
                a.visible = [(0.0, False), (ta, True)]
                if i % 6 == 0:
                    S.effect(ta, "sparkle", pos=(sx, sy, 5.0), n=1)
            if fd.get("loop"):                          # copy the leader's action (brushing teeth, waving...)
                A.loop(a, at(fd.get("loop_at", 0.0)) + rng.uniform(0, 0.2), leave if leave else dur, kind=fd["loop"])
            if moving:
                ex = x1 - fx * off_b + rx * off_r
                ey = y1 - fy * off_b + ry * off_r
                W.walk(a, 0.12 + 0.05 * r + rng.uniform(0, 0.12), ex, ey, scene=S, gait=fd.get("gait", "walk"),
                       stop_at_end=not fd.get("through", False))
            elif not fd.get("loop"):
                SI.hold(a, 0.0, leave if leave else dur, kind="alive")
            if leave is not None:                       # one by one: turn around and walk away
                tl = leave + (n - 1 - i) * fd.get("leave_step", 0.06) + rng.uniform(0, 0.1)
                ax, ay = a.value("root.x", tl), a.value("root.y", tl)
                W.walk(a, tl, ax - fx * 40 + rx * rng.uniform(-6, 6), ay - fy * 40 + ry * rng.uniform(-6, 6),
                       scene=S, stop_at_end=False)


# ------------------------------------------------------------------ sinking (heavy = sinks into the floor)

def _sink_layer(a):
    """Additive root.z layer driven by a.sink_keys [(t, depth, dur)] (depth in studs below the floor)."""
    if getattr(a, "_sink_on", False):
        return
    a._sink_on = True

    @a.layer
    def fn(actor, t):
        d = actor.sink_start
        for (t0, depth, dur) in sorted(actor.sink_keys):
            if t >= t0 + dur:
                d = depth
            elif t > t0:
                u = (t - t0) / dur
                e = 1 - (1 - u) ** 3 + 0.12 * math.sin(math.pi * u) * (1 if depth > d else -1)   # small overshoot
                d = d + (depth - d) * min(1.1, e)
                break
            else:
                break
        return {"root.z": -d} if d else {}


# ------------------------------------------------------------------ cooties: bug stages + flying (2026-11-19)
# a.bug_keys [(t, stage, dur)] -> baked "bug" (0..3): 0-1 green spots climb the body (arm, torso, legs, head),
# 2 = antennae pop out, 3 = wings (flapping). Rendered by blender_render (_bug_kit).

CHEAT = 1.8      # hug / high five / draw: face a point this far toward the camera side (+y) of the partner, so
                 # both faces read on camera (stage "cheating out") instead of pure profiles


def _contact(S, a, b, t0, t1):
    """Intended body contact between a and b from t0 to t1 (hug, carry, high five): the collision check skips it."""
    if not hasattr(S, "contacts"):
        S.contacts = []
    S.contacts.append(((a.name, b.name), t0, t1))


def bug_to(a, t, stage, dur=0.6):
    if not hasattr(a, "bug_keys"):
        a.bug_keys = [(0.0, getattr(a, "bug_start", 0.0), 0.0)]
    a.bug_keys.append((t, max(0.0, min(3.0, stage)), dur))


def _fly_layer(a):
    """Additive root.z layer from a.fly_keys [(t, height, dur)]: eased take-off/landing, a buzz bob in the air."""
    if getattr(a, "_fly_on", False):
        return
    a._fly_on = True

    @a.layer
    def fn(actor, t):
        h = 0.0
        for (t0, hh, dur) in sorted(actor.fly_keys):
            if t >= t0 + dur:
                h = hh
            elif t > t0:
                u = (t - t0) / dur
                h = h + (hh - h) * (1 - (1 - u) ** 3)
                break
            else:
                break
        if h <= 0.01:
            return {}
        return {"root.z": h + 0.25 * math.sin(t * 2 * math.pi * 1.6) * min(1.0, h / 1.5)}


def fly_to(a, t, h, dur=0.5):
    if not hasattr(a, "fly_keys"):
        a.fly_keys = [(0.0, getattr(a, "fly_start", 0.0), 0.0)]
    a.fly_keys.append((t, h, dur))
    _fly_layer(a)


GIRTH_AT = 2.6     # sunk this deep (studs) = full belly (girth 1.0)
BELLY = True       # plan.json "belly": false -> sinking does not grow a belly (e.g. grounded = sinks, not heavy)


def girth_to(a, t, g, dur=0.35):
    if not hasattr(a, "girth_keys"):
        a.girth_keys = [(0.0, min(1.0, getattr(a, "sink_start", 0.0) / GIRTH_AT), 0.0)]
    a.girth_keys.append((t, max(0.0, min(1.0, g)), dur))


def sink_to(a, t, depth, dur=0.35):
    if not hasattr(a, "sink_keys"):
        a.sink_keys, a.sink_start = [], getattr(a, "sink_start", 0.0)
    a.sink_keys.append((t, depth, dur))
    _sink_layer(a)
    if BELLY:
        girth_to(a, t, depth / GIRTH_AT, dur)            # heavier = bigger belly (and back when lifted)


def hold_item(a, item, t0, t1):
    if not hasattr(a, "held"):
        a.held = []
    a.held.append([item, round(t0, 3), round(t1, 3)])


def _depth_at(a, t):
    d = getattr(a, "sink_start", 0.0)
    for (t0, depth, dur) in sorted(getattr(a, "sink_keys", [])):
        if t0 <= t:
            d = depth
    return d


# ------------------------------------------------------------------ sitting on another character

def _sitters_last(do, cast):
    """Someone sitting on a person needs that person posed first, whatever order the plan lists them in: the person's
    actions come before the sitter's (everything else keeps its order)."""
    on = {d.get("who"): d["on"] for d in do if d.get("do") == "sit" and d.get("on") in cast}
    if not on:
        return do

    def depth(who, seen=()):
        if who not in on:
            return 0
        if who in seen:
            raise ValueError("%s cannot sit on each other: one of them has to be underneath" % " and ".join(sorted(seen)))
        return 1 + depth(on[who], seen + (who,))
    return sorted(do, key=lambda d: depth(d.get("who")))


def _seat_on_person(S, a, tg, t, end, d):
    """-> (seat for moves/sit.py, studs to step forward when standing up again). The seat is read off the other
    character's own pose at t: the top of their thighs if they are sitting (a lap), the top of their body if they
    are lying down or have fallen over."""
    w = tg.world(t)
    T = anim._euler(w["eul"]["Torso"])
    ux, uy, uz = anim._mv(T, (0, 0, 1))                  # the way their spine points, in their own space
    pts, _ = anim.body_points(w["eul"])                  # 8 corners each: torso, head, two arms, two legs
    c, s = math.cos(w["yaw"]), math.sin(w["yaw"])
    lx, ly, lz = w["loc"]

    def world(local):
        return [(lx + x * c - y * s, ly + x * s + y * c, lz + z) for x, y, z in local]

    def upright_legs(name):
        piv, half, cen = anim.PARTS[name]
        M = anim._mm(T, anim.joint_matrix(name, w["eul"][name]))
        return -anim._mv(M, (0, 0, -1))[2] > 0.64        # the leg points more down than out

    if uz < 0.64:                                        # lying, fallen or on all fours
        top = world(pts[:8])
        yaw = tg.value("root.yaw", t) if math.hypot(ux, uy) < 1e-3 else \
            math.degrees(math.atan2(-(ux * c - uy * s), ux * s + uy * c))
        step = 2.8
    elif not upright_legs("Left Leg") and not upright_legs("Right Leg"):      # sitting: their lap
        top = world(pts[32:])
        yaw = tg.value("root.yaw", t)
        step = 2.8
    else:
        raise ValueError("%s cannot sit on %s yet: %s is standing up at that moment. Give %s a \"sit\" (for a lap) or a "
                         "\"fall\" / \"lie\" (to sit on them) earlier than this." % (a.name, tg.name, tg.name, tg.name))
    x = sum(p[0] for p in top) / len(top)
    y = sum(p[1] for p in top) / len(top)
    h = float(d.get("h", max(p[2] for p in top)))
    yaw = float(d.get("yaw", yaw))

    px, py = a.value("root.x", t), a.value("root.y", t)
    if math.hypot(px - x, py - y) > 3.5:
        r = math.radians(yaw)
        sides = [(x + k * 2.8 * math.cos(r), y + k * 2.8 * math.sin(r)) for k in (1, -1)]
        gx, gy = min(sides, key=lambda q: math.hypot(q[0] - px, q[1] - py))
        raise ValueError("%s is %.1f studs from %s, too far to sit on them. Walk them over first: "
                         "{\"who\": \"%s\", \"do\": \"walk\", \"to\": [%.1f, %.1f]}, or place them there."
                         % (a.name, math.hypot(px - x, py - y), tg.name, a.name, gx, gy))
    r = math.radians(yaw)
    for name, (sx0, sy0, sx1, sy1, top_z) in propinfo.SURFACES.get(S.set, {}).items():
        legs = [(x - math.sin(r) * k, y + math.cos(r) * k) for k in (0.5, 1.0, 1.5, 2.0)]
        if top_z > h + 0.15 and any(sx0 <= qx <= sx1 and sy0 <= qy <= sy1 for qx, qy in legs):
            raise ValueError("%s's legs would go through the %s if they sat on %s here. Pick a seat with nothing in front of it, "
                             "or give the sit a \"yaw\" that turns them away from it." % (a.name, name.replace("_", " "), tg.name))
    x0, y0, yaw0 = (tg.value("root." + k, t) for k in ("x", "y", "yaw"))
    tt = t
    while tt < end:
        if math.hypot(tg.value("root.x", tt) - x0, tg.value("root.y", tt) - y0) > 0.15 or \
                abs((tg.value("root.yaw", tt) - yaw0 + 180) % 360 - 180) > 5:
            raise ValueError("%s moves at %.1fs while %s is still sitting on them. Have %s \"stand\" first, or move %s "
                             "in a later beat." % (tg.name, tt, a.name, a.name, tg.name))
        tt += 0.1
    _contact(S, a, tg, max(0.0, t - 1.5), end + 1.0)
    return dict(x=x, y=y, yaw=yaw, h=h, box=False), step


# ------------------------------------------------------------------ build one beat

def build_beat(plan, i):
    global BELLY
    BELLY = plan.p.get("belly", True)
    b = plan.p["beats"][i]
    f0, f1 = frames_of(b["_t0"], b["_t1"])
    T0 = f0 / FPS
    setinfo.validate(b.get("set", "baseplate"))     # unknown or path-like set: stop here, not on the baseplate in Blender
    S = anim.Scene("beat_%02d" % i, duration=(f1 - f0) / FPS, set_name=b.get("set", "baseplate"))
    if b.get("look"):
        S.look = b["look"]
    if b.get("lighting"):                 # story mood: render/lighting_presets.py (bright_everyday, suspense, ...)
        S.lighting = b["lighting"]
    cast = plan.p["cast"]
    who = set(b.get("place", {})) | {d["who"] for d in b.get("do", []) if "who" in d}
    actors = {}
    for k, name in enumerate(sorted(who)):
        x, y, yaw = (b.get("place", {}).get(name) or [-3.5 * (len(who) - 1) / 2 + 3.5 * k, 0.0, 0.0])[:3]
        actors[name] = S.actor(name, avatar=cast.get(name, name), x=x, y=y, yaw=yaw)
        actors[name].body_scale = float((plan.p.get("scale") or {}).get(name, 1.0))      # plan "scale": {"finn": 0.72} = a smaller child
        pl = b.get("place", {}).get(name) or []
        if styles.parse(actors[name].avatar):                     # studio cast: its own posture and timing
            persona.attach(actors[name], face_state.load_record(styles.parse(actors[name].avatar)[1]), S.duration)
        if len(pl) > 3 and pl[3]:                      # 4th value: already sunk this deep (studs)
            actors[name].sink_start = pl[3]
            actors[name].sink_keys = []
            _sink_layer(actors[name])
            if BELLY:
                girth_to(actors[name], 0.0, pl[3] / GIRTH_AT, 0.0)
    for name, st in (b.get("bugs") or {}).items():      # "bugs": {"lily": 2} = starts the beat at that bug stage
        if name in actors:
            actors[name].bug_start = float(st)
            bug_to(actors[name], 0.0, float(st), 0.0)
    for name, h in (b.get("flying") or {}).items():     # "flying": {"fogg": 5} = starts the beat in the air
        if name in actors:
            actors[name].fly_start = float(h)
            fly_to(actors[name], 0.0, float(h), 0.0)
    at = lambda v: _at(b, v, T0)  # noqa: E731
    dur = S.duration
    busy, falls, walkers, reactions = set(), [], [], []
    for d in _sitters_last(auto_body(b, acting2(plan.p, plan.clip)), cast):
        verb = d["do"]
        t = at(d.get("at", 0.0))
        if verb == "sfx":
            S.effect(t, "sfx", name=d["name"], gain=d.get("gain", 0.8), dur=d.get("dur"))
            continue
        a = actors[d["who"]]
        busy.add(d["who"])
        if verb in ("walk", "run", "scurry", "carry"):
            gait = "walk" if verb == "walk" else verb
            W.walk(a, t, d["to"][0], d["to"][1], scene=S, gait=persona.walk_gait(a, gait),
                   stop_at_end=d.get("stop", verb != "run"))
            walkers.append((t, a))
            if d.get("plow"):                        # sunk and moving: floor chunks and dust kick up along the path
                px, py = a.value("root.x", t), a.value("root.y", t)
                tt = t + 0.15
                while tt < dur - 0.1:
                    qx, qy = a.value("root.x", tt), a.value("root.y", tt)
                    if math.hypot(qx - px, qy - py) > 0.9:
                        S.effect(tt, "dust", pos=(qx, qy, 0.0), n=6, spread=1.6, size=0.5)
                        px, py = qx, qy
                    tt += 0.3
                S.effect(t + 0.1, "sfx", name="whoosh", gain=0.35)
        elif verb == "fall":
            fall_now(S, a, t, face=d.get("face", "love"), direction=d.get("direction", 1))
            S.effect(t, "sfx", name="thud", gain=d.get("gain", 0.8))
            falls.append((t, a))
        elif verb == "drop":
            h = d.get("height", 8.0)
            drop_from(a, max(0.0, t - d.get("time", 0.7)), t, h)
            fall_now(S, a, t, face=d.get("face", "love"))
            S.effect(t, "sfx", name="thud", gain=1.0)
            S.effect(t, "impact", pos=(a.value("root.x", t), a.value("root.y", t), 0.3))
            falls.append((t, a))
        elif verb == "fall_back":
            FL.fall_back(a, t, scene=S)
            S.effect(t + 0.2, "sfx", name="thud", gain=0.8)
            falls.append((t + 0.2, a))
        elif verb == "slide":
            slide(a, t, d.get("dist", 6.0), d.get("dur", 0.55))
            S.effect(t + 0.1, "sfx", name="whoosh", gain=0.5)
        elif verb == "backwards":
            backwards(a, t, t + d.get("dur", 1.4), d.get("dist", 5.0))
        elif verb == "get_up":
            FL.get_up(a, t, scene=S)
        elif verb == "help_up":
            tg = actors[d["target"]]
            reach_down(a, t)
            FL.get_up(tg, t + 0.6, scene=S)
            straighten(a, t + 0.8)
            S.effect(t + 0.7, "sfx", name="boing", gain=0.4)
        elif verb == "jump":
            J.jump(a, t, dx=d.get("dx", 0.0), dy=d.get("dy", 0.0), height=d.get("height"), scene=S)
        elif verb == "hop":
            J.hop(a, t, scene=S)
        elif verb == "pose":                         # "fear"/"cheer": a Style 02 actor does it their own way
            name = d["pose"]
            if name in ("fear", "cheer") and persona.profile(a):
                (persona.freeze if name == "fear" else persona.cheer)(a, t, scene=S, face=d.get("face"))
            elif name == "stern":                    # hands behind the back
                A.pose(a, t, persona.STERN, face=d.get("face"))
            else:
                A.pose(a, t, ({"fear": "hands_on_head", "cheer": "both_arms_up"}.get(name, name) if isinstance(name, str) else name), face=d.get("face"))
            reactions.append((t, a))
        elif verb in ("struggle", "trim", "push_lamp"):     # moves/story_acts.py: whole-body story actions
            story_acts.cycle(a, t, at(d["until"]) if "until" in d else dur, verb)
        elif verb in ("dragged", "pull"):
            story_acts.travel(a, t, d["to"], d.get("dur", 1.5), verb, S)
        elif verb == "count":
            story_acts.count(a, t, at(d["until"]) if "until" in d else dur, d["points"], S)
        elif verb == "look":
            A.look(a, t, turn=d.get("turn", 0.0), nod=d.get("nod", 0.0), at_xyz=d.get("xyz"))   # xyz: aim the head
        elif verb == "nod":
            A.nod(a, t)
        elif verb == "gesture":                      # {"kind": "talk", "until": "w6"}: moves.act.GESTURES
            A.gesture(a, t, at(d["until"]) if "until" in d else min(dur, t + 1.4), d.get("kind", "talk"), face=d.get("face"))
        elif verb == "shock":
            if persona.profile(a):
                persona.react(a, t, scene=S, face=d.get("face"))
            else:
                A.shock(a, t)
            reactions.append((t, a))
        elif verb == "wave":
            A.wave(a, t, side=d.get("side", "r"), face=d.get("face", "happy"))
        elif verb == "point":
            tgt = dict(at_xyz=d.get("xyz"), target_height=d.get("height"), side=d.get("side"))   # xyz: true 3-D aim (moves/aim.py)
            if persona.profile(a) == "strict":
                persona.point_once(a, t, tuple(d.get("xy", (0.0, 8.0))), scene=S, face=d.get("face"), **tgt)
            else:
                A.point(a, t, at_xy=tuple(d.get("xy", (0.0, 8.0))), face=d.get("face"), **tgt)
        elif verb == "face":
            a.face(t, "%s@%s" % (d["face"], d["intensity"]) if "intensity" in d else d["face"])
        elif verb == "gaze":                         # {"dir": "left"|"right"|"up"|"down"|"center"} (picture side)
            a.gaze_keys.append((t, d["dir"]))
        elif verb == "say":                          # this actor's own dialogue: {"until": "w5"}
            a.speech.append((t, at(d["until"]) if "until" in d else min(dur, t + 1.0)))
        elif verb == "accent":
            a.accent_keys.append((t, d.get("name")))
        elif verb == "turn":
            W.turn(a, t, d.get("yaw", 0.0), scene=S)
        elif verb == "alive":
            SI.hold(a, t, at(d["until"]) if "until" in d else dur, kind="alive")
        elif verb == "turkey":                       # the person poofs into turkey `id` (its show time = t)
            a.show(t, False)
            S.effect(t, "sparkle", pos=(a.value("root.x", t), a.value("root.y", t), 2.5), n=4, area=1.2)
            S.effect(t, "dust", pos=(a.value("root.x", t), a.value("root.y", t), 0.0), n=9, spread=2.2)
            S.effect(t, "sfx", name="ui_pop", gain=0.6)
            S.effect(t, "sfx", name="sparkle", gain=0.4)
            reactions.append((t, a))
        elif verb == "unturkey":                     # the person pops back (turkey `id` hides at t)
            a.visible = [(0.0, False), (t, True)]
            S.effect(t, "sparkle", pos=(a.value("root.x", t), a.value("root.y", t), 2.5), n=5, area=1.5)
            S.effect(t, "sfx", name="sparkle", gain=0.6)
            reactions.append((t, a))
        elif verb == "sink":                         # {"to": depth studs (0 = standing on the floor), "dur"}
            sink_to(a, t, d.get("to", _depth_at(a, t) + d.get("by", 0.3)), d.get("dur", 0.35))
            if d.get("slam"):                        # "slam": true = a hard drop: thud, dust ring, floor impact
                px, py = a.value("root.x", t), a.value("root.y", t)
                S.effect(t + 0.05, "sfx", name="thud", gain=0.9)
                S.effect(t + 0.05, "dust", pos=(px, py, 0.0), n=9, spread=2.0)
                S.effect(t + 0.05, "impact", pos=(px, py, 0.05), style="ground", radius=2.0)
                reactions.append((t, a))
            else:
                S.effect(t, "sfx", name="hit_soft_light", gain=0.4)
        elif verb == "pop":                          # pop out of the floor like a cork: fast rise + hop + dust
            sink_to(a, t, 0.0, d.get("dur", 0.22))
            J.hop(a, t + d.get("dur", 0.22), scene=S)
            px, py = a.value("root.x", t), a.value("root.y", t)
            S.effect(t, "dust", pos=(px, py, 0.0), n=8, spread=1.8)
            S.effect(t, "sfx", name="boing", gain=0.6)
            S.effect(t + 0.1, "sparkle", pos=(px, py, 4.5), n=2, area=1.0)
            reactions.append((t, a))
        elif verb == "hold":                         # {"item": any propinfo.HAND item, "until", "arm": "down"}
            t_end = at(d["until"]) if "until" in d else dur
            item = d.get("item", "phone")
            hold_item(a, item, t, t_end)
            if item not in ("phone", "camera") and d.get("arm") != "down":   # classic Roblox tool hold
                A.pose(a, t, {"rarm.swing": 88, "rarm.raise": -4}, face=d.get("face"))
                if t_end < dur - 0.2:
                    A.pose(a, t_end, {"rarm.swing": 0, "rarm.raise": 0})
        elif verb == "selfie":                       # arm up, flash, click, sinks a notch
            A.pose(a, t - 0.25, {"rarm.swing": 150, "rarm.raise": -12, "head.nod": -12, "larm.swing": 0},
                   face=d.get("face", "smug"))
            hold_item(a, "phone", max(0.0, t - 0.45), t + 0.9)
            S.effect(t, "flash", color="#ffffff", half=1.5, peak=d.get("flash", 0.45), frames=5)
            S.effect(t, "sfx", name="ui_toggle", gain=0.6)
            if d.get("sink", 0.3):
                sink_to(a, t + 0.05, _depth_at(a, t) + d.get("sink", 0.3), 0.3)
                S.effect(t + 0.1, "sfx", name="hit_soft_light", gain=0.3)
            reactions.append((t, a))
        elif verb == "photo":                        # camera to the eye, flash; the target rises a notch
            A.pose(a, t - 0.3, {"rarm.swing": 95, "larm.swing": 95, "rarm.raise": 18, "larm.raise": 18,
                                "head.nod": 5}, face=d.get("face", "happy"))
            hold_item(a, d.get("item", "camera"), max(0.0, t - 0.5), t + 1.0)
            S.effect(t, "flash", color="#ffffff", half=2.0, peak=d.get("flash", 0.6), frames=6)
            S.effect(t, "sfx", name="ui_toggle", gain=0.7)
            if d.get("target") in actors:
                tg = actors[d["target"]]
                sink_to(tg, t + 0.08, max(0.0, _depth_at(tg, t) - d.get("lift", 0.4)), 0.35)
                S.effect(t + 0.1, "sparkle", pos=(tg.value("root.x", t), tg.value("root.y", t), 4.5), n=1)
                S.effect(t + 0.1, "sfx", name="rise", gain=0.4)
            reactions.append((t, a))
        elif verb == "loop":                         # repeated arm motion: scrub / stir / sharpen
            A.loop(a, t, at(d["until"]) if "until" in d else dur, kind=d.get("kind", "scrub"))
        elif verb == "sit":                          # {"on": "chair2" | "bench1" | "bed" | "swing1" | "floor" | a cast name}
            on = d.get("on", "floor")
            if on == "floor":
                st_ = dict(h=0.0)
            elif on in cast or on in actors:
                if on not in actors or on == d["who"]:
                    raise ValueError("beat %d: %s cannot sit on %r: %s" % (i, d["who"], on, "that is themselves" if on == d["who"]
                                     else "they are not in this beat. Add them to the beat's \"place\"."))
                up = [at(e.get("at", 0.0)) for e in b.get("do", []) if e.get("do") == "stand" and e.get("who") == d["who"]]
                st_, a.step_off = _seat_on_person(S, a, actors[on], t, min([u for u in up if u > t] + [dur]), d)
                px, py = a.value("root.x", t), a.value("root.y", t)
                far = math.hypot(px - st_["x"], py - st_["y"])
                if far > 0.6:            # come in close first: the sit itself covers its last steps in 2 frames
                    lead = 0.2 * far
                    a.move(t, lead, {"root.x": st_["x"] + (px - st_["x"]) * 0.6 / far,
                                     "root.y": st_["y"] + (py - st_["y"]) * 0.6 / far}, ease="smooth")
                    t += lead
            else:
                try:
                    st_ = propinfo.seat(b.get("set", "baseplate"), on, S.props)
                except KeyError:
                    seats = sorted(propinfo.SEATS.get(b.get("set", "baseplate"), {}))
                    raise ValueError("beat %d: there is nothing called %r to sit on in %s. Use \"floor\", %sa character in "
                                     "the beat (%s), or \"swing1\" with a swing_set prop." %
                                     (i, on, b.get("set", "baseplate"), "a seat here (%s), " % ", ".join(seats) if seats else "",
                                      ", ".join(sorted(actors)))) from None
            st_["box"] = False
            done = SI.sit(a, t, seat=st_, scene=S, face=d.get("face"))
            if on.startswith("swing"):
                done = U.hold_ropes(a, done)
            SI.sit_idle(a, done, at(d["until"]) if "until" in d else dur)
            reactions.append((t, a))
        elif verb == "stand":                        # off a person: far enough forward to clear their legs
            SI.stand_up(a, t, face=d.get("face"), forward=a.__dict__.pop("step_off", None))
        elif verb in ("lie", "sleep"):              # {"x", "y", "z" (bed top 2.5), "yaw"} or {"on": "bed"}
            if d.get("on") == "bed":
                lx, ly, lz, lyaw = -8.6, -3.6, 2.6, 0.0
            else:
                lx, ly = d.get("x", a.value("root.x", t)), d.get("y", a.value("root.y", t))
                lz, lyaw = d.get("z", 0.0), d.get("yaw", 0.0)
            done = U.lie(a, t, lx, ly, lz, lyaw, face="sleep" if verb == "sleep" else d.get("face"))
            if verb == "sleep":
                U.sleep_layer(a, done, dur)
        elif verb == "eat":                          # pair with "hold" of a cookie / pizza_slice
            if d.get("item"):
                hold_item(a, d["item"], t, at(d["until"]) if "until" in d else dur)
            U.eat(a, t, at(d["until"]) if "until" in d else dur)
            reactions.append((t, a))
        elif verb == "rock_race":                    # {"to": [x, y], "dur": 2.0}: sits in a rocking chair that
            x0, y0 = a.value("root.x", t), a.value("root.y", t)  # rocks itself along to [x, y] (the maze, 2026-11-20)
            x1, y1 = d["to"]
            yaw = math.degrees(math.atan2(-(x1 - x0), (y1 - y0)))
            ride = d.get("dur", 2.0)
            done = SI.sit(a, t, seat=dict(x=x0, y=y0, yaw=yaw, h=1.6, box=False), scene=S, face=d.get("face"))
            cx, cy = a.value("root.x", done), a.value("root.y", done)
            a.move(done, ride, {"root.x": cx + (x1 - x0), "root.y": cy + (y1 - y0)}, ease="linear")
            n = max(2, int(ride / 0.2))
            for k in range(n):                       # rock back and forth while rolling
                a.move(done + k * ride / n, ride / n, {"torso.pitch": 10 if k % 2 else -8, "head.nod": 6 if k % 2 else -4},
                       ease="out")
            fy = math.radians(yaw)
            ox, oy = math.sin(fy) * 0.0, -math.cos(fy) * 0.0
            keys = [(0.0, x0, y0, yaw, 0.0, 0.0), (done, x0, y0, yaw, 0.0, 0.0)]
            for k in range(n + 1):
                tk = done + k * ride / n
                u = k / n
                keys.append((tk, x0 + (x1 - x0) * u + ox, y0 + (y1 - y0) * u + oy, yaw, 0.0, (9 if k % 2 else -9)))
            S.props.append(dict(kind="lib", prop="rocking_chair", name="rocking chair", said=True, pos=(x0, y0, 0.0),
                                yaw=yaw, scale=1.0, size=propinfo.size("rocking_chair"), path=keys))
            walkers.append((t, a))
        elif verb == "ride":                         # {"to": [x, y], "until": "w9"}: pedal a bike there
            U.ride(S, a, t, at(d["until"]) if "until" in d else dur, d["to"][0], d["to"][1])
            walkers.append((t, a))
        elif verb == "give":                         # {"to": "mia", "item": "cookie"}
            U.give(a, actors[d["to"]], t, d.get("item", "cookie"),
                   hold_to=at(d["until"]) if "until" in d else dur)
            busy.add(d["to"])
            reactions.append((t, a))
        elif verb == "bug":                          # {"to": 1 spots | 2 antennae | 3 wings, "dur"}
            st_ = float(d.get("to", 1))
            bug_to(a, t, st_, d.get("dur", 0.9 if st_ <= 1 else 0.3))
            px, py = a.value("root.x", t), a.value("root.y", t)
            if st_ <= 1:
                S.effect(t, "sfx", name=d.get("sfx", "hit_soft_light"), gain=0.5)
            else:
                S.effect(t, "sfx", name="boing" if st_ < 3 else "whoosh", gain=0.6)
                S.effect(t, "sparkle", pos=(px, py, 5.2 if st_ < 3 else 3.5), n=2, area=0.8)
            reactions.append((t, a))
        elif verb == "cure":                         # drawn cootie shot: spots/antennae/wings gone, lands
            bug_to(a, t, 0.0, 0.15)
            if getattr(a, "fly_keys", None):
                fly_to(a, t, 0.0, 0.45)
            px, py = a.value("root.x", t), a.value("root.y", t)
            S.effect(t, "sparkle", pos=(px, py, 3.0), n=6, area=1.6)
            S.effect(t, "sfx", name="sparkle", gain=0.7)
            reactions.append((t, a))
        elif verb == "hug":                          # {"to": "mom", "until"}: both turn in and wrap their arms
            tg = actors[d["to"]]
            busy.add(d["to"])
            t_end = at(d["until"]) if "until" in d else min(dur, t + 1.6)
            hug = {"arms.swing": (88, 88), "arms.raise": (-30, -30), "arms.twist": (0, 0), "head.tilt": 8}
            _contact(S, a, tg, t - 0.4, t_end + 0.4)
            for p_, q_ in ((a, tg), (tg, a)):
                W.face(p_, t - 0.2, q_.value("root.x", t), q_.value("root.y", t) + CHEAT, scene=S)
                A.pose(p_, t, hug, face=d.get("face", "happy"))
                if t_end < dur - 0.2:
                    A.pose(p_, t_end, "neutral")
            S.effect(t + 0.1, "sfx", name="hit_soft_light", gain=0.35)
            reactions.append((t, a))
        elif verb == "high_five":                    # {"to": "red"}: hands meet overhead with a slap
            tg = actors[d["to"]]
            busy.add(d["to"])
            _contact(S, a, tg, t - 0.4, t + 0.6)
            for p_, q_, arm in ((a, tg, "rarm"), (tg, a, "larm")):
                W.face(p_, t - 0.25, q_.value("root.x", t), q_.value("root.y", t) + CHEAT, scene=S)
                A.pose(p_, t - 0.2, {arm + ".swing": 150, arm + ".raise": -18}, face=d.get("face", "happy"))
                A.pose(p_, t + 0.45, "neutral")
            mx = (a.value("root.x", t) + tg.value("root.x", t)) / 2
            my = (a.value("root.y", t) + tg.value("root.y", t)) / 2
            S.effect(t, "sfx", name="punch_light", gain=0.8)
            S.effect(t, "sparkle", pos=(mx, my, 6.0), n=2, area=0.6)
            reactions.append((t, a))
        elif verb == "draw" and persona.profile(a) and not d.get("on"):    # Style 02: chalk on the board
            t_end = at(d["until"]) if "until" in d else min(dur, t + 1.2)
            hold_item(a, d.get("item", "chalk"), t, t_end)
            if d.get("face"):
                a.face(t, d["face"])
            persona.write(a, t, t_end, scene=S)
            S.effect(t + 0.1, "sfx", name="ui_scratch", gain=0.4)
        elif verb == "draw":                         # {"on": "lily" (optional), "until"}: marker circles
            t_end = at(d["until"]) if "until" in d else min(dur, t + 1.2)
            hold_item(a, d.get("item", "marker"), t, t_end)
            if d.get("on") in actors:
                tg = actors[d["on"]]
                W.face(a, t - 0.2, tg.value("root.x", t), tg.value("root.y", t) + CHEAT, scene=S)
                _contact(S, a, tg, t - 0.2, t_end + 0.3)
                busy.add(d["on"])
            A.loop(a, t, t_end, kind="draw")
            if t_end < dur - 0.2:
                A.pose(a, t_end, "neutral")
            S.effect(t + 0.1, "sfx", name="ui_pop", gain=0.3)
        elif verb == "scoop":                        # {"who": "dad", "target": "lily"}: lifts them into his arms
            tg = actors[d["target"]]
            busy.add(d["target"])
            A.lift(a, t, "hold_forward")
            _contact(S, a, tg, t - 0.2, dur)
            yaw = math.radians(a.value("root.yaw", t))
            fx, fy = -math.sin(yaw), math.cos(yaw)
            U.lie(tg, t + 0.1, a.value("root.x", t) + fx * 1.5, a.value("root.y", t) + fy * 1.5, 3.0,
                  a.value("root.yaw", t) + 90.0, face=d.get("face"))
            S.effect(t, "sfx", name="whoosh", gain=0.4)
            reactions.append((t, a))
        elif verb == "fly":                          # {"h": 5 (studs), "dur"}: hover with a buzz bob
            fly_to(a, t, d.get("h", 5.0), d.get("dur", 0.6))
            S.effect(t, "sfx", name="whoosh", gain=0.5)
        elif verb == "land":
            fly_to(a, t, 0.0, d.get("dur", 0.45))
        elif verb == "hide":
            a.show(t, False)
        elif verb == "vanish":                       # gone forever: poof of sparkles and the person disappears
            a.show(t, False)
            S.effect(t, "sparkle", pos=(a.value("root.x", t), a.value("root.y", t), 2.5), n=6, area=1.6)
            S.effect(t, "sfx", name="ui_pop", gain=0.5)
        elif verb == "show":
            a.visible = [(0.0, False), (t, True)]
        else:
            raise ValueError("unknown verb %r in beat %d" % (verb, i))
    for d in b.get("do", []):
        if d.get("do") == "turkey":                  # turkeys born from a person appear when the person vanishes
            for tk in b.get("turkeys", []):
                if tk["id"] == d.get("id"):
                    tk.setdefault("show", d.get("at", 0.0))
                    tk.setdefault("at", d["who"])
        if d.get("do") == "unturkey":
            for tk in b.get("turkeys", []):
                if tk["id"] == d.get("id"):
                    tk.setdefault("hide", d.get("at", 0.0))
    for name, a in actors.items():
        if persona.profile(a):
            continue                                 # persona.attach() already gave them their own idle
        if name not in busy:
            SI.hold(a, 0.0, dur, kind="alive")
        else:
            U.alive_layer(a, 0.0, dur)               # busy characters never freeze between actions
    # held reaction poses relax back to rest after ~1.6 s unless something else moves the arms first
    UPPER = ("pose", "point", "wave", "shock", "selfie", "photo", "hold", "eat", "give", "sit", "lie", "sleep",
             "ride", "loop", "fall", "drop", "fall_back")
    evs = [(at(d.get("at", 0.0)), d) for d in b.get("do", []) if d.get("do") in UPPER and "who" in d]
    for t_, d in evs:
        if d["do"] != "pose" or d.get("keep"):
            continue
        nxt = min([u for u, e in evs if e["who"] == d["who"] and u > t_ + 0.01] + [dur])
        tr = t_ + d.get("hold", 1.6)
        if tr < nxt - 0.3 and tr < dur - 0.4:
            A.pose(actors[d["who"]], tr, "neutral")
    add_turkeys(S, b, at, actors)
    add_followers(S, b, at, actors, cast, i)
    S.face_cover_ok = dict(b.get("face_cover_ok", {}))         # {"nora": "she looks into the mug"}: on purpose, shown to the user
    for (na, nb, c0, c1) in b.get("contacts", []):  # intended touching: [["kai", "red", "w8", "w12"]] (holding hands)
        start = at(c0)                              # "w0" is a few ms in: a touch from the first word covers frame 0
        _contact(S, actors[na], actors[nb], 0.0 if start < 0.06 else start, at(c1) if c1 != "end" else dur)
    for fr in b.get("frames", []):                   # invisible framing box for "prop:<name>" shots (aerials):
        S.props.append(dict(kind="frame", name=fr["name"], pos=tuple(fr["pos"]), size=tuple(fr["size"]), yaw=0))
    for sg in b.get("signs", []):                    # floating sign: {"text": "3 DAYS", "over": "lily" | "pos": [x,y,z],
        show = at(sg.get("show", 0.0))               #   "show": "w0", "hide": "w5", "color": "#facc15", "size": 1.0,
                                                     #   "focus": true = old words the line is about: shot checks count them}
        if sg.get("over") in actors:
            o = actors[sg["over"]]
            pos = (o.value("root.x", show), o.value("root.y", show), sg.get("z", 6.4))
        else:
            pos = tuple((list(sg.get("pos", [0, 0, 6])) + [6.0])[:3])
        vis = [[0.0, show <= 0.0]] + ([[show, True]] if show > 0 else [])
        if "hide" in sg:
            vis.append([at(sg["hide"]), False])
        S.props.append(dict(kind="sign", text=sg["text"], pos=pos, vis=vis, show=show, color=sg.get("color", "#facc15"),
                            size=sg.get("size", 1.0), name="sign", style=sg.get("style"), write=sg.get("write", 0.5),
                            focus=bool(sg.get("focus", False))))
        if "yaw" in sg:                              # turn a window standing in the world to face another camera
            S.props[-1]["yaw"] = float(sg["yaw"])
        if sg.get("follow") or sg.get("hud"):        # a System window: above a head, or at the top of the screen
            w_ = S.props[-1]
            w_["style"] = sg.get("style") or "holo"
            if w_["style"] not in syswin.STYLES:
                raise ValueError("a \"follow\" / \"hud\" window needs style %s, not %r" % (", ".join(syswin.STYLES), w_["style"]))
            if sg.get("follow"):
                if sg["follow"] not in actors:
                    raise ValueError("sign %r follows %r, who is not placed in this beat" % (sg["text"], sg["follow"]))
                o = actors[sg["follow"]]
                w_.update(follow=sg["follow"], pos=(o.value("root.x", show), o.value("root.y", show), 6.4))
            else:
                w_["hud"] = True
            if "dx" in sg:
                w_["dx"] = float(sg["dx"])
        S.effect(show, "sfx", name=sg.get("sfx", "ding"), gain=0.5)
    for pr in b.get("props", []):
        if pr.get("prop"):                           # prop library: {"prop": "cookie_jar", "on": "dining_table", "x"}
            if pr.get("on"):
                px, py, pz = propinfo.place_on(b.get("set", "baseplate"), pr["on"], pr.get("x"), pr.get("y"))
            else:
                px, py, pz = (list(pr["pos"]) + [0.0])[:3]
            nm = pr.get("name", pr["prop"])
            said = any(w and re.search(r"\b%s" % re.escape(w), b["text"].lower()) for w in nm.lower().split())
            lp = dict(kind="lib", prop=pr["prop"], name=nm, said=said, pos=(px, py, pz),
                      yaw=pr.get("yaw", 0), scale=pr.get("scale", 1.0),
                      size=tuple(v * pr.get("scale", 1.0) for v in propinfo.size(pr["prop"])))
            if pr.get("path"):          # moving prop: [[t, x, y, yaw(, z, pitch, scale)], ...], t = seconds or "wN"
                lp["path"] = [tuple([at(k[0]) if isinstance(k[0], str) else at(k[0])] + [float(v) for v in k[1:]])
                              for k in pr["path"]]
                for k_ in range(len(lp["path"])):    # pad z with the prop's own height so 4-value keys keep it
                    if len(lp["path"][k_]) == 4:
                        lp["path"][k_] = lp["path"][k_] + (pz,)
            if pr.get("show") is not None or pr.get("hide") is not None:      # {"show": "w3", "hide": "w9"}
                sh = at(pr["show"]) if pr.get("show") is not None else 0.0
                lp["vis"] = [[0.0, sh <= 0.0]] + ([[sh, True]] if sh > 0 else [])
                if pr.get("hide") is not None:
                    lp["vis"].append([at(pr["hide"]), False])
            S.props.append(lp)
            continue
        # simple boxes: {"pos": [x, y, z_bottom], "size": [...], "color"}
        nm = pr.get("name")
        said = bool(nm) and any(re.search(r"\b%s" % re.escape(w), b["text"].lower()) for w in nm.lower().split())
        S.props.append(dict(kind="box", pos=tuple(pr["pos"]), size=tuple(pr["size"]), color=pr.get("color", "#a3a2a5"),
                            yaw=pr.get("yaw", 0), name=nm, said=said))
    # extras
    info = setinfo.get(S.set)
    life = b.get("life", [4, 2] if info.get("lanes") else [0, 0])
    if life[0] or life[1]:
        xs = [a.value("root.x", 0) for a in actors.values()] or [0]
        ys = [a.value("root.y", 0) for a in actors.values()] or [0]
        ko = (min(xs) - 8, min(ys) - 4, max(xs) + 8, max(ys) + 4)
        avoid = tuple(set(cast.values()))           # extras never look like a story character
        if life[0]:
            crowd.walkers(S, 0.0, dur, n=life[0], seed=11 + i, keep_out=ko, avoid=avoid)
        if life[1]:
            crowd.groups(S, 0.0, dur, n=life[1], seed=61 + i, avoid=avoid)
    if b.get("bus") is not None:
        bus_pass(S, at(b["bus"]), direction=b.get("bus_dir", 1))
    for name, tt, g in b.get("sfx", []):
        S.effect(at(tt), "sfx", name=name, gain=g)
    for k_, fx in enumerate(b.get("fx", [])):      # story effects (bounce/render/fx.py): what, when, where
        kw = {k: v for k, v in fx.items() if k not in ("kind", "at", "on", "region")}
        tfx = at(fx.get("at", 0.0))
        kw.setdefault("id", "b%d_%s_%d" % (i, fx["kind"], k_))
        if "region" in fx:
            kw["region"] = fx["region"]
        if "pos" not in kw and fx.get("on"):
            on = fx["on"]
            if on.startswith("prop:"):
                pr = next((q for q in S.props if on[5:].lower() in ((q.get("name") or "").lower(), (q.get("prop") or "").lower())), None)
                if pr is None:
                    raise ValueError("beat %d fx: unknown prop %r" % (i, on))
                px, py, pz = pr["pos"]
                kw["pos"] = (px, py, pz + pr["size"][2] * 0.5) if pr.get("size") else (px, py, pz)
            else:
                ac = actors[on]
                kw["pos"] = (ac.value("root.x", tfx), ac.value("root.y", tfx), fx.get("z", 2.6))
        S.effect(tfx, fx["kind"], **kw)
    # shots
    group = list(actors.values())
    if b.get("shots"):
        shot_times = sorted(max(0.0, at(x.get("at", 0.0))) for x in b["shots"])
        for sh in b["shots"]:
            on = sh.get("on")
            if "cam" in sh:                          # an exact camera, for giant scenery and bold angles
                _free_cam(S, at, sh, [actors[n] for n in (on if isinstance(on, list) else [on] if on else []) if n in actors])
                continue
            if isinstance(on, dict):                 # frame a spot (e.g. a turkey): invisible stand-in actor there
                px = S.actor("_spot%d" % len(S.actors), avatar="red", x=on["x"], y=on["y"], yaw=on.get("yaw", 0))
                px.visible = [(0.0, False)]
                px.extra = False
                SI.hold(px, 0.0, dur, kind="dead")
                subj = px
                # a spot is usually a small creature: frame it wide from chest height (never inside it)
                sh = dict(sh, size="medium" if sh.get("size") in ("close", None) else sh["size"],
                          height="chest" if sh.get("height") == "ground" else sh.get("height", "chest"))
            else:
                def _res(n):                          # "prop:<name>" frames a prop (pos + size) like an actor
                    if isinstance(n, dict) and "region" in n:     # {"region": {"pos": [x,y,z], "size": [w,d,h]}}: any box
                        return dict(pos=tuple(n["region"]["pos"]), size=tuple(n["region"]["size"]), yaw=0)
                    if isinstance(n, str) and n.startswith("prop:"):
                        pn = n[5:].lower()
                        for pr in S.props:
                            if pn in ((pr.get("name") or "").lower(), (pr.get("prop") or "").lower()):
                                return dict(pos=pr["pos"], size=pr["size"], yaw=pr.get("yaw", 0), name=pr.get("name") or pn)
                        raise ValueError("beat %d: shot on unknown prop %r" % (i, n))
                    return actors[n]
                subj = [_res(n) for n in on] if isinstance(on, list) else (_res(on) if on else group)
            t = at(sh.get("at", 0.0))
            t = 0.0 if t < 0.06 else t
            if sh.get("type"):                        # semantic shot (bounce/camera/cine.py): purpose, not numbers
                later = [x for x in shot_times if x > t + 1e-3]
                c, rep = cine.build(S, t, later[0] if later else dur, subj if isinstance(subj, list) else subj, sh,
                                    set_name=b.get("set"))
                if "kick" in sh:
                    C.kick(c, at(sh["kick"]))
                if "punch" in sh:
                    C.punch(c, at(sh["punch"]), sh.get("punch_amount", 0.13))
                if "crash" in sh:
                    C.crash(c, at(sh["crash"]), amount=sh.get("crash_amount", 0.75), frames=sh.get("crash_frames", 8))
                if "shout" in sh:
                    C.shout(c, at(sh["shout"]))
                if "slap" in sh:
                    C.slap(c, at(sh["slap"]))
                if "dutch" in sh:
                    C.dutch(c, at(sh["dutch"]), deg=sh.get("dutch_deg", 7.0))
                continue
            subj_list = subj if isinstance(subj, list) else [subj]
            others = [x for x in actors.values() if x not in subj_list]
            c = None
            base_az = sh.get("az", 0)
            for daz in (0, 45, -45, 90, -90, 135, -135):      # auto-rotate until no cast member blocks the lens
                c = C.shot(S, t, subj, size=sh.get("size", "medium"), height=sh.get("height", "chest"),
                           az=base_az + daz, move=sh.get("move", "push"), amount=sh.get("amount", 0.25),
                           follow=sh.get("follow", False), pose_t=at(sh["pose_at"]) if "pose_at" in sh else None,
                           world_az=sh.get("world_az", False))
                if not others or not _blocked(S, t, others):
                    break
                S.cuts.pop()
                c = None
            if c is None:
                c = C.shot(S, t, subj, size=sh.get("size", "medium"), height=sh.get("height", "chest"),
                           az=base_az, move=sh.get("move", "push"), amount=sh.get("amount", 0.25),
                           follow=sh.get("follow", False), world_az=sh.get("world_az", False))
            if "kick" in sh:
                C.kick(c, at(sh["kick"]))
            if "punch" in sh:
                C.punch(c, at(sh["punch"]), sh.get("punch_amount", 0.13))
    else:
        _auto_shots(S, i, group, falls, walkers, reactions, dur)
    return S


def _free_cam(S, at, sh, subjects):
    """{"at": "w0", "cam": [x, y, z], "to": [x, y, z], "fov": 40, "move": "push"|"pull"|"orbit"|"hold", "amount": 0.1,
    "roll": degrees, "on": actors the shot is about, plus the usual punch / crash / shout / kick / dutch times}."""
    t = at(sh.get("at", 0.0))
    t = 0.0 if t < 0.06 else t
    pos, to = sh["cam"], sh["to"]
    d = [pos[k] - to[k] for k in range(3)]
    dist = math.sqrt(sum(v * v for v in d)) or 1e-6
    view = dict(tx=to[0], ty=to[1], tz=to[2], dist=dist, az=math.degrees(math.atan2(-d[0], d[1])),
                el=math.degrees(math.asin(d[2] / dist)), fov=sh.get("fov", 38.0), roll=0.0, sx=0.0, sy=0.0)
    move = sh.get("move", "push")
    c = C._cut(S, t, view, subjects, "shot", move, sh.get("amount", 0.0 if move == "hold" else 0.12), sh.get("drift", 0.15),
               math.radians(sh.get("roll", 0.0)))
    if "kick" in sh:
        C.kick(c, at(sh["kick"]))
    if "punch" in sh:
        C.punch(c, at(sh["punch"]), sh.get("punch_amount", 0.13))
    if "crash" in sh:
        C.crash(c, at(sh["crash"]), amount=sh.get("crash_amount", 0.6), frames=sh.get("crash_frames", 8))
    if "shout" in sh:
        C.shout(c, at(sh["shout"]))
    if "slap" in sh:
        C.slap(c, at(sh["slap"]))


def _blocked(S, t, others, samples=(0.05, 0.5)):
    """True when another character stands between the camera and the shot's target (start or 0.5 s in)."""
    for dt in samples:
        try:
            cam = S.camera_at(t + dt).sample(t + dt)
        except Exception:
            return False
        c, tg = cam["pos"], cam.get("target")
        if tg is None:
            continue
        d = [tg[k] - c[k] for k in range(3)]
        L2 = sum(v * v for v in d) or 1e-9
        for o in others:
            if not o.visible_at(t + dt):
                continue
            p = (o.value("root.x", t + dt), o.value("root.y", t + dt), 2.6 - getattr(o, "sink_start", 0.0))
            u = sum((p[k] - c[k]) * d[k] for k in range(3)) / L2
            if not 0.05 < u < 0.9:
                continue
            q = [c[k] + d[k] * u for k in range(3)]
            if sum((p[k] - q[k]) ** 2 for k in range(3)) ** 0.5 < 1.5:
                return True
    return False


def _auto_shots(S, i, group, falls, walkers, reactions, dur):
    """Coverage with a cut every <= 2.2 s. Hook beat (i == 0): punchy push + follow from frame 1."""
    cuts = [0.0]
    for t, a in falls:                       # a low kick shot 0.35 s before every impact
        cuts.append(max(0.0, t - 0.35))
    for t, a in reactions:
        cuts.append(max(0.0, t - 0.05))
    cuts = sorted(set(round(c, 2) for c in cuts if c < dur - 0.4))
    filled = []
    for k, c in enumerate(cuts):
        nxt = cuts[k + 1] if k + 1 < len(cuts) else dur
        filled.append(c)
        while nxt - filled[-1] > 2.2:
            filled.append(filled[-1] + min(2.0, (nxt - filled[-1]) / 2))
    out = []
    for c in filled:
        if not out or c - out[-1] > 0.45:
            out.append(c)
    for k, c in enumerate(out):
        fall = next(((t, a) for t, a in falls if c <= t < c + 1.0), None)
        walker = next((a for t, a in walkers if t <= c + 0.3), None)
        if fall:
            sh = C.shot(S, c, fall[1], size="wide", height="ground", az=50 if k % 2 else -50, move="hold",
                        pose_t=fall[0] + 0.3)
            C.kick(sh, fall[0])
            continue
        size, height, az = AUTO[(i * 3 + k) % len(AUTO)]
        if height == "ground" and not setinfo.get(S.set).get("open_air"):    # indoors a floor-level lens films the ceiling
            height = "chest"
        subj = walker or (group if len(group) > 1 and size != "close" else (group[0] if group else None))
        if subj is None:
            continue
        hook = i == 0 and k == 0
        move = "push" if hook or walker else AUTO_MOVES[(i + k) % len(AUTO_MOVES)]
        side = 1.0 if az >= 0 else -1.0                             # an orbit swings toward the face, never behind it
        arc = dict(orbit=-12.0 * side, orbit_drift=-0.3 * side) if move == "orbit" else {}
        sh = C.shot(S, c, subj, size="medium" if hook else size, height=height, az=az, move=move, **arc,
                    amount=0.45 if hook else None if move in ("orbit", "crane") else 0.25, follow=bool(walker))
        r = next((t for t, a in reactions if c <= t < c + 1.0), None)
        if r is not None:
            C.punch(sh, r, 0.13)


# ------------------------------------------------------------------ module interface for story_render / run.py

def load(clip):
    plan = Plan(clip)
    import aspect                                  # bounce/camera/aspect.py: "aspect": "9:16" (default) or "16:9" in plan.json
    aspect.apply(plan.p.get("aspect"))
    segs = plan.segments()

    def build(index=None):
        i = int(os.environ.get("SEG", "0")) if index is None else index
        return build_beat(plan, i)

    return FPS, segs, frames_of, build
