"""Checks the novelist's story bible (bounce/clips/<name>/bible/) and tracks how every element of it gets on screen.

    python tools/oddtown.py bible check <name>      files complete, shot words spell the narration, references real
    python tools/oddtown.py bible needs <name>      list everything the shots ask for -> bible/coverage.json
    python tools/oddtown.py bible covered <name>    fails while anything is unresolved or was swapped without the user's yes

The novelist never looks at the engine, so this is where its story meets what exists. coverage.json entries:
  status "have"        asset_id = real id(s) from `oddtown.py assets`
         "build"       note = what has to be made (becomes "have" once it is registered)
         "substitute"  note = what is used instead, user_said = the user's own yes
         "drop"        user_said = the user's own yes
"""
import json
import math
import re
from pathlib import Path

FILES = ("brief.md", "world.md", "characters.md", "novel.md", "narration.txt", "production.json")
SIZES = ("establishing", "wide", "full", "medium", "medium_close", "close", "extreme_close", "two_shot", "over_shoulder",
         "pov", "insert", "reaction")
ANGLES = ("eye", "low", "high", "ground", "top_down", "dutch")
MOVES = ("static", "push_in", "pull_back", "pan", "tilt", "tracking", "orbit", "crane", "handheld", "whip_pan")
TEXT_FIELDS = ("time_weather", "framing", "action", "background", "transition")
LIST_FIELDS = ("characters", "props", "vfx", "sfx")
MAX_SHOT_SECONDS = 3.0
STATUSES = ("unresolved", "have", "build", "substitute", "drop")
HOWS = ("still", "walk", "run", "sneak", "hop", "backwards")
# the director's acting words (version 3): plain English, what a body does. bible_plan.py turns each into movement.
ACTS = ("sit", "jump", "trim", "push", "count", "struggle", "dragged", "pull", "point", "hold", "look", "cheer", "cower", "recoil",
        "fall", "cry", "laugh", "shout", "talk", "nod", "shake_head", "wave", "dance")
BESIDE = ("trim", "push", "pull")                       # done standing right beside the thing they use (with = a layout spot or object)
OBJECT_HOWS = ("rolls", "slides", "falls", "flies", "swings", "appears", "vanishes", "snaps", "moves")
# a verb in the narration needs a picture of a body doing it: word -> what must be staged in that shot
VERB_NEEDS = [(r"\b(?:trims?|trimming|tends?|snuffs?)\b", ("trim",)), (r"\bcount(?:s|ing)?\b", ("count",)),
              (r"\bdrag(?:s|ging|ged)?\b", ("dragged", "pull")), (r"\bpull(?:s|ing|ed)?\b", ("pull", "dragged")),
              (r"\b(?:swings?|swinging|pushes|pushing)\b", ("push", "swings")), (r"\bdanc(?:e|es|ing|ed)\b", ("dance", "jump", "cheer")),
              (r"\b(?:snaps?|snapped|breaks?)\b", ("snaps",)), (r"\b(?:tries|trying|stuck|cannot|can't|will not|won't)\b", ("struggle",)),
              (r"\bsits?\b|\bsat\b", ("sit",)), (r"\broll(?:s|ed|ing)?\b", ("rolls",))]
MARK = re.compile(r"^(left|centre|right) (front|middle|back)$")
_WRITER = r"(?:the )?(?:story ?writer|novelist|story bible|bible)"
QUICK_WORDS = re.compile(r"\b(?:quick (?:one|video|version|test)|make it quick|just (?:a )?quick|(?:skip|without|no) %s|jaldi)\b" % _WRITER, re.I)


# "Mia said it all day long": nobody is quoted, but we watch Mia talk
_SPEAKING = re.compile(r"\b(says|said|saying|shout(s|ed|ing)?|yell(s|ed|ing)?|scream(s|ed|ing)?|whisper(s|ed|ing)?|asks|asked|call(s|ed|ing)? (out|your|his|her|their))\b|!", re.I)

def _json(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def required(clip):
    """Videos started since 2026-12-17 carry this in their record. Older ones are left as they were."""
    return _json(Path(clip) / "project.json").get("bible_required") is True


def quick(clip):
    """True when plan.json holds the user's own words asking for a video without the novelist. `true` is not their words."""
    said = _json(Path(clip) / "plan.json").get("quick")
    return isinstance(said, str) and bool(QUICK_WORDS.search(said))


def gate(clip):
    """Why this video may not be checked clean or drawn yet; empty = the novelist has done its job, or is not required."""
    if not required(clip) or quick(clip):
        return []
    if not (Path(clip) / "bible" / "production.json").is_file():
        return ["this video has no story bible yet. Run the novelist first: production/workflows/story_bible.md (the user's own "
                "script too, with `script_mode: locked`). Only if the USER asked for a quick one without it: put their words in "
                "plan.json as \"quick\": \"<what they said>\""]
    return ["story bible: " + p for p in check(clip)]


def _text(path):
    return path.read_text(encoding="utf-8-sig") if path.is_file() else ""


def brief_fields(text):
    """'key: value' lines at the top of brief.md that the checks rely on (written by the producer, not the novelist)."""
    return {k: v.strip() for k, v in re.findall(r"^(script_mode|target_words|words_per_second|bible_mode):[ \t]*(\S+)", text, re.M)}


def dialogue_flags(tokens):
    """True for each word that sits inside double quotes."""
    inside, flags = False, []
    for tok in tokens:
        spoken = inside
        for ch in tok:
            if ch == "“":
                inside, spoken = True, True
            elif ch == "”":
                inside, spoken = False, True
            elif ch == '"':
                inside, spoken = not inside, True
        flags.append(spoken)
    return flags


def _items(data, key, fields, problems):
    """A top-level list of objects with unique ids -> {id: object}."""
    rows = data.get(key)
    if not isinstance(rows, list):
        problems.append("production.json: %r must be a list" % key)
        return {}
    got = {}
    for i, row in enumerate(rows):
        if not isinstance(row, dict) or not isinstance(row.get("id"), str) or not row["id"]:
            problems.append("production.json: %s[%d] needs a text id" % (key, i))
            continue
        if row["id"] in got:
            problems.append("production.json: %s id %r is used twice" % (key, row["id"]))
        got[row["id"]] = row
        for f in fields:
            if not isinstance(row.get(f), str) or not row[f].strip():
                problems.append("production.json: %s %r needs %r" % (key, row["id"], f))
    return got


def load(clip):
    """-> (production dict or None, problem or None)"""
    path = Path(clip) / "bible" / "production.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except OSError:
        return None, "bible/production.json is missing"
    except ValueError as e:
        return None, "bible/production.json is not valid JSON: %s" % e
    if not isinstance(data, dict):
        return None, "bible/production.json must be an object"
    return data, None


def _staging_detail(data, chars, problems):
    """Version 2: how things are made, what is in the background, who walks where and who touches what."""
    objects = _items(data, "objects", ("name", "look", "works"), problems)
    layouts, dressing = {}, {}
    for p in data.get("locations") if isinstance(data.get("locations"), list) else []:
        if not isinstance(p, dict) or not isinstance(p.get("id"), str):
            continue
        tag = "production.json: locations %r " % p["id"]
        lay = p.get("layout")
        if not isinstance(lay, dict) or not lay or not all(isinstance(v, str) and MARK.match(v) for v in lay.values()):
            problems.append(tag + "needs 'layout': named spots, each \"left|centre|right front|middle|back\", e.g. {\"door\": \"left back\"}")
            lay = lay if isinstance(lay, dict) else {}
        layouts[p["id"]] = set(lay)
        rows = p.get("set_dressing")
        rows = rows if isinstance(rows, list) else []
        ok = [r for r in rows if isinstance(r, dict) and all(isinstance(r.get(k), str) and r[k].strip() for k in ("name", "look", "where"))]
        if len(ok) < 3 or len(ok) != len(rows):
            problems.append(tag + "needs 'set_dressing': at least 3 background objects, each with 'name', 'look' (shape, material, "
                            "colour, size) and 'where'")
        dressing[p["id"]] = {r["name"] for r in ok}
        ex = p.get("extras")
        if not (isinstance(ex, list) and len(ex) == 2 and all(type(n) is int and 0 <= n <= 12 for n in ex)):
            problems.append(tag + "needs 'extras': [people walking past, groups standing around], whole numbers, [0, 0] if the place is empty")
        if data.get("version") == 3:
            problems += _town(p, tag, ex, len(ok))
    shots = data.get("shots")
    before = None
    for n, s in enumerate(shots if isinstance(shots, list) else []):
        if not isinstance(s, dict):
            continue
        tag = "shot %s: " % (s.get("id") or "#%d" % (n + 1))
        loc = s.get("location") if isinstance(s.get("location"), str) else None
        on = [c for c in s.get("characters") if isinstance(c, str)] if isinstance(s.get("characters"), list) else []
        for x in s.get("props") if isinstance(s.get("props"), list) else []:
            if isinstance(x, str) and x not in objects:
                problems.append(tag + "prop %r is not an id in 'objects' (every prop needs its look and how it works)" % x)
        marks, now = layouts.get(loc, set()), {}
        rows = s.get("blocking")
        if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
            problems.append(tag + "needs 'blocking': one {who, from, to, how} per character on screen")
            rows = []
        for r in rows:
            who, a, b, how = (r.get(k) if isinstance(r.get(k), str) else None for k in ("who", "from", "to", "how"))
            if who not in on:
                problems.append(tag + "blocking for %r, who is not on screen" % r.get("who"))
                continue
            if who in now:
                problems.append(tag + "%r has two blocking entries" % who)
            now[who] = b
            if a not in marks or b not in marks:
                problems.append(tag + "blocking for %r: 'from' and 'to' must be spots in the layout of %r" % (who, loc))
            elif how not in HOWS:
                problems.append(tag + "blocking for %r: how %r is not one of: %s" % (who, r.get("how"), ", ".join(HOWS)))
            elif (how == "still") != (a == b):
                problems.append(tag + "blocking for %r: 'still' means from and to are the same spot, anything else means they differ" % who)
            if before and before[0] == loc and who in before[1] and a != before[1][who]:
                problems.append(tag + "%r starts at %r but the shot before left them at %r: they would teleport" % (who, a, before[1][who]))
        problems += [tag + "%r is on screen with no blocking (how: still if they stay put)" % c for c in on if c in chars and c not in now]
        if "hit" in s and type(s["hit"]) is not bool:
            problems.append(tag + "'hit' is true (this moment deserves a screen punch) or left out")
        acts = s.get("interactions")
        if not isinstance(acts, list) or not all(isinstance(r, dict) for r in acts):
            problems.append(tag + "needs 'interactions': a list of {who, with, how} (empty if nobody touches or uses anything)")
            acts = []
        for r in acts:
            if r.get("who") not in on:
                problems.append(tag + "interaction by %r, who is not on screen" % r.get("who"))
            known = set(chars) | set(objects) | dressing.get(loc, set())
            if not isinstance(r.get("with"), str) or r["with"] not in known:
                problems.append(tag + "interaction with %r: it must be a character id, an id from 'objects', or a set_dressing name "
                                "of this place" % r.get("with"))
            if not isinstance(r.get("how"), str) or not r["how"].strip():
                problems.append(tag + "interaction by %r needs 'how'" % r.get("who"))
        before = (loc, now)


HEIGHTS = {"tiny": 0.55, "small": 0.7, "child": 0.85, "teen": 0.95, "average": 1.0, "tall": 1.12, "giant": 1.4}
BUILDS = ("slim", "average", "sturdy", "heavy", "lanky", "compact")
NEON = re.compile(r"\b(neon|glow(?:s|ing)? (?:outline|screen|eyes)|cyan|magenta|fluorescent)\b", re.I)


def _people(data, problems):
    """Version 3: who each person is (age, height, build) and the colour of each place, for a phone screen."""
    for c in data.get("characters") or []:
        if not isinstance(c, dict):
            continue
        tag = "production.json: characters %r " % c.get("id")
        if not (type(c.get("age")) is int and 1 <= c["age"] <= 120):
            problems.append(tag + "needs 'age': a whole number of years")
        if c.get("height") not in HEIGHTS:
            problems.append(tag + "needs 'height': one of %s (it sets the body size on screen)" % ", ".join(HEIGHTS))
        if c.get("build") not in BUILDS:
            problems.append(tag + "needs 'build': one of %s" % ", ".join(BUILDS))
    for p in data.get("locations") or []:
        if not isinstance(p, dict):
            continue
        pal = p.get("palette")
        if not (isinstance(pal, dict) and all(isinstance(pal.get(k), str) and pal[k].strip() for k in ("sky", "light", "colours"))):
            problems.append("production.json: locations %r needs 'palette': {sky, light, colours}: the colours of the sky, the light and "
                            "the main surfaces, bright and easy to read on a phone" % p.get("id"))
        elif NEON.search(" ".join(pal.values())):
            problems.append("production.json: locations %r palette uses neon, cyan or magenta: never neon" % p.get("id"))


def _performance(data, chars, problems):
    """Version 3: what each body does (performance), what each object does (object_moves), and that every verb the words name is staged."""
    objects = {o["id"] for o in data.get("objects") or [] if isinstance(o, dict) and isinstance(o.get("id"), str)}
    layouts = {p["id"]: set(p.get("layout") or {}) for p in data.get("locations") or [] if isinstance(p, dict) and isinstance(p.get("id"), str)}
    first_seen = {}
    for n, s in enumerate(data.get("shots") if isinstance(data.get("shots"), list) else []):
        if not isinstance(s, dict):
            continue
        tag = "shot %s: " % (s.get("id") or "#%d" % (n + 1))
        loc, on = s.get("location"), [c for c in s.get("characters") or [] if isinstance(c, str)]
        marks = layouts.get(loc, set())
        props = [x for x in s.get("props") or [] if isinstance(x, str)]
        perf, moves = s.get("performance"), s.get("object_moves")
        if not isinstance(perf, list) or not all(isinstance(r, dict) for r in perf):
            problems.append(tag + "needs 'performance': one {who, act, with?, to?, at?, gesture?} for everything a body DOES in this shot (acts: %s)" % ", ".join(ACTS))
            perf = []
        if not isinstance(moves, list) or not all(isinstance(r, dict) for r in moves):
            problems.append(tag + "needs 'object_moves': what each prop does ({object, how, from, to, at}); [] if nothing moves")
            moves = []
        staged = set()
        for r in perf:
            act = r.get("act")
            if r.get("who") not in on:
                problems.append(tag + "performance by %r, who is not on screen" % r.get("who"))
            if act not in ACTS:
                problems.append(tag + "performance act %r is not one of: %s (walking, running and hopping are 'blocking')" % (act, ", ".join(ACTS)))
                continue
            staged.add(act)
            w = r.get("with")
            if act in BESIDE and not (isinstance(w, str) and (w in marks or w in objects)):
                problems.append(tag + "%s by %r needs 'with': the spot (a layout name) or object they stand beside and use" % (act, r.get("who")))
            if act == "count" and not (isinstance(r.get("points"), list) and r["points"] and all(p in marks for p in r["points"])):
                problems.append(tag + "count by %r needs 'points': the layout spots of the things counted, in order" % r.get("who"))
            if act in ("dragged", "pull") and r.get("to") not in marks:
                problems.append(tag + "%s by %r needs 'to': the layout spot they end at" % (act, r.get("who")))
            if act == "hold" and w not in objects:
                problems.append(tag + "hold by %r needs 'with': an id from 'objects'" % r.get("who"))
            if act == "dance" and r.get("who") not in on:
                problems.append(tag + "dance: 'who' is the character whose SHADOW dances; they stand still")
            if "at" in r and type(r["at"]) is not int:
                problems.append(tag + "'at' is the word number inside this shot's words (0 = the first word)")
        for r in moves:
            o, how = r.get("object"), r.get("how")
            if o not in objects:
                problems.append(tag + "object_moves: %r is not an id in 'objects'" % o)
                continue
            if how not in OBJECT_HOWS:
                problems.append(tag + "object_moves: how %r is not one of: %s" % (how, ", ".join(OBJECT_HOWS)))
            staged.add(how)
            for k in ("from", "to"):
                v = r.get(k)
                if v is not None and not (isinstance(v, str) and (v in marks or v.startswith("hand:"))):
                    problems.append(tag + "object_moves %s %r must be a layout spot or hand:<character>" % (k, v))
            if o not in first_seen or first_seen[o] == n:
                problems.append(tag + "%r moves here but was not on screen in an EARLIER shot: show it (props) before it pays off" % o)
        for o in props:
            first_seen.setdefault(o, n)
        for rx, need in VERB_NEEDS:
            if re.search(rx, str(s.get("words") or ""), re.I) and not staged & set(need) and not (
                    "run" in need and any(b.get("how") == "run" for b in s.get("blocking") or [])):
                problems.append(tag + "the words say %r but no performance or object_moves shows it (add one of: %s)" % (
                    re.search(rx, s["words"], re.I).group(0), ", ".join(need)))


SHORT_MAX_SECONDS = 90
SHORT_NOVEL_MIN = 120
STORY_FIELDS = ("want", "stakes", "hook", "turns", "feelings", "choice", "ending", "payoff", "continuity")
CAUSAL = re.compile(r"\b(?:but|therefore|so|because|which|until|forcing|forces|makes|leads|so that|when|after|only to)\b", re.I)
MIN_WORDS = 3


def _words(v):
    return len(v.split()) if isinstance(v, str) else 0


def short_story_problems(data):
    """bible_mode: short (production/writing/short_form.md). Structure and types only: a block that passes can still be a weak
    story; judging the story stays with the producer and the user.

    story = {"want": {"<character id>": "what they want and why"}, "stakes": str, "hook": str,
             "turns": ["cause-and-effect step", ...] (2+, each linked: but / therefore / so / because ...),
             "feelings": ["how the feeling starts", "how it changes", ...] (2+, not all the same),
             "choice": {"who": "<character id>", "what": "the decision and what it risks"} (or a list of them),
             "ending": str, "payoff": "what set up in the first third it pays off", "continuity": [str, ...]}
    and every shot an "intent": what that shot tells the viewer."""
    out = []
    story = data.get("story")
    if not isinstance(story, dict):
        return ["production.json needs a \"story\" block in short mode (%s)" % ", ".join(STORY_FIELDS)]
    chars = {c.get("id") for c in data.get("characters") or [] if isinstance(c, dict)}
    for k in STORY_FIELDS:
        if k not in story:
            out.append("story.%s is missing" % k)
    want = story.get("want")
    if "want" in story:
        if not isinstance(want, dict) or not want:
            out.append("story.want maps a character id to what they want and why: {\"<id>\": \"...\"}")
        else:
            for who, why in want.items():
                if who not in chars:
                    out.append("story.want names %r, who is not in characters" % who)
                if _words(why) < MIN_WORDS:
                    out.append("story.want[%r] needs a motivation in words (what and why), not %r" % (who, why))
    for k in ("stakes", "hook", "ending", "payoff"):
        if k in story and _words(story[k]) < MIN_WORDS:
            out.append("story.%s needs a sentence (%d words or more)" % (k, MIN_WORDS))
    turns = story.get("turns")
    if "turns" in story:
        if not isinstance(turns, list) or not all(isinstance(t, str) for t in turns):
            out.append("story.turns is a list of sentences")
        else:
            linked = [t for t in turns if _words(t) >= 4 and CAUSAL.search(t)]
            if len(linked) < 2:
                out.append("story.turns needs two or more causal turns (each a sentence linked by but, therefore, so, because...);"
                           " found %d" % len(linked))
    feelings = story.get("feelings")
    if "feelings" in story:
        if not isinstance(feelings, list) or not all(isinstance(f, str) and f.strip() for f in feelings):
            out.append("story.feelings is a list of words or phrases")
        elif len(feelings) < 2 or len({f.strip().lower() for f in feelings}) < 2:
            out.append("story.feelings needs two or more different feelings (a Short still changes)")
    choice = story.get("choice")
    if "choice" in story:
        items = choice if isinstance(choice, list) else [choice]
        if not items or not all(isinstance(c, dict) for c in items):
            out.append("story.choice is {\"who\": \"<character id>\", \"what\": \"the decision and its risk\"} (or a list)")
        else:
            for c in items:
                if c.get("who") not in chars:
                    out.append("story.choice is made by %r, who is not in characters" % c.get("who"))
                if _words(c.get("what")) < MIN_WORDS:
                    out.append("story.choice needs 'what': the decision and what it risks")
    cont = story.get("continuity")
    if "continuity" in story and (not isinstance(cont, list) or not all(isinstance(x, str) and x.strip() for x in cont)):
        out.append("story.continuity is a list of facts carried from earlier episodes ([] when none)")
    shots = [sh for sh in data.get("shots") or [] if isinstance(sh, dict)]
    intents = []
    for i, sh in enumerate(shots):
        tag = "shot %s" % (sh.get("id") or i + 1)
        intent = sh.get("intent")
        if _words(intent) < MIN_WORDS:
            out.append("%s needs an 'intent' (%d+ words): what this shot tells the viewer" % (tag, MIN_WORDS))
        elif intent.strip().lower() == str(sh.get("words") or "").strip().lower():
            out.append("%s: 'intent' repeats the narration; say what the picture tells the viewer" % tag)
        else:
            intents.append(intent.strip().lower())
    if len(shots) > 2 and intents and len(intents) == len(shots) and len(set(intents)) == 1:
        out.append("every shot has the same 'intent'; give each shot its own purpose")
    return out


def check(clip, strict=None):
    """-> list of problems; empty means the bible is complete and consistent (not that it is good: a person judges that).
    strict: the bible must be version 2 (objects, background, blocking, interactions). Default: when the video requires a bible."""
    clip = Path(clip)
    if strict is None:
        strict = required(clip)
    bible = clip / "bible"
    problems = ["bible/%s is missing or empty" % f for f in FILES if not _text(bible / f).strip()]
    data, bad = load(clip)
    if data is None:
        return problems + ([bad] if bad and not bad.endswith("is missing") else [])

    brief = brief_fields(_text(bible / "brief.md"))
    mode = brief.get("script_mode")
    if mode not in ("draft", "locked"):
        problems.append("brief.md needs a line 'script_mode: draft' or 'script_mode: locked'")
    try:
        wps = float(brief["words_per_second"])
        target = int(brief["target_words"])
        if not (wps > 0 and target > 0):
            raise ValueError
    except (KeyError, ValueError):
        problems.append("brief.md needs 'words_per_second: <number>' and 'target_words: <number>'")
        wps, target = None, None

    narration = _text(bible / "narration.txt").split()
    script = _text(clip / "script.txt").split()
    if script and narration != script:
        problems.append("narration.txt is not script.txt word for word (the script is what gets voiced)")
    if mode == "locked" and not script:
        problems.append("script_mode is locked but there is no script.txt to hold the user's words")
    if mode == "draft" and target and narration and abs(len(narration) - target) > 0.10 * target:
        problems.append("narration is %d words, the brief asks for %d (10%% is the limit)" % (len(narration), target))
    novel = len(_text(bible / "novel.md").split())
    short = brief.get("bible_mode") == "short"
    if brief.get("bible_mode") not in (None, "short", "full"):
        problems.append("brief.md 'bible_mode' is 'short' or 'full', not %r" % brief.get("bible_mode"))
    if short and wps and target and target / wps > SHORT_MAX_SECONDS:
        problems.append("bible_mode: short is for Shorts up to %d s; this brief asks for about %d s (use the full bible)"
                        % (SHORT_MAX_SECONDS, round(target / wps)))
    need = max(SHORT_NOVEL_MIN, len(narration)) if short else max(300, 2 * len(narration))
    if narration and novel < need:
        problems.append("novel.md has %d words: it must be the %s (at least %d)" % (
            novel, "compact story plan" if short else "fuller story", need))
    if short:
        problems += short_story_problems(data)

    if not isinstance(data.get("title"), str) or not data["title"].strip():
        problems.append("production.json needs a title")
    chars = _items(data, "characters", ("name", "look", "voice"), problems)
    places = _items(data, "locations", ("name", "description", "lighting", "background_life", "ambience"), problems)
    cues = _items(data, "music_cues", ("description",), problems)
    for rows, doc in ((chars, "characters.md"), (places, "world.md")):
        written = _text(bible / doc).lower()
        for row in rows.values():
            if isinstance(row.get("name"), str) and row["name"].lower() not in written:
                problems.append("%r is in production.json but not described in %s" % (row["name"], doc))

    if data.get("version") in (2, 3):
        _staging_detail(data, chars, problems)
        if data.get("version") == 3:
            _performance(data, chars, problems)
            _people(data, problems)
    elif strict:
        problems.append('production.json needs "version": 3, with objects, each place\'s layout, set_dressing and extras, and each shot\'s '
                        "blocking and interactions (.claude/agents/oddtown-novelist.md, \"production.json\")")

    shots = data.get("shots")
    if not isinstance(shots, list) or not shots or not all(isinstance(s, dict) for s in shots):
        return problems + ["production.json: 'shots' must be a non-empty list of objects"]
    flags, at, seen, spoken = dialogue_flags(narration), 0, set(), []
    for n, s in enumerate(shots):
        sid = str(s.get("id") or "#%d" % (n + 1))
        tag = "shot %s: " % sid
        if sid in seen:
            problems.append(tag + "id used twice")
        seen.add(sid)
        words = s["words"].split() if isinstance(s.get("words"), str) else []
        if not words:
            problems.append(tag + "needs 'words' (the narration heard during it)")
        if wps and len(words) / wps > MAX_SHOT_SECONDS + 1e-9:
            problems.append(tag + "%d words is about %.1f s; the limit is %d words (%g s)" % (
                len(words), len(words) / wps, math.floor(MAX_SHOT_SECONDS * wps), MAX_SHOT_SECONDS))
        spoken += words
        for f in TEXT_FIELDS:
            if not isinstance(s.get(f), str) or not s[f].strip():
                problems.append(tag + "needs %r" % f)
        for f in LIST_FIELDS:
            if not isinstance(s.get(f), list) or not all(isinstance(x, str) and x.strip() for x in s[f]):
                problems.append(tag + "%r must be a list of names (may be empty)" % f)
        on_screen = [c for c in s.get("characters") or [] if isinstance(c, str)] if isinstance(s.get("characters"), list) else []
        problems += [tag + "unknown character %r" % c for c in on_screen if c not in chars]
        if not isinstance(s.get("location"), str) or s["location"] not in places:
            problems.append(tag + "unknown location %r" % s.get("location"))
        cam = s.get("camera") if isinstance(s.get("camera"), dict) else {}
        for key, allowed in (("size", SIZES), ("angle", ANGLES), ("move", MOVES)):
            if cam.get(key) not in allowed:
                problems.append(tag + "camera %s %r is not one of: %s" % (key, cam.get(key), ", ".join(allowed)))
        faces = s.get("expressions")
        if not isinstance(faces, dict) or not all(isinstance(v, str) and v.strip() for v in faces.values()):
            problems.append(tag + "'expressions' must map character ids to a face")
        else:
            problems += [tag + "expression for %r, who is not on screen" % c for c in faces if c not in on_screen]
        if "music" not in s or (s["music"] is not None and (not isinstance(s["music"], str) or s["music"] not in cues)):
            problems.append(tag + "'music' must be a music_cues id or null")
        mouth = s.get("mouth")
        if "mouth" not in s:
            problems.append(tag + "needs 'mouth' (a character id, or null)")
        elif mouth is not None:
            if not isinstance(mouth, str) or mouth not in on_screen:
                problems.append(tag + "mouth %r is not a character on screen" % mouth)
            elif not any(flags[at:at + len(words)]) and not _SPEAKING.search(" ".join(words)):
                problems.append(tag + "mouth moves but none of its words are quoted dialogue or about somebody speaking")
        at += len(words)
    # production/writing/motion_camera_pacing.md: a travelling camera and no jump cuts
    cams = [(s.get("location"), s["camera"].get("size"), s["camera"].get("angle"), s["camera"].get("move"))
            if isinstance(s, dict) and isinstance(s.get("camera"), dict) else (None,) * 4 for s in shots]
    still = sum(1 for c in cams if c[3] == "static")
    if len(cams) >= 4 and still > len(cams) // 4:
        problems.append("%d of %d shots have a static camera (at most one in four): give them a push_in, orbit, "
                        "tracking or crane" % (still, len(cams)))
    for n, (a, b) in enumerate(zip(cams, cams[1:]), 2):
        if a[1] and a[:3] == b[:3]:
            problems.append("shot %d repeats the size and angle of the shot before it: that reads as a glitch, change one" % n)
    if spoken != narration:
        i = next((k for k, (a, b) in enumerate(zip(spoken, narration)) if a != b), min(len(spoken), len(narration)))
        problems.append("the shots' words do not spell narration.txt: first difference at word %d (shots %r, narration %r)" % (
            i, " ".join(spoken[max(0, i - 2):i + 3]), " ".join(narration[max(0, i - 2):i + 3])))
    return problems


def _town(p, tag, ex, dressing):
    """Version 3: a place is a living town, not a stage with two actors. Unless the novelist says why it is empty
    ("empty_because"), it needs 5+ background objects and 3+ named background people with a look and something to do."""
    why = p.get("empty_because")
    if isinstance(why, str) and why.strip():
        return [] if ex in ([0, 0], None) or not isinstance(ex, list) else [tag + "has 'empty_because' but 'extras' is not [0, 0]"]
    out = []
    if dressing < 5:
        out.append(tag + "needs at least 5 'set_dressing' objects: houses, cars or carts, fences, signs, trees, benches. "
                   "(An empty place needs \"empty_because\": why.)")
    people = p.get("background_people")
    rows = people if isinstance(people, list) else []
    ok = [r for r in rows if isinstance(r, dict) and all(isinstance(r.get(k), str) and r[k].strip() for k in ("role", "look", "doing"))]
    if len(ok) < 3 or len(ok) != len(rows):
        out.append(tag + "needs 'background_people': at least 3 named people of the town (baker, dog walker, kid on a scooter...), "
                   "each with 'role', 'look' (age, height, clothes) and 'doing' (what they do while the story happens)")
    elif len({r["role"].strip().lower() for r in ok}) < len(ok):
        out.append(tag + "'background_people' roles must all be different")
    elif isinstance(ex, list) and len(ex) == 2 and all(type(n) is int for n in ex) and sum(ex) < len(ok):
        out.append(tag + "'extras' %s is fewer people than 'background_people' (%d): raise it" % (ex, len(ok)))
    return out


def requirements(data):
    """Everything the shots ask for -> {(kind, item): [shot ids]}. Call only on a bible that passed check()."""
    need = {}

    def add(kind, item, shot):
        need.setdefault((kind, " ".join(item.split()).lower()), []).append(shot)

    chars = {c["id"]: c for c in data["characters"]}
    places = {p["id"]: p for p in data["locations"]}
    cues = {m["id"]: m for m in data["music_cues"]}
    objects = {o["id"]: "%s: %s; %s" % (o["name"], o["look"], o["works"]) for o in data.get("objects") or []}
    for p in data["locations"]:
        for r in p.get("set_dressing") or []:
            add("background object", "%s: %s (%s, %s)" % (r["name"], r["look"], p["name"], r["where"]), "-")
        for r in p.get("background_people") or []:
            add("background person", "%s: %s, %s (%s)" % (r["role"], r["look"], r["doing"], p["name"]), "-")
    for s in data["shots"]:
        sid, place = s["id"], places[s["location"]]
        add("location", "%s: %s" % (place["name"], place["description"]), sid)
        add("lighting", "%s: %s; %s" % (place["name"], place["lighting"], s["time_weather"]), sid)
        for c in s["characters"]:
            add("character", "%s: %s" % (chars[c]["name"], chars[c]["look"]), sid)
        add("action", s["action"], sid)
        for part in ("size", "angle", "move"):                 # one entry per camera word, not one per combination
            if s["camera"][part] not in ("eye", "static"):
                add("camera", "%s: %s" % (part, s["camera"][part]), sid)
        for c, face in s["expressions"].items():
            add("expression", face, sid)
        if s["background"].strip().lower() != "none":
            add("background", s["background"], sid)
        for kind, field in (("prop", "props"), ("vfx", "vfx"), ("sfx", "sfx")):
            for item in s[field]:
                add(kind, objects.get(item, item) if kind == "prop" else item, sid)
        for r in s.get("interactions") or []:
            add("interaction", "%s with %s: %s" % (r["who"], r["with"], r["how"]), sid)
        if s["music"]:
            add("music", cues[s["music"]]["description"], sid)
        if s["mouth"]:
            add("lipsync", "%s's mouth moves" % chars[s["mouth"]]["name"], sid)
            add("voice", "%s's own voice: %s" % (chars[s["mouth"]]["name"], chars[s["mouth"]]["voice"]), sid)
        if s["transition"].strip().lower() != "cut":
            add("transition", s["transition"], sid)
    return need


def _coverage(clip):
    try:
        rows = json.loads((Path(clip) / "bible" / "coverage.json").read_text(encoding="utf-8-sig"))["entries"]
        return {(r["kind"], r["item"]): r for r in rows}
    except (OSError, ValueError, KeyError, TypeError):
        return None


def needs(clip):
    """Write bible/coverage.json, keeping decisions already made for elements that did not change. -> summary text"""
    problems = check(clip)
    if problems:
        raise ValueError("fix `bible check` first (%d problem(s)): %s" % (len(problems), problems[0]))
    old = _coverage(clip)
    path = Path(clip) / "bible" / "coverage.json"
    if old is None and path.is_file():
        raise ValueError("bible/coverage.json exists but cannot be read: fix or delete it yourself, it holds decisions")
    old = old or {}
    entries = []
    for (kind, item), shots in requirements(load(clip)[0]).items():
        row = old.get((kind, item)) or dict(status="unresolved", asset_id=None, note="", user_said="")
        entries.append(dict(row, kind=kind, item=item, shots=sorted(set(shots))))
    path.write_text(json.dumps(dict(entries=entries), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    todo = sum(1 for e in entries if e["status"] == "unresolved")
    return "bible/coverage.json: %d element(s), %d unresolved" % (len(entries), todo)


def covered(clip, asset_ids, refusal):
    """-> (problems, build list). asset_ids: every real id; refusal: regex for words that are not a yes."""
    problems = check(clip)
    if problems:
        return problems, []
    rows = _coverage(clip)
    if rows is None:
        return ["no readable bible/coverage.json: run `bible needs` first"], []
    wanted = requirements(load(clip)[0])
    problems = ["not in coverage.json (run `bible needs`): %s %r" % k for k in wanted if k not in rows]
    problems += ["stale entry, the bible changed (run `bible needs`): %s %r" % k for k in rows if k not in wanted]
    build = []
    for key in wanted:
        r = rows.get(key)
        if r is None:
            continue
        name = "%s %r: " % key
        status, note, said = r.get("status"), str(r.get("note") or "").strip(), str(r.get("user_said") or "").strip()
        if status not in STATUSES or status == "unresolved":
            problems.append(name + "unresolved")
        elif status == "have":
            ids = r.get("asset_id")
            ids = ids if isinstance(ids, list) else [ids]
            if not ids or not all(isinstance(i, str) and i in asset_ids for i in ids):
                problems.append(name + "asset_id %r is not in the asset index (`oddtown.py assets`)" % r.get("asset_id"))
        elif status == "build":
            if not note:
                problems.append(name + "say in 'note' what has to be built")
            build.append("%s: %s (%s)" % (key[0], key[1], note))
        else:
            if status == "substitute" and not note:
                problems.append(name + "say in 'note' what is used instead")
            if len(said) < 2 or refusal.search(said):
                problems.append(name + "%s needs the user's own yes in 'user_said'" % status)
    return problems, build
