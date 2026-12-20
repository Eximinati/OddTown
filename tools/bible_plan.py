"""The novelist's shot list -> the video's plan.json, and the check that nothing it wrote got lost on the way.

    python tools/oddtown.py bible plan <name> --cast tavi=s05:tavi --set loft=kite_loft    write the first plan.json
    python tools/oddtown.py bible todo <name>                                              short list: what is left to build or stage

`draft` fills in everything that can be read off bible/production.json without judgement: every shot on its word with
its framing, faces, spoken lines, sound effects, effects, props, music changes and a lighting mood. From a version 2 bible
it also places everyone on their spots, makes them walk / run / hop where the blocking says, adds the background people
and puts held props in hands. The rest (what hands do with things) stays as notes in each beat's "story" list.
`gaps` is used by `make_video.py check`: a plan written by `draft`, and every plan of a video that requires a story bible,
may not lose the story's music, sound, effects, lighting, walking, interactions or background people; on an older plan
the same findings are only warnings.
"""
import json
import math
import re
import sys
from pathlib import Path

import story_bible

ROOT = Path(__file__).resolve().parents[1]


def _table(rows):
    return [(re.compile(r"\b(?:%s)" % words, re.I), value) for words, value in rows]


# first match wins, so the specific words come before the general ones
SOUNDS = _table([
    (r"door.*(?:slam|shut|clos)|slam.*door", "door_close"), (r"door", "door_open"),
    (r"alarm|siren", "fire_alarm"), (r"shutter|camera", "camera"), (r"footstep|footfall|steps?\b|running feet", "step_concrete"),
    (r"knock|rap(?:s|ping)?\b", "wood_knock"), (r"shatter|smash|break|crumbl", "break"), (r"crack|snap", "snap"),
    (r"clang|clank|metal|chain|sword|blade", "metal"), (r"bell|chime|ding|ping", "ding"),
    (r"plate|dish|cup|bowl|glass clink", "plate"), (r"punch|slap|smack", "punch"),
    (r"thud|thump|crash|slam|boom|impact|land(?:s|ing)?\b", "thud"), (r"whoosh|swish|swoosh|sweep|rush|gust", "whoosh"),
    (r"boing|bounc|spring", "boing"), (r"pop|burst", "pop"), (r"sparkl|shimmer|magic|twinkl", "sparkle"),
    (r"tick|clock", "tick"), (r"click|clack|latch", "click"), (r"rustl|cloth|fabric|paper", "cloth"),
    (r"bird|chirp|crow|caw", "bird"), (r"ris(?:e|ing)|swell|riser", "rise"), (r"drop", "drop"), (r"bus\b|engine", "bus_pass"),
    (r"fall", "fall"), (r"hit|strike", "hit"),
])
EFFECTS = _table([
    (r"vanish|disappear|dissolv|fad(?:e|ing) (?:out|away)", "vanish_burst"), (r"appear|materiali[sz]|pop(?:s|ping)? in|summon", "appear_burst"),
    (r"shockwave|ripple|ring of|blast wave|pressure", "shockwave"), (r"flash|pulse|flicker|lightning|strobe", "light_pulse"),
    (r"dust|mote|spark|particle|snow|ember|petal|ash|steam|smoke|cube", "motes"), (r"glow|light|shine|aura|halo|gleam", "glow"),
])
FACES = _table([
    (r"terrif|horror|petrif", "terror"), (r"shock|startl|stunn|surpris|wide-?eyed|gasp", "shock"),
    (r"furious|rage|livid", "furious"), (r"angry|anger|glar|scowl|fierce", "angry"), (r"annoy|irritat|unimpressed|flat", "annoyed"),
    (r"cry|crying|weep|tears|sobb", "cry"), (r"sad|hurt|grief|heartbr|crushed|lonely|hollow", "sad"),
    (r"nervous|anxious|uneasy|tense", "nervous"), (r"worr|concern|afraid|scared|fear|dread", "worried"),
    (r"smug|smirk|proud|cocky|sly", "smug"), (r"suspici|doubt|narrow", "sus"), (r"love|adoring|smitten", "love"),
    (r"blush|embarrass|fluster|shy", "blushing"), (r"laugh|delight|joy|elated|excited|thrill", "joy"), (r"grin|beam", "grin"),
    (r"happy|smil|warm|relie|content|glad|soft", "happy"), (r"sleep|tired|drowsy|exhaust", "sleep"),
    (r"dizzy|confus|puzzl|baffl", "dizzy"), (r"pain|wince", "pain"),
])
MOODS = _table([
    (r"phonk", "sigma"), (r"uneasy|tense|tension|dark|eerie|suspens|myster|ominous|dread|drone|detuned", "suspense"),
    (r"sad|melanchol|lonely|grief|mourn|aching", "sad"), (r"romantic|love theme", "romantic"),
    (r"funny|comic|playful|silly|bouncy|quirky", "funny"), (r"epic|grand|triumph|battle|choir|huge|majestic", "epic"),
    (r"fast|driving|urgent|racing", "hype"), (r"happy|hopeful|bright|warm|tender|gentle|relief", "happy"),
])
LIGHTS = _table([
    (r"magic|enchant|aurora|otherworld", "magical_discovery"), (r"supernatural|ghost|haunt", "supernatural_mystery"),
    (r"night|moon|midnight", "night_interior"), (r"red|fire|blaze|storm|harsh", "dramatic_confrontation"),
    (r"eerie|dim|shadow|gloom|cold|grey|gray", "suspense"), (r"warm|amber|golden|sunset|dusk|lamp|candle|afternoon", "warm_afternoon"),
    (r"soft|pale|gentle", "emotional_closeup"),
])
SIZE_TYPES = dict(establishing="establishing", wide="wide", full="medium", medium="medium", medium_close="medium_close",
                  close="close", extreme_close="extreme_close", two_shot="two_shot", over_shoulder="medium", pov="close",
                  insert="close", reaction="reaction")
ANGLE_TYPES = dict(low="low_angle", ground="low_angle", high="high_angle", top_down="top_down")
MOVE_TYPES = dict(push_in="push_in", pull_back="pull_back", tracking="tracking")


def _first(table, text):
    return next((value for rx, value in table if rx.search(text or "")), None)


def _sounds():
    import sounds
    return sounds


def _props_known():
    sys.path.insert(0, str(ROOT / "bounce" / "core"))
    import propinfo
    return list(propinfo.PROPS)


def _prop_for(text, known):
    words = set(re.findall(r"[a-z]+", text.lower()))
    words |= {w[:-1] for w in words if w.endswith("s")}
    hits = [k for k in known if set(k.lower().split("_")) <= words]
    return max(hits, key=len) if hits else None


def _set_exists(name):
    base = ROOT / "bounce" / "render" / "setlib"
    if (base / (name + ".py")).is_file():
        return True
    sys.path.insert(0, str(ROOT / "bounce" / "core"))
    import setinfo
    return name in setinfo.SETS


def _mood_for(description):
    """The library mood this cue asks for, or None when the library has no track for it. Never a stand-in mood:
    a romantic scene scored as "happy" is a silent change to the story (OT-ENV-02)."""
    mood = _first(MOODS, description)
    have = {m for row in _sounds().library() for m in row["moods"]}
    return mood if mood in have else None


def _mood_missing(description):
    """The mood a cue names that the library has no track for (shown to the user), else None."""
    mood = _first(MOODS, description)
    return mood if mood and _mood_for(description) is None else None


def _shot(s, start, chars):
    cam, on = s["camera"], [c for c in s["characters"] if c in chars]
    if not on:                                          # nobody in it: a slow look at the place itself
        return {"at": "w%d" % start, "cam": [0, 16, 6], "to": [0, 0, 3], "fov": 45, "move": "push", "amount": 0.12}
    kind = SIZE_TYPES[cam["size"]]
    if cam["size"] in ("full", "medium", "medium_close"):
        kind = ANGLE_TYPES.get(cam["angle"]) or MOVE_TYPES.get(cam["move"]) or kind
    if len(on) == 1:
        kind = "medium" if kind == "two_shot" else kind
        subject = on[0]
    elif kind in ("wide", "establishing", "two_shot", "high_angle", "top_down"):
        subject = on
    else:                                               # a tight shot is about one face: whoever talks, else whoever reacts
        subject = s.get("mouth") or next(iter(s["expressions"]), on[0])
    out = {"at": "w%d" % start, "type": kind, "on": subject}
    moving = {r["who"] for r in s.get("blocking") or [] if r.get("how") != "still"}
    if moving & set(subject if isinstance(subject, list) else [subject]):      # the camera goes with whoever walks
        out["follow"] = True
    if cam["angle"] == "dutch":
        out["roll"] = 7
    if cam["move"] == "orbit":
        out["move"] = "orbit"
    return out


def _groups(shots):
    """Shots -> beats. A new beat at every change of place or music, and at a sentence end once a beat has 3 shots."""
    out = []
    for s in shots:
        last = out[-1][-1] if out else None
        if (last is None or s["location"] != last["location"] or (s["music"] and s["music"] != last["music"])
                or len(out[-1]) >= 5 or (len(out[-1]) >= 3 and re.search(r"[.!?][\"”]?$", last["words"].strip()))):
            out.append([])
        out[-1].append(s)
    return out


SIDE_X = dict(left=4.5, centre=0.0, right=-4.5)               # the camera looks toward -y, so screen left is +x
DEPTH_Y = dict(front=2.0, middle=-1.0, back=-4.0)
GAITS = dict(walk="walk", sneak="walk", run="run")
HOLDS = re.compile(r"\b(?:hold|holds|holding|held|carr(?:y|ies|ying)|grabs?|grabbing|picks? up|clutch(?:es)?|hugs?|lifts?)\b", re.I)


def _spot(mark, taken):
    """'left back' -> (x, y), shifted sideways when somebody already stands there."""
    side, depth = mark.split()
    x, y = SIDE_X[side], DEPTH_Y[depth]
    for dx in (0.0, -2.8, 2.8, -5.6, 5.6):
        if not any(math.hypot(x + dx - ox, y - oy) < 2.5 for ox, oy in taken):
            return round(x + dx, 1), y
    return x, y


BESIDE_ACTS = story_bible.BESIDE


def _block(beat, group, place, here, objects=None, moves=None):
    """Version 2: where everybody stands and every walk, from the shots' blocking."""
    layout = place["layout"]
    at_now = {}                                         # character -> (x, y) as the beat plays
    for s in group:                                     # everybody starts where their first shot has them
        for r in s["blocking"]:
            if r["who"] not in at_now:
                x, y = _spot(layout[r["from"]], at_now.values())
                at_now[r["who"]] = (x, y)
                beat["place"][r["who"]] = [x, y, round(x * 4)]
    word = 0
    for s in group:
        at = "w%d" % word
        for r in s["blocking"]:
            if r["how"] == "still":
                continue
            who = r["who"]
            x0, y0 = at_now[who]
            x, y = _spot(layout[r["to"]], [p for c, p in at_now.items() if c != who])
            if r["how"] == "hop":
                beat["do"].append({"who": who, "do": "jump", "dx": round(x - x0, 1), "dy": round(y - y0, 1), "at": at})
            elif r["how"] == "backwards":
                dist = math.hypot(x - x0, y - y0) or 1.0
                beat["do"].append({"who": who, "do": "turn", "yaw": round(math.degrees(math.atan2((x - x0) / dist, (y0 - y) / dist))), "at": at})
                beat["do"].append({"who": who, "do": "backwards", "dist": round(dist, 1), "dur": round(max(0.8, dist / 3), 1), "at": at})
            else:
                beat["do"].append({"who": who, "do": GAITS[r["how"]], "to": [x, y], "at": at})
            at_now[who] = (x, y)
        if objects is not None:
            _perform(beat, s, word, layout, objects, at_now, moves)
        word += len(s["words"].split())


ACT_VERBS = {"trim": "trim", "push": "push_lamp", "struggle": "struggle", "jump": "jump", "cheer": "pose", "cower": "pose", "recoil": "pose"}
ACT_POSES = {"cheer": "cheer", "cower": "cower", "recoil": "recoil"}
GESTURES = {"cry": "cry", "laugh": "laugh", "shout": "call", "talk": "talk", "nod": "yes", "shake_head": "no", "wave": "wave"}


def _perform(beat, s, word, layout, objects, at_now, moves):
    """Version 3: the shot's `performance` and `object_moves` -> plan.json verbs. Whoever uses a thing stands beside it, turned to it."""
    n = len(s["words"].split())
    end = "w%d" % (word + n)
    here = lambda m: _spot(layout[m], [])                                    # noqa: E731
    spot = lambda x: here(x) if x in layout else here(objects[x]["at"]) if x in objects and objects[x].get("at") in layout else None   # noqa: E731
    for r in s.get("performance") or []:
        who, act = r["who"], r["act"]
        at = "w%d" % (word + int(r.get("at", 0)))
        thing = spot(r["with"]) if isinstance(r.get("with"), str) else None
        if act in BESIDE_ACTS and thing:
            side = 1.0 if thing[0] < 0 else -1.0                            # stand on the side nearer the middle of the picture
            x, y = round(thing[0] + side * 2.4, 1), thing[1]
            if at_now.get(who) is None or math.hypot(at_now[who][0] - x, at_now[who][1] - y) > 1.0:
                beat["do"].append({"who": who, "do": "walk", "to": [x, y], "at": at})
                at = "w%d+0.9" % (word + int(r.get("at", 0)))
            beat["do"].append({"who": who, "do": "turn", "yaw": round(-55 * (-side)), "at": at})
            at_now[who] = (x, y)
        if act in ("dragged", "pull"):
            x, y = spot(r["to"])
            beat["do"].append({"who": who, "do": act, "to": [x, y], "dur": float(r.get("seconds", max(1.2, n * 0.33))), "at": at})
            at_now[who] = (x, y)
        elif act == "count":
            beat["do"].append({"who": who, "do": "count", "points": [list(spot(p)) for p in r["points"]], "at": at, "until": end})
        elif act in ("trim", "push", "struggle"):
            beat["do"].append({"who": who, "do": ACT_VERBS[act], "at": at, "until": end})
        elif act == "pull" or act == "dragged":
            pass
        elif act in ACT_POSES:
            beat["do"].append({"who": who, "do": "pose", "pose": ACT_POSES[act], "at": at})
        elif act == "jump":
            beat["do"].append({"who": who, "do": "jump", "dx": 0.0, "dy": 0.0, "height": 2.0, "at": at})
        elif act == "fall":
            beat["do"].append({"who": who, "do": "fall_back", "at": at})
        elif act in GESTURES:
            beat["do"].append({"who": who, "do": "gesture", "kind": GESTURES[act], "at": at, "until": end})
        elif act == "point" and thing:
            beat["do"].append({"who": who, "do": "point", "xy": [thing[0], thing[1]], "at": at})
        elif act == "look":
            beat["do"].append({"who": who, "do": "look", "turn": round(-20 * (1 if (thing or (0, 0))[0] < at_now.get(who, (0, 0))[0] else -1)), "nod": -5, "at": at})
        elif act == "hold":
            beat["do"].append({"who": who, "do": "hold", "item": r["with"], "arm": "down", "at": at})
        elif act == "sit":
            beat["do"].append({"who": who, "do": "sit", "on": r.get("with", "floor"), "at": at})
        elif act == "dance":                                                # the person keeps still; their shadow dances on a wall
            x, y = at_now.get(who, (0.0, 0.0))
            beat.setdefault("_dancers", []).append((who, word, n, x, y))
    for r in s.get("object_moves") or []:
        moves.append((r, word, n))


def _object_props(beat, moves, props, layout, objects, known, at_now):
    """Version 3: paths and show / hide for the props that move, and the shadow dancers."""
    out = []
    for r, word, n in moves:
        key = _prop_for(objects[r["object"]]["name"], known)
        if key is None:
            continue
        def pos(m, default):
            if isinstance(m, str) and m.startswith("hand:"):
                x, y = (beat["place"].get(m[5:]) or [default[0], default[1]])[:2]
                return (x + 0.8, y, 2.6)
            return (*_spot(layout[m], []), 0.0) if m in layout else (*default, 0.0)
        a, b = pos(r.get("from"), (0.0, 1.0)), pos(r.get("to"), (0.0, 1.0))
        t0, t1 = "w%d" % (word + int(r.get("at", 0))), "w%d" % (word + n)
        p = dict(props.get(key) or {"prop": key, "pos": [a[0], a[1], a[2]]})
        how = r["how"]
        if how in ("rolls", "slides", "falls", "flies", "moves"):
            lift = 0.9 if how in ("rolls", "falls") else 0.0
            p["path"] = [[t0, a[0], a[1], 0, a[2]], [t0 + "+0.5", (a[0] * 2 + b[0]) / 3, (a[1] * 2 + b[1]) / 3, 0, lift], [t1, b[0], b[1], 0, b[2]]]
            p["show"] = t0
        elif how == "appears":
            p["show"] = t0
        elif how in ("vanishes", "snaps"):
            p["hide"] = t0
        elif how == "swings":
            p["path"] = [[t0, a[0], a[1], 90, a[2], 0]] + [["%s+%.1f" % (t0, 0.4 * i), a[0], a[1], 90, a[2], (35 if i % 2 else -35)] for i in range(1, 6)]
        props[key] = p
    for who, word, n, x, y in beat.pop("_dancers", []):
        out.append({"prop": "shadow_wall", "pos": [round(x - 3.0, 1), round(y - 0.3, 1), 0]})
        for i in range(int(n * 0.33 / 0.34) + 1):
            out.append({"prop": "shadow_kid_" + "abc"[i % 3], "pos": [round(x - 3.0, 1), round(y, 1), 0],
                        "show": "w%d+%.2f" % (word, i * 0.34), "hide": "w%d+%.2f" % (word, (i + 1) * 0.34)})
    return out


def _prop_spot(key, group, named, known, beat, set_name, k):
    """A prop nobody holds: on the nearest table or counter of the set, else just in front of whoever uses it."""
    who = next((r["who"] for s in group for r in s.get("interactions") or []
                if _prop_for(named.get(r["with"], ""), known) == key and r["who"] in beat["place"]), None)
    x, y = beat["place"][who][:2] if who else (2.4 + 1.5 * k, 0.0)
    sys.path.insert(0, str(ROOT / "bounce" / "core"))
    import propinfo
    tops = propinfo.SURFACES.get(set_name) or {}
    if tops:
        def near(box):
            x0, y0, x1, y1, _ = box
            return min(max(x, x0 + 0.4), x1 - 0.4), min(max(y, y0 + 0.4), y1 - 0.4)
        box = min(tops.values(), key=lambda b: math.hypot(near(b)[0] - x, near(b)[1] - y))
        px, py = near(box)
        return [round(px, 1), round(py, 1), box[4]]
    return [round(x, 1), round(y + 1.0, 1), 0] if who else [round(x, 1), 2.6, 0]


def _place(ids):
    out = {}
    for k, c in enumerate(ids):
        row, col = divmod(k, 4)
        n = min(4, len(ids) - row * 4)
        x = round((col - (n - 1) / 2) * 3.6, 1)
        out[c] = [x, round(0.5 - row * 3.5, 1), round(-x * 3)]
    return out


def draft(clip, cast, sets):
    """-> (plan, notes). cast: bible character id -> avatar. sets: bible location id -> set name."""
    clip = Path(clip)
    problems = story_bible.check(clip)
    if problems:
        raise ValueError("fix `bible check` first (%d problem(s)): %s" % (len(problems), problems[0]))
    data = story_bible.load(clip)[0]
    ids = [c["id"] for c in data["characters"]]
    missing = [c for c in ids if c not in cast]
    if missing:
        raise ValueError("every character needs a body: add %s\n(see who exists with `oddtown.py assets --category character`; "
                         "build the ones who don't first)" % " ".join("--cast %s=<character>" % c for c in missing))
    places = {p["id"]: p for p in data["locations"]}
    cues = {m["id"]: m["description"] for m in data["music_cues"]}
    wrong = [k for k in list(cast) if k not in ids] + [k for k in sets if k not in places]
    if wrong:
        raise ValueError("not in the story bible: %s (characters: %s; places: %s)" % (", ".join(wrong), ", ".join(ids), ", ".join(places)))
    known, notes, beats, mood, first_mood = _props_known(), [], [], None, None
    named = {o["id"]: o["name"] for o in data.get("objects") or []}
    v2 = data.get("version") in (2, 3)
    objects = {o["id"]: o for o in data.get("objects") or []}
    set_of = {}
    for loc in places:
        name = sets.get(loc, loc)
        if _set_exists(name):
            set_of[loc] = name
        elif loc in sets:
            raise ValueError("there is no set called %r: build it first (bounce/STORY_PIPELINE.md, section 0d)" % name)
        else:
            set_of[loc] = "baseplate"
            notes.append("build the place %r (%s), then set it on its beats" % (places[loc]["name"], places[loc]["description"][:90]))
    for group in _groups(data["shots"]):
        loc = group[0]["location"]
        here = list(dict.fromkeys(c for s in group for c in s["characters"]))
        beat = {"text": " ".join(s["words"].strip() for s in group), "set": set_of[loc], "place": {} if v2 else _place(here),
                "do": [], "shots": [], "story": []}
        if v2:
            beat["life"] = list(places[loc]["extras"])
            town_people = len(places[loc].get("background_people") or [])
            if sum(beat["life"]) < town_people:               # version 3: every named town person is somebody on screen
                beat["life"][0] += town_people - sum(beat["life"])
            moves = []
            _block(beat, group, places[loc], here, objects if data.get("version") == 3 else None, moves)
        light = _first(LIGHTS, group[0]["time_weather"]) or _first(LIGHTS, places[loc]["lighting"]) or "bright_everyday"
        beat["lighting"] = light
        cue = next((s["music"] for s in group if s["music"]), None)
        new = _mood_for(cues[cue]) if cue else None
        if new and new != mood:
            mood = new
            if first_mood is None:
                first_mood = mood
            else:
                beat["music"] = mood
        sfx, fx, props, hits, word = [], [], {}, [], 0
        for s in group:
            at = "w%d" % word
            if s.get("hit") is True:
                hits.append(at)
            beat["shots"].append(_shot(s, word, here))
            for c, face in s["expressions"].items():
                beat["do"].append({"who": c, "do": "face", "face": _first(FACES, face) or "neutral", "at": at})
            n = len(s["words"].split())
            if s["mouth"]:
                beat["do"].append({"who": s["mouth"], "do": "say", "at": at, "until": "w%d" % (word + n)})
                if not any(r["who"] == s["mouth"] and r.get("how") != "still" for r in s.get("blocking") or []):
                    loud = "!" in s["words"] or re.search(r"\b(shout|yell|scream|call)", s["words"], re.I)
                    beat["do"].append({"who": s["mouth"], "do": "gesture", "kind": "call" if loud else "talk",
                                       "at": at, "until": "w%d" % (word + n)})
            for name in list(dict.fromkeys(filter(None, (_first(SOUNDS, x) for x in s["sfx"]))))[:2]:
                sfx.append([name, at, 0.5])
            kind = next(filter(None, (_first(EFFECTS, x) for x in s["vfx"])), None)
            if kind and s["characters"]:
                fx.append({"kind": kind, "at": at, "on": s["characters"][0]})
            held = set()
            for r in s.get("interactions") or []:
                key = _prop_for(named.get(r["with"], ""), known)
                if key and HOLDS.search(r["how"]):
                    beat["do"].append({"who": r["who"], "do": "hold", "item": key, "at": at})
                    held.add(key)
            for x in s["props"]:
                key = _prop_for(named.get(x, x), known)
                if key and key not in props and key not in held:
                    props[key] = {"prop": key, "pos": _prop_spot(key, group, named, known, beat, set_of[loc], len(props))}
            note = {"at": at, "action": s["action"], "framing": s["framing"], "background": s["background"]}
            if v2:
                note["blocking"] = ["%s: %s" % (r["who"], "stays at %s" % r["to"] if r["how"] == "still" else
                                                "%s from %s to %s" % (r["how"], r["from"], r["to"])) for r in s["blocking"]]
                if s["interactions"]:
                    note["interactions"] = ["%s + %s: %s" % (r["who"], named.get(r["with"], r["with"]), r["how"]) for r in s["interactions"]]
            beat["story"].append(note)
            word += n
        if hits:
            beat["hit"] = hits
        if sfx:
            beat["sfx"] = sfx
        if fx:
            beat["fx"] = fx
        if v2 and data.get("version") == 3:
            extra = _object_props(beat, moves, props, places[loc]["layout"], objects, known, None)
            props = {**props, **{"%s#%d" % (e["prop"], i): e for i, e in enumerate(extra)}}
        if props:
            beat["props"] = list(props.values())
        beats.append(beat)
    plan = {"from_bible": True, "acting": 2, "cast": dict(cast), "beats": beats}
    sizes = {c["id"]: story_bible.HEIGHTS[c["height"]] for c in data["characters"] if c.get("height") in story_bible.HEIGHTS}
    if any(v != 1.0 for v in sizes.values()):
        plan["scale"] = sizes
    if first_mood:
        plan["music"] = first_mood
    elif cues:
        notes.append("none of the story's music cues matches a song in the library: ask the user for a track")
    return plan, notes


def write(clip, cast, sets, replace=False):
    """Write plan.json. A plan somebody has already staged is only replaced with replace=True, and is kept as a backup."""
    path = Path(clip) / "plan.json"
    plan, notes = draft(clip, cast, sets)
    if path.is_file():
        old = json.loads(path.read_text(encoding="utf-8"))
        staged = old.get("cast") or any(b.get("do") or b.get("place") or b.get("shots") for b in old.get("beats", []))
        if staged and not replace:
            raise ValueError("this video is already staged. Nothing was changed. Add --replace to start again from the story "
                             "bible (the current plan.json is kept as a backup).")
        if staged:
            n = 1
            while (path.parent / ("plan.backup-%d.json" % n)).exists():
                n += 1
            (path.parent / ("plan.backup-%d.json" % n)).write_bytes(path.read_bytes())
            notes.append("the old plan is kept as plan.backup-%d.json" % n)
    path.write_text(json.dumps(plan, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    beats = plan["beats"]
    count = lambda key: sum(len(b.get(key, [])) for b in beats)  # noqa: E731
    head = "plan.json written: %d beats, %d shots, %d sound effects, %d effects, %d props, music %s, lighting on every beat" % (
        len(beats), count("shots"), count("sfx"), count("fx"), count("props"), plan.get("music") or "not chosen")
    return "\n".join([head] + ["TO DO: " + x for x in notes] +
                     ["Next: stage what the characters DO (each beat's \"story\" list says what), build what `bible todo` lists, "
                      "then `make_video.py check` until it says 0 problem(s)."])


# ------------------------------------------------------------------ the short checklist, and the check

def _staged(clip):
    try:
        return json.loads((Path(clip) / "plan.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def todo(clip):
    """The whole bible as one short list, ticked from what exists and what plan.json already has. -> text"""
    data, bad = story_bible.load(clip)
    if data is None:
        raise ValueError(bad)
    plan = _staged(clip)
    beats = plan.get("beats", [])
    cast, used_sets = plan.get("cast") or {}, {b.get("set") for b in beats}
    out = []

    def section(title, rows):
        if rows:
            out.append("%s (%d/%d)" % (title, sum(1 for ok, _ in rows if ok), len(rows)))
            out.extend("  [%s] %s" % ("x" if ok else " ", text) for ok, text in rows)

    section("Characters", [(c["id"] in cast, "%s%s" % (c["name"], " -> " + cast[c["id"]] if c["id"] in cast else ": build or pick a body"))
                           for c in data["characters"]])
    section("Places", [(_set_exists(p["id"]) or (bool(used_sets - {"baseplate", None}) and "baseplate" not in used_sets),
                        p["name"]) for p in data["locations"]])
    known = _props_known()
    objects = {o["id"]: o for o in data.get("objects") or []}
    seen = {}
    for s in data["shots"]:
        for x in s["props"]:
            o = objects.get(x)
            name = o["name"] if o else x.strip().lower()
            key = _prop_for(name, known)
            how = "%s: build it (%s. It %s)" % (name, o["look"], o["works"]) if o else "%s: build it" % name
            seen.setdefault(key or name, (bool(key), key or how))
    section("Props", list(seen.values()))
    for p in data["locations"]:
        rows = p.get("set_dressing") or []
        if rows:
            out.append("In the background of %s: put these in the set" % p["name"])
            out.extend("  - %s (%s): %s" % (r["name"], r["where"], r["look"]) for r in rows)
    for title, field, table, none in (("Effects", "vfx", EFFECTS, "build it"), ("Sounds", "sfx", SOUNDS, "no matching sound")):
        found, missing = {}, {}
        for s in data["shots"]:
            for x in s[field]:
                k = _first(table, x)
                (found if k else missing).setdefault(k or x.strip().lower(), 0)
                (found if k else missing)[k or x.strip().lower()] += 1
        rows = [(True, "%s (%d)" % kv) for kv in sorted(found.items())]
        rows += [(False, "%s: %s" % (x, none)) for x in list(missing)[:12]]
        if len(missing) > 12:
            rows.append((False, "... and %d more" % (len(missing) - 12)))
        section(title, rows)
    section("Music", [(bool(_mood_for(m["description"])), "%s -> %s" % (m["description"][:70], _mood_for(m["description"]) or (
        "no %s track in the library: ask the user for one" % _mood_missing(m["description"]) if _mood_missing(m["description"])
        else "ask the user for a track")))
                      for m in data["music_cues"]])
    proj = story_bible._json(Path(clip) / "project.json") or {}
    out.extend(capability_report(data, cast, seen, proj.get("renderer") if isinstance(proj, dict) else None))
    return "\n".join(out)


# Pair interactions the novelist may write in `interactions[].how`. (regex, existing plan verb or None, note)
INTERACTIONS = [
    (r"\bhug|embrac|wraps? (?:his|her|their|both) arms", "hug", "plan verb `hug`, staged by hand (partners can stand too far apart)"),
    (r"\bhands? (?:over|.{0,12}\bgives?)|\bgives?\b|\bpasses?\b", "give", "plan verb `give`"),
    (r"\bhelps? .{0,12}\bup\b|pulls? .{0,10} to (?:her|his|their) feet", "help_up", "plan verb `help_up`"),
    (r"\bkiss", None, "a kiss"), (r"hold(?:s|ing)? hands|hand in hand|takes? (?:his|her|their) hand|laces? .{0,8}fingers", None,
                                     "holding hands"),
    (r"head on .{0,12}shoulder|leans? (?:on|against) (?:him|her|them)", None, "leaning on someone"),
    (r"dances? (?:with|together)|slow dance|waltz", None, "a partner dance"),
    (r"cups? (?:his|her|their) (?:face|cheek)|forehead|brushes? (?:his|her|their) (?:hair|cheek)", None, "a face or hair touch"),
]
HANDLED_ACTS = {"sit", "jump", "trim", "push", "count", "struggle", "dragged", "pull", "point", "hold", "look", "cheer", "cower",
                "recoil", "fall", "cry", "laugh", "shout", "talk", "nod", "shake_head", "wave", "dance"}      # what _perform stages
CAMERA_MOVES = {"static", "push_in", "pull_back", "tracking", "orbit"}                                         # what _shot converts
CAMERA_APPROX = {"over_shoulder": "medium", "pov": "close", "insert": "close"}
NOT_CHECKED = ("Not checked automatically: free-text action, gesture, framing and background descriptions; whether acting reads; "
               "interactions worded in other ways than the ones listed in tools/bible_plan.py (INTERACTIONS). Look at stills.")


def capability_report(data, cast, props_seen, renderer=None):
    """The 'Before production' block (production/RULES.md, R6), from the existing registries: what exists (cast records, sets,
    props, effects, faces, lighting presets, camera conversions, staged acts, plan verbs for pair interactions, renderers) and what
    does not. Split into reusable assets (build through the extension points, register, tell the user), engine capability (report
    and ask before writing engine code) and things to ask the user for. Automatic detection is partial: the report says what it
    does not check instead of claiming that nothing is missing. Nothing here changes the story."""
    names = {c["id"]: c.get("name", c["id"]) for c in data["characters"]}
    assets = ["character %s: a body (copy the nearest cast record; production/cards/character.md)" % c["name"]
              for c in data["characters"] if c["id"] not in cast]
    assets += ["place %s: a set (production/cards/environment.md)" % p["name"] for p in data["locations"] if not _set_exists(p["id"])]
    assets += ["prop %s" % (how.split(":")[0]) for ok, how in props_seen.values() if not ok]
    engine, by_hand, supply = [], [], []

    def add(rows, text):
        if text not in rows:
            rows.append(text)

    if renderer == "threejs":
        add(engine, "renderer: Three.js draws diagnostic previews only (Style 02 R6 characters, classroom, pizza box; not yet "
                    "visually verified against Blender); effects, held items and other sets are missing and listed at render "
                    "time; Three.js finals are blocked (docs/RENDERER_MATRIX.md)")
    for s in data["shots"]:
        for x in s["vfx"]:
            if not _first(EFFECTS, x):
                add(engine, "effect: " + x.strip().lower())
        for x in s["sfx"]:
            if not _first(SOUNDS, x):
                add(supply, "sound: " + x.strip().lower())
        for who, face in (s.get("expressions") or {}).items():
            if isinstance(face, str) and not _first(FACES, face):
                add(engine, "face: %s (no matching face in the library)" % face.strip().lower())
        cam = s.get("camera") or {}
        if cam.get("size") in CAMERA_APPROX:
            add(engine, "camera: %s is drawn as a %s shot (no true %s yet)" % (cam["size"], CAMERA_APPROX[cam["size"]], cam["size"]))
        if cam.get("move") and cam["move"] not in CAMERA_MOVES:
            add(by_hand, "camera move %s: not converted by bible plan; set it in plan.json by hand or accept a cut" % cam["move"])
        for r in s.get("performance") or []:
            if r.get("act") not in HANDLED_ACTS:
                add(engine, "act: %s (no staged movement)" % r.get("act"))
        for r in s.get("interactions") or []:
            if r.get("with") not in names:
                continue                                   # objects and set dressing: staged by hand, covered by props above
            how = str(r.get("how") or "")
            pair = "%s with %s" % (names.get(r.get("who"), r.get("who")), names[r["with"]])
            hit = next(((verb, note) for rx, verb, note in INTERACTIONS if re.search(rx, how, re.I)), None)
            if hit is None:
                add(by_hand, "interaction (%s): \"%s\" is not recognised automatically; stage and check it by hand" % (pair, how[:60]))
            elif hit[0] is None:
                add(engine, "interaction: %s (%s): no verb exists" % (hit[1], pair))
            else:
                add(by_hand, "interaction (%s): %s" % (pair, hit[1]))
    for p in data["locations"]:
        if not _first(LIGHTS, p.get("lighting") or "") and not re.search(r"bright|day|noon|morning|sun", p.get("lighting") or "", re.I):
            add(by_hand, "lighting at %s: %r has no matching preset; bright_everyday is used unless you set one" % (
                p["name"], (p.get("lighting") or "")[:40]))
    supply += ["music: %s" % m["description"][:60] for m in data["music_cues"] if not _mood_for(m["description"])]
    rows = ["", "Before production (R6 in production/RULES.md: settle these before voice or any render)"]
    if assets:
        rows.append("  Reusable assets to build and register, then tell the user in one line:")
        rows += ["    - " + a for a in assets]
    if engine:
        rows.append("  Engine capability (new code): report to the user and ask before building; offer an existing alternative only")
        rows.append("  if it keeps the approved story:")
        rows += ["    - " + e for e in engine[:16]] + (["    - ... and %d more" % (len(engine) - 16)] if len(engine) > 16 else [])
    if by_hand:
        rows.append("  Staged by hand with what exists (check in a still):")
        rows += ["    - " + x for x in by_hand[:12]] + (["    - ... and %d more" % (len(by_hand) - 12)] if len(by_hand) > 12 else [])
    if supply:
        rows.append("  Ask the user to supply (never substitute a weaker one):")
        rows += ["    - " + x for x in supply[:12]]
    if not (assets or engine or by_hand or supply):
        rows.append("  The automatic checks found nothing missing.")
    rows.append("  " + NOT_CHECKED)
    return rows


def gaps(clip):
    """-> (problems, warnings) for `make_video.py check`: what the story asked for and plan.json does not have."""
    clip = Path(clip)
    data, _ = story_bible.load(clip)
    plan = _staged(clip)
    if data is None or not plan or not isinstance(data.get("shots"), list):
        return [], []
    try:
        shots, beats = data["shots"], plan.get("beats", [])
        waived = plan.get("story_waived") or {}
        found = {}
        has_music = plan.get("music") or any(b.get("music") for b in beats) or list((clip / "audio").glob("music.*"))
        if any(_mood_for(m.get("description", "")) for m in data.get("music_cues") or []) and not has_music:
            found["music"] = "the story has music and this video has none: set \"music\" in plan.json"
        lacking = sorted({_mood_missing(m.get("description", "")) for m in data.get("music_cues") or []} - {None})
        if lacking and not has_music:
            found["music"] = ("the story asks for %s music and the library has no such track: ask the user for one "
                              "(python tools/sounds.py add <file> --mood <mood>)" % " and ".join(lacking))
        want = sum(1 for s in shots if any(_first(SOUNDS, x) for x in s.get("sfx") or []))
        have = sum(len(b.get("sfx") or []) + sum(1 for d in b.get("do") or [] if d.get("do") == "sfx") for b in beats)
        if want >= 4 and have < want / 2:
            found["sounds"] = "the story has sound effects in %d shots and this video has %d" % (want, have)
        want = sum(1 for s in shots if s.get("characters") and any(_first(EFFECTS, x) for x in s.get("vfx") or []))
        have = sum(len(b.get("fx") or []) for b in beats)
        if want >= 3 and have < want / 3:
            found["effects"] = "the story has visual effects in %d shots and this video has %d" % (want, have)
        if beats and not any(b.get("lighting") or b.get("look") for b in beats):
            found["lighting"] = "the story describes the light and no beat has a \"lighting\""
        if data.get("version") in (2, 3) and beats:
            verbs = [d.get("do") for b in beats for d in b.get("do") or []]
            want = sum(1 for s in shots for r in s.get("blocking") or [] if r.get("how") != "still")
            have = sum(1 for v in verbs if v in ("walk", "run", "scurry", "carry", "backwards", "jump", "ride", "slide"))
            if want and have < math.ceil(want / 2):
                found["walking"] = ("the story has characters moving from place to place %d time(s) and this video has %d: "
                                    "add the walks (each beat's \"story\" list says who goes where)" % (want, have))
            want = sum(1 for s in shots if s.get("interactions"))
            have = sum(1 for v in verbs if v in ("hold", "give", "point", "sit", "eat", "carry", "help_up", "pose", "look", "ride", "lie", "wave"))
            if want and have < math.ceil(want / 3):
                found["interactions"] = ("characters touch or use things in %d shot(s) of the story and this video has %d such action(s): "
                                         "stage them (each beat's \"story\" list says what)" % (want, have))
            peopled = {p["id"] for p in data.get("locations") or [] if sum(p.get("extras") or [])}
            if peopled and all(b.get("life") == [0, 0] for b in beats):
                found["background people"] = "the story has people in the background and every beat says \"life\": [0, 0]"
        empty = [i for i, b in enumerate(beats) if b.get("set", "baseplate") == "baseplate"]
        if empty and not all(p.get("id") == "baseplate" for p in data.get("locations") or []):
            found["places"] = "beat%s %s still on the empty baseplate: build the place from the story" % (
                "s" if len(empty) > 1 else "", ", ".join(map(str, empty[:8])))
    except (AttributeError, TypeError, KeyError) as e:          # a bible that does not pass `bible check`
        return [], ["the story bible could not be compared (%s): run `oddtown.py bible check`" % e]
    msgs = [text for key, text in found.items() if not str(waived.get(key) or "").strip()]
    if plan.get("from_bible") or story_bible.required(clip):
        return msgs, []
    return [], msgs
