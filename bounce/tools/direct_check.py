"""Direction check: is the camera on the thing the line is about? (user rules 2026-12-17, from watching the demo)

`check` already asks "is the object there, is anyone blocked, can we see a face". These five ask what a director asks.
They measure the real cameras of the built scene, so they hold for automatic shots as well as written ones.

  ESTABLISH  "In this town / world / city ...": the first shot is wide, so the viewer sees the place itself
  INTRO      the first time the narrator names a character, that character is the main person in the picture
  SPEAKER    "Mia says / shouted / whispered ...": someone has a "say", and we see that person while they talk
  EMOTION    "Leo hated / cried / was scared ...": the right face, seen close enough to read
  BACKSTEP   nobody walks backwards unless the line says so

    d = direct_check.Director(clip_dir)
    if d.strict: problems += d.check_beat(i, S)        # older videos: print the same lines as advice

A beat can wave one through on purpose, and `check` shows it to the user: "direct_ok": {"EMOTION": "his back is the joke"}
"""
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.join(HERE, "..", "core"), os.path.join(HERE, "..", "moves"), os.path.join(HERE, "..", "camera")):
    if _p not in sys.path:
        sys.path.append(_p)

import plan_story as P  # noqa: E402
import shot_check as SC  # noqa: E402

PLACES = r"town|world|city|village|school|neighbou?rhood|street|country|kingdom|island"
SPEECH = re.compile(r"\b(says|said|saying|shout(s|ed|ing)?|yell(s|ed|ing)?|scream(s|ed|ing)?|whisper(s|ed|ing)?|asks|asked)\b")
BACKING = re.compile(r"\b(back(s|ed|ing)?|backwards?|retreat(s|ed|ing)?|away|flinch(es|ed)?|recoil(s|ed)?)\b")

# (words in the line, faces that show it). Kept to words that are nearly always about how somebody feels.
FEELINGS = (
    (r"hate[sd]?|hating|despised?", "angry|furious|disgust|annoyed"),
    (r"angry|furious|mad at|raged?|enraged", "angry|furious|annoyed"),
    (r"sad|cried|cries|crying|sobbed|sobbing|heartbroken|miserable", "sad|cry"),
    (r"scared|afraid|terrified|frightened|horrified", "scared|shock|worried|nervous"),
    (r"embarrassed|ashamed|humiliated", "embarrass|shy|nervous|worried"),
    (r"shocked|stunned|surprised", "shock|surpris|scared"),
    (r"worried|nervous|anxious", "worried|nervous|scared"),
    (r"happy|delighted|overjoyed|thrilled|laughed|laughing", "happy|laugh|excited|relieved|joy"),
    (r"proud", "confident|happy|smug|smirk"),
    (r"confused|puzzled", "confused|curious|suspicious"),
)


def _norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower())


def _see(actor, t, cam):
    """-> (share of the frame height the body would fill, degrees the face is turned from the lens), or None when
    the head is out of the picture."""
    if not actor.visible_at(t):
        return None
    s = cam.sample(t)
    pos, fwd = list(s["pos"]), SC._norm(SC._sub(s["target"], s["pos"]))
    right = SC._norm(SC._cross(fwd, [0, 0, 1]))
    up = SC._cross(right, fwd)
    b = actor.bounds(t)
    head = list(b["head"])
    rel = SC._sub(head, pos)
    depth = SC._dot(rel, fwd)
    if depth <= 0.1:
        return None
    th = math.tan(math.radians(s["fov"]) / 2)
    y = SC._dot(rel, up) / (depth * th) / 2
    x = SC._dot(rel, right) / (depth * th * SC.ASPECT) / 2
    if abs(x) > 0.5 or abs(y) > 0.5:
        return None
    size = max(0.0, b["top"] - max(b["min"][2], 0.0)) / (depth * 2 * th)
    yaw = actor.world(t)["yaw"]
    v = SC._norm([pos[0] - head[0], pos[1] - head[1], 0.0])
    ang = math.degrees(math.acos(max(-1.0, min(1.0, -math.sin(yaw) * v[0] + math.cos(yaw) * v[1]))))
    return size, ang


def _camera(S, t):
    cam = None
    for t0, c in sorted(S.cuts, key=lambda c: c[0]):
        if cam is None or t0 <= t + 1e-6:
            cam = c
    return cam


def _cast(S):
    return [a for a in S.actors if not getattr(a, "extra", False) and not a.name.startswith("_")]


class Director:
    def __init__(self, clip_dir):
        self.plan = P.Plan(clip_dir)
        self.p = self.plan.p
        self.strict = P.acting2(self.p, clip_dir)
        self.aspect_note = self.p.get("aspect")
        self.first_named = {}                                     # cast name -> (beat, word index)
        for i, b in enumerate(self.p["beats"]):
            for k, w in enumerate(b["text"].split()):
                n = _norm(w)
                n = n[:-2] if n.endswith("'s") else n
                for who in self.p.get("cast", {}):
                    if n == who.lower() and who not in self.first_named:
                        self.first_named[who] = (i, k)

    def waivers(self, i):
        return dict(self.p["beats"][i].get("direct_ok") or {})

    def _when(self, b, spec):
        f0, _f1 = P.frames_of(b["_t0"], b["_t1"])
        return P._at(b, spec, f0 / P.FPS)

    def check_beat(self, i, S):
        b = self.p["beats"][i]
        S.prepare()
        if not S.cuts:
            return []
        out = []
        text = b["text"].lower()
        words = b["text"].split()
        cast = {a.name: a for a in _cast(S)}
        end = max(0.0, S.duration - 0.05)
        clamp = lambda t: min(end, max(0.02, t))  # noqa: E731
        samples = [clamp(k * 0.2) for k in range(int(S.duration / 0.2) + 1)]

        m = re.match(r"\s*in this (%s)\b" % PLACES, text)
        if i == 0 and m:
            t = clamp(0.3)
            sizes = [v[0] for v in (_see(a, t, _camera(S, t)) for a in cast.values()) if v]
            if sizes and max(sizes) > 0.42:
                out.append("ESTABLISH: the line opens with \"in this %s\" but the first shot is close on a person (they fill "
                           "%d%% of the frame). Open wide so the whole %s is in the picture: a shot with \"type\": "
                           "\"establishing\", or a \"cam\" shot from further back, with people moving in it."
                           % (m.group(1), round(max(sizes) * 100), m.group(1)))

        for who, (bi, k) in self.first_named.items():
            if bi != i or (i == 0 and m):
                continue
            t = clamp(self._when(b, "w%d" % k) + 0.2)
            cam = _camera(S, t)
            if who not in cast:
                out.append("INTRO: the line introduces %s but %s is not placed in this beat." % (who, who))
                continue
            mine = _see(cast[who], t, cam)
            rest = [v[0] for n, a in cast.items() if n != who for v in [_see(a, t, cam)] if v]
            if mine is None or mine[1] > 75 or (rest and mine[0] < 0.9 * max(rest)):
                out.append("INTRO: this is the first time the narrator says %r, and the camera is not on them. Cut to them "
                           "at that word: {\"at\": \"w%d\", \"type\": \"medium\", \"on\": \"%s\"}." % (words[k], k, who))

        sp = SPEECH.search(text)
        names = {n.lower() for n in self.p.get("cast", {})}
        calling = len(words) > 0 and all(_norm(w) in names for w in words)
        if sp or calling:
            says = [d for d in b.get("do", []) if d.get("do") == "say" and d.get("who") in cast]
            if not says:
                what = "is somebody calling a name" if calling else "says %r" % sp.group(0)
                out.append("SPEAKER: the line %s but nobody in this beat talks. Give the speaker {\"do\": \"say\", \"until\": ...}, "
                           "a gesture (\"talk\", or \"call\" for shouting), and a shot on them." % what)
            else:
                ok = False
                for d in says:
                    t0 = self._when(b, d.get("at", 0.0))
                    t1 = self._when(b, d["until"]) if "until" in d else t0 + 1.0
                    for t in samples:
                        if t0 - 0.05 <= t <= t1 + 0.05:
                            v = _see(cast[d["who"]], t, _camera(S, t))
                            if v and v[0] >= 0.22 and v[1] <= 70:
                                ok = True
                if not ok:
                    out.append("SPEAKER: %s talks here but we never see their face while they do. Put a shot on them for "
                               "the words they say." % " / ".join(sorted({d["who"] for d in says})))

        for pat, faces in FEELINGS:
            f = re.search(r"\b(%s)\b" % pat, text)
            if not f:
                continue
            shown = [d for d in b.get("do", []) if d.get("face") and re.search(faces, str(d["face"])) and d.get("who") in cast]
            if not shown:
                out.append("EMOTION: the line says %r but nobody gets a face that shows it (one of: %s)."
                           % (f.group(0), faces.replace("|", ", ")))
                continue
            ok = False
            for d in shown:
                t0 = self._when(b, d.get("at", 0.0))
                for t in samples:
                    if t >= t0:
                        v = _see(cast[d["who"]], t, _camera(S, t))
                        if v and v[0] >= 0.72 and v[1] <= 55:
                            ok = True
            if not ok:
                out.append("EMOTION: the line says %r and %s has the face for it, but the camera is too far away or too far "
                           "round to read it. Cut in close from the front: {\"type\": \"close\", \"on\": \"%s\"}."
                           % (f.group(0), shown[0]["who"], shown[0]["who"]))

        if not BACKING.search(text):
            for d in P.auto_body(b, self.strict):
                if d.get("do") == "backwards" and float(d.get("dist", 5.0)) > 0:
                    out.append("BACKSTEP: %s walks backwards and the line never says so. Use a pose for the feeling, or a "
                               "walk that faces the way it goes." % d.get("who"))
                    break

        ok_ = self.waivers(i)
        return [x for x in out if x.split(":")[0] not in ok_]
