"""Recurring-universe lookup: load only what one story needs from a file-based universe (no database, no AI, no packages).

    python tools/universe.py context <universe dir> --cast ren,mia [--places harbor] [--date 2027-05-01] [--reality canon]
                                     [--budget 6000] [--json]
    python tools/universe.py check <universe dir>         ids resolve, dates parse, romance only between adults

A universe is a folder (design: docs/UNIVERSE.md). Nothing here creates characters, families or places: the owner adds those.

    universe.json                {"id", "title", "romance_min_age": 18, "now": "2027-01-01"}
    characters/<id>.json         {"id", "name", "born": "2006-03-02", "summary", "voice", "gestures", "variants": {"current": "s02:kai"}}
    relationships.json           [{"a", "b", "type", "state", "valid_from", "valid_to", "reality"}]   type: parent_of, sibling_of,
                                 married_to, friend, rival, crush, dating, romantic, ...
    places/<id>.json             {"id", "name", "summary", "set"}
    timeline.json                [{"id", "date", "summary", "who": [...], "major": true, "reality": "canon"}]
    episodes/<id>.json           {"id", "kind": canon|flashback|future|alternate, "story_date", "reality", "cast": [...], "summary", "outcomes": [...]}

The context pack holds the focal characters (summary, age on the story date, variant), every relationship that touches them and is valid
on that date in that reality, one-line references to the people those edges reach (family included), the timeline events and the last
three episodes that involve them, the named places, and the content rules. It is cut to a byte budget; anything cut is listed by id.
"""
import argparse
import datetime
import json
import sys
from pathlib import Path

ROMANTIC = {"crush", "dating", "romantic", "married_to", "engaged", "partner"}
DEFAULT_BUDGET = 6000


def _read(path, default=None):
    try:
        with open(path, encoding="utf8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _date(text):
    if text in (None, ""):
        return None
    text = str(text)
    for fmt, n in (("%Y-%m-%d", 10), ("%Y-%m", 7), ("%Y", 4)):
        try:
            return datetime.datetime.strptime(text[:n], fmt).date()
        except ValueError:
            continue
    raise ValueError("not a date: %r (use YYYY, YYYY-MM or YYYY-MM-DD)" % (text,))


def load(root):
    root = Path(root)
    if not (root / "universe.json").is_file():
        raise ValueError("%s has no universe.json (see docs/UNIVERSE.md)" % root)
    u = {"meta": _read(root / "universe.json", {}), "characters": {}, "places": {}, "episodes": []}
    for kind in ("characters", "places"):
        for f in sorted((root / kind).glob("*.json")) if (root / kind).is_dir() else []:
            rec = _read(f)
            if isinstance(rec, dict) and rec.get("id"):
                u[kind][rec["id"]] = rec
    u["relationships"] = _read(root / "relationships.json", []) or []
    u["timeline"] = _read(root / "timeline.json", []) or []
    for f in sorted((root / "episodes").glob("*.json")) if (root / "episodes").is_dir() else []:
        rec = _read(f)
        if isinstance(rec, dict) and rec.get("id"):
            u["episodes"].append(rec)
    return u


def age(char, on):
    born = _date(char.get("born"))
    if born is None or on is None:
        return None
    return on.year - born.year - ((on.month, on.day) < (born.month, born.day))


def _valid(edge, on, reality):
    if (edge.get("reality") or "canon") != reality:
        return False
    start, end = _date(edge.get("valid_from")), _date(edge.get("valid_to"))
    return on is None or ((start is None or start <= on) and (end is None or on <= end))


def problems(u, on=None, reality="canon"):
    """Ids that do not resolve, bad dates, and romance with anyone under the universe's minimum age (R11)."""
    out = []
    chars = u["characters"]
    min_age = int(u["meta"].get("romance_min_age", 18))
    on = on or _date(u["meta"].get("now"))
    for e in u["relationships"]:
        for k in ("a", "b"):
            if e.get(k) not in chars:
                out.append("relationship %s-%s: unknown character %r" % (e.get("a"), e.get("b"), e.get(k)))
        try:
            ok = _valid(e, on, reality)
        except ValueError as err:
            out.append("relationship %s-%s: %s" % (e.get("a"), e.get("b"), err))
            continue
        if ok and e.get("type") in ROMANTIC and e.get("a") in chars and e.get("b") in chars:
            for k in ("a", "b"):
                try:
                    years = age(chars[e[k]], on)
                except ValueError as err:
                    out.append("%s: %s" % (e[k], err))
                    continue
                if years is None:
                    out.append("%s %s %s: %s has no birth date, so the adults-only romance rule cannot be checked"
                               % (e["a"], e["type"], e["b"], e[k]))
                elif years < min_age:
                    out.append("%s %s %s: %s is %d on %s; romance is only between adults (%d+)"
                               % (e["a"], e["type"], e["b"], e[k], years, on, min_age))
    for ev in u["timeline"]:
        for who in ev.get("who") or []:
            if who not in chars:
                out.append("timeline %s: unknown character %r" % (ev.get("id"), who))
    for ep in u["episodes"]:
        for who in ep.get("cast") or []:
            if who not in chars:
                out.append("episode %s: unknown character %r" % (ep.get("id"), who))
    return out


def context(u, cast, places=(), on=None, reality="canon", budget=DEFAULT_BUDGET):
    """-> dict pack for one story. Raises ValueError for an unknown focal character or place."""
    chars = u["characters"]
    on = on or _date(u["meta"].get("now"))
    for c in cast:
        if c not in chars:
            raise ValueError("unknown character %r (known: %s)" % (c, ", ".join(sorted(chars)) or "none"))
    for p in places:
        if p not in u["places"]:
            raise ValueError("unknown place %r (known: %s)" % (p, ", ".join(sorted(u["places"])) or "none"))
    focal = set(cast)
    pack = {"universe": u["meta"].get("id"), "story_date": str(on) if on else None, "reality": reality,
            "rules": {"romance_min_age": int(u["meta"].get("romance_min_age", 18)),
                      "standalone": "every relationship the plot depends on is set up inside this episode"},
            "characters": [], "relationships": [], "related": [], "events": [], "episodes": [], "places": [], "cut": []}
    for c in cast:
        r = chars[c]
        pack["characters"].append({k: v for k, v in (("id", c), ("name", r.get("name")), ("age", age(r, on)),
                                                      ("summary", r.get("summary")), ("voice", r.get("voice")),
                                                      ("gestures", r.get("gestures")), ("variants", r.get("variants")))
                                   if v not in (None, "", [], {})})
    reached = []
    for e in u["relationships"]:
        if (e.get("a") in focal or e.get("b") in focal) and _valid(e, on, reality):
            pack["relationships"].append({k: e[k] for k in ("a", "b", "type", "state") if e.get(k)})
            for k in ("a", "b"):
                if e.get(k) not in focal and e.get(k) in chars and e[k] not in reached:
                    reached.append(e[k])
    pack["related"] = ["%s: %s" % (x, (chars[x].get("name") or x) + (" - " + chars[x]["summary"].split(".")[0]
                                                                     if chars[x].get("summary") else "")) for x in reached]
    for ev in sorted(u["timeline"], key=lambda ev: str(ev.get("date"))):
        if (ev.get("reality") or "canon") == reality and focal & set(ev.get("who") or []) and (
                on is None or _date(ev.get("date")) is None or _date(ev.get("date")) <= on):
            pack["events"].append({"id": ev.get("id"), "date": ev.get("date"), "summary": ev.get("summary"),
                                   "major": bool(ev.get("major"))})
    eps = [ep for ep in u["episodes"] if focal & set(ep.get("cast") or []) and (ep.get("reality") or "canon") == reality]
    eps.sort(key=lambda ep: str(ep.get("story_date")))
    pack["episodes"] = [{"id": ep["id"], "kind": ep.get("kind", "canon"), "story_date": ep.get("story_date"),
                         "summary": ep.get("summary"), "outcomes": ep.get("outcomes", [])} for ep in eps[-3:]]
    pack["cut"] += ["episode:" + ep["id"] for ep in eps[:-3]]
    pack["places"] = [{k: v for k, v in u["places"][p].items() if k in ("id", "name", "summary", "set")} for p in places]
    _fit(pack, budget)
    return pack


def _size(pack):
    return len(json.dumps(pack, ensure_ascii=False).encode("utf8"))


def _fit(pack, budget):
    """Drop the least needed items first (old minor events, then related people, then old episodes) until the pack fits."""
    while _size(pack) > budget:
        minor = [e for e in pack["events"] if not e["major"]]
        if minor:
            pack["events"].remove(minor[0])
            pack["cut"].append("event:%s" % minor[0]["id"])
        elif pack["related"]:
            pack["cut"].append("related:%s" % pack["related"].pop().split(":")[0])
        elif len(pack["episodes"]) > 1:
            pack["cut"].append("episode:%s" % pack["episodes"].pop(0)["id"])
        elif pack["events"]:
            pack["cut"].append("event:%s" % pack["events"].pop(0)["id"])
        else:
            break


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("context")
    s.add_argument("root"); s.add_argument("--cast", required=True); s.add_argument("--places", default="")
    s.add_argument("--date"); s.add_argument("--reality", default="canon"); s.add_argument("--budget", type=int, default=DEFAULT_BUDGET)
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("check"); s.add_argument("root"); s.add_argument("--date"); s.add_argument("--reality", default="canon")
    a = ap.parse_args(argv)
    try:
        u = load(a.root)
        on = _date(a.date) if a.date else None
        if a.cmd == "check":
            probs = problems(u, on, a.reality)
            print("\n".join("PROBLEM: " + p for p in probs) or "universe ok")
            return 1 if probs else 0
        probs = problems(u, on, a.reality)
        pack = context(u, [c for c in a.cast.split(",") if c], [p for p in a.places.split(",") if p], on, a.reality, a.budget)
    except ValueError as e:
        sys.exit(str(e))
    if probs:
        pack["problems"] = probs
    print(json.dumps(pack, indent=None if a.json else 1, ensure_ascii=False))
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main())
