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


def _text(path):
    return path.read_text(encoding="utf-8-sig") if path.is_file() else ""


def brief_fields(text):
    """'key: value' lines at the top of brief.md that the checks rely on (written by the producer, not the novelist)."""
    return {k: v.strip() for k, v in re.findall(r"^(script_mode|target_words|words_per_second):[ \t]*(\S+)", text, re.M)}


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


def check(clip):
    """-> list of problems; empty means the bible is complete and consistent (not that it is good: a person judges that)."""
    clip = Path(clip)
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
    if narration and novel < max(300, 2 * len(narration)):
        problems.append("novel.md has %d words: it must be the fuller story (at least %d)" % (novel, max(300, 2 * len(narration))))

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
            elif not any(flags[at:at + len(words)]):
                problems.append(tag + "mouth moves but none of its words are quoted dialogue")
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


def requirements(data):
    """Everything the shots ask for -> {(kind, item): [shot ids]}. Call only on a bible that passed check()."""
    need = {}

    def add(kind, item, shot):
        need.setdefault((kind, " ".join(item.split()).lower()), []).append(shot)

    chars = {c["id"]: c for c in data["characters"]}
    places = {p["id"]: p for p in data["locations"]}
    cues = {m["id"]: m for m in data["music_cues"]}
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
                add(kind, item, sid)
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
