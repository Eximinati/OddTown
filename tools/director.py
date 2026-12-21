"""Cinematic director mode: keep a user's director prompt and script word for word, and track every requirement in it
from the prompt to the rendered evidence (R15 in production/RULES.md; card: production/cards/cinematic.md).

    python tools/director.py init <clip> --script FILE --director FILE   copy both inputs (never edited), draft the ledger
    python tools/director.py status <clip>                              counts by status and category, what is still open
    python tools/director.py check <clip> [--stage plan|evidence|final] what is missing before that stage (exit 1 if any)
    python tools/director.py cast <sNN:id> [<sNN:id> ...]               do these characters share one art direction?

Files (bounce/clips/<clip>/director/): script.txt and director_prompt.md (the inputs as given), ledger.json (the agent's
work). The draft ledger splits the prompt into candidate requirements so no line is lost; the agent reads the whole prompt,
merges, splits and categorises them, and keeps each `quote` an exact piece of the prompt.

Stages:
  plan      before voice or any render: inputs unchanged, every prompt line covered, nothing left `open`, every deferral has
            the user's words, every shot planned, major cast in one art direction, each critical interaction has a passing
            contact report (tools/contact_report.py --json)
  evidence  before a full preview: the six evidence items (hook, appearance, environment, props_effects,
            hardest_interaction, turning_point) each point at existing stills or short clips, with what was seen, or
            "owner_to_verify" when this agent cannot look at pictures
  final     before showing the preview: every visual gate has evidence and a note; verified requirements point at evidence

Statuses are implemented, verified, deferred or blocked. Nothing here approves anything: artistic approval is the user's (R1).
No AI, no packages: the checks are deterministic.
"""
import argparse
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLIPS = ROOT / "bounce" / "clips"

STATUSES = ("open", "implemented", "verified", "deferred", "blocked")
CATEGORIES = {   # first match wins; the agent corrects the draft's guess
    "sound": r"\b(sound|sfx|music|score|audio|whoosh|chime|footsteps?|silence|ambien\w+|voice|narrat\w+|dialogue)\b",
    "emotion": r"\b(feel\w*|emotion\w*|nervous|shy|smile\w*|laugh\w*|tears?|cry\w*|blush\w*|relie\w+|surpris\w+|scared|"
               r"happy|sad|hope\w*|excite\w*|joy\w*|tender\w*|longing|hesitat\w+)\b",
    "camera": r"\b(camera|shot|close-?ups?|two-shot|over[- ]the[- ]shoulder|dolly|push[- ]?in|pull[- ]?back|pans?|tilt\w*|"
              r"cranes?|orbit|tracking|handheld|lens|framing|low angle|high angle|pov|zoom|insert)\b",
    "lighting": r"\b(light\w*|glow\w*|shadow\w*|backlit|rim|silhouette|sunset|dusk|dawn|moonlit|golden hour)\b",
    "vfx": r"\b(vfx|effects?|particles?|sparkles?|motes?|petals?|embers?|fog|mist|magic|glints?|bloom)\b",
    "timing": r"\b(\d+(?:\.\d+)?\s*(?:s|sec|seconds?)|beat|pause|hold for|slow[- ]?motion|timing|on the word|cut on)\b",
    "outfit": r"\b(outfit|wears?|wearing|coat|cloak|scarf|dress|tunic|boots?|jacket|braid|accessor\w+|costume)\b",
    "appearance": r"\b(hair|eyes?|face|tall|looks? like|appearance|skin|freckles?)\b",
    "environment": r"\b(street|lane|room|square|bridge|canal|forest|town|location|background|wall|window|market|sky|stall)\b",
    "action": r".",
}
SHOT_HEAD = re.compile(r"^\s*(?:#+\s*)?(?:shot|scene|beat)\s*#?\s*(\d+[a-z]?)\b", re.I)
EVIDENCE_ITEMS = ("hook", "appearance", "environment", "props_effects", "hardest_interaction", "turning_point")
LOOKED = ("inspected", "owner_to_verify")
SHOT_FIELDS = ("audience_must_understand", "action", "motivation", "emotion", "performance", "camera", "props", "lighting",
               "timing")
GATES = {
    "premise": "the opening communicates the actual story premise",
    "characters_match": "major characters visually match (one art direction, identities kept across shots and outfits)",
    "actions_visible": "important actions are visible at the right moment",
    "emotions": "characters express the intended emotions",
    "camera_tells": "cameras contribute to the storytelling",
    "backgrounds": "backgrounds look appropriate and believable",
    "interactions": "physical interactions are convincing (contact, bent joints, weight, timing)",
    "continuity": "visual continuity is preserved",
    "captions": "captions do not cover important action or faces",
    "no_failures": "no significant clipping, floating or rigging failures",
}
GATE_STATUS = ("pass", "fail", "owner_to_verify")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def ddir(clip):
    return CLIPS / clip / "director"


def units(text):
    """The prompt split into instructions: each list item or paragraph (wrapped lines joined), long ones into sentences.
    -> [(shot, section, text)]. A heading names the shot ("Shot 3", "Scene 2") or a section ("Continuity")."""
    out, shot, section, buf = [], None, None, []

    def flush():
        raw = " ".join(buf).strip()
        buf.clear()
        for s in re.split(r"(?<=[.!?])\s+(?=[A-Z\"'(])", raw):
            s = s.strip()
            if len(s) >= 3:
                out.append((shot, section, s))

    for line in text.splitlines():
        head = re.match(r"^\s*#+\s*(.*)$", line)
        m = SHOT_HEAD.match(line)
        if head or m:
            flush()
            if m:
                shot, section = m.group(1), None
            else:
                shot, section = None, re.sub(r"[^a-z0-9]+", "_", head.group(1).lower()).strip("_")[:24] or None
            continue
        if not line.strip() or re.fullmatch(r"\s*[-=*_]{3,}\s*", line):
            flush()
            continue
        item = re.match(r"^\s*(?:[-*+]|\d+[.)])\s+(.*)$", line)
        if item:
            flush()
            buf.append(item.group(1).strip())
        else:
            buf.append(line.strip())
    flush()
    return out


def category(text, section=None):
    if section and "continuity" in str(section):
        return "continuity"
    t = text.lower()
    return next(c for c, rx in CATEGORIES.items() if re.search(rx, t))


def draft(prompt_text):
    reqs = []
    for k, (shot, section, s) in enumerate(units(prompt_text), 1):
        reqs.append(dict(id="R%03d" % k, quote=s, category=category(s, section), shot=shot, section=section, status="open", implementation="",
                         evidence=[], reason="", user_said=""))
    return reqs


def init(clip, script, director, force=False):
    d = ddir(clip)
    led = d / "ledger.json"
    if led.is_file() and not force:
        sys.exit("%s exists: the ledger is the agent's work. Use --force only to start over (it is replaced)." % led)
    d.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(script, d / "script.txt")
    shutil.copyfile(director, d / "director_prompt.md")
    text = (d / "director_prompt.md").read_text(encoding="utf-8")
    ledger = dict(version=1, clip=clip,
                  inputs=dict(script_sha256=sha(d / "script.txt"), director_sha256=sha(d / "director_prompt.md")),
                  cast=dict(major=[], waivers={}),
                  requirements=draft(text), notes=[], shots=[], interactions=[],
                  evidence={k: dict(paths=[], looked_at="", note="") for k in EVIDENCE_ITEMS},
                  gates={k: dict(status="", evidence=[], note="") for k in GATES})
    led.write_text(json.dumps(ledger, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("saved the inputs word for word and drafted %d candidate requirements: %s" % (len(ledger["requirements"]), led))
    print("next: read the whole director prompt, then fix each draft entry (merge, split, category, shot) and fill `shots`.")
    return ledger


def load(clip):
    p = ddir(clip) / "ledger.json"
    if not p.is_file():
        sys.exit("no ledger: run `python tools/director.py init %s --script FILE --director FILE` first" % clip)
    return json.loads(p.read_text(encoding="utf-8"))


# ------------------------------------------------------------------ art direction

def _record(actor):
    style, _, cid = actor.partition(":")
    m = re.fullmatch(r"s(\d\d)", style)
    if not m:
        return None
    p = ROOT / "assets" / ("style" + m.group(1)) / "cast" / (cid + ".json")
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None


def signature(actor):
    """What must match for characters to share one visual world: look, body rig, face style, face family, detail tier."""
    r = _record(actor)
    if r is None:
        return None
    body, face = r.get("body") or {}, r.get("face") or {}
    traits = face.get("traits") or {}
    return dict(style=r.get("style"), rig=body.get("rig"), units=body.get("units"), head=(r.get("head") or {}).get("variant"),
                face_style=traits.get("style") or "standard", face_family=face.get("family"),
                detail="outfit-kit" if r.get("outfits") else "basic")


MAX_SCALE_RATIO = 1.25            # adult leads may differ in height, not in body proportion system


def _scale(actor):
    r = _record(actor) or {}
    return float((r.get("body") or {}).get("scale") or 1.0)


def cast_problems(major, waivers=None):
    waivers = waivers or {}
    sigs, probs = {}, []
    for a in major:
        s = signature(a)
        if s is None:
            probs.append("%s: no cast record (assets/styleNN/cast/<id>.json)" % a)
        else:
            sigs[a] = s
    if len(sigs) < 2:
        return probs
    scales = {a: _scale(a) for a in sigs}
    hi, lo = max(scales.values()), min(scales.values())
    if lo > 0 and hi / lo > MAX_SCALE_RATIO:
        big, small = max(scales, key=scales.get), min(scales, key=scales.get)
        if not ((waivers.get(big) or {}).get("user_said") or (waivers.get(small) or {}).get("user_said")):
            probs.append("%s is %.2fx the size of %s: past %.2fx the cast stops reading as one world (or record the user's words)"
                         % (big, hi / lo, small, MAX_SCALE_RATIO))
    ref = next(iter(sigs))
    for a, s in sigs.items():
        diff = [k for k in s if s[k] != sigs[ref][k]]
        if diff and not (waivers.get(a) or {}).get("user_said"):
            probs.append("%s does not match %s in %s (%s vs %s): build them in one art direction, or record the user's words in "
                         "cast.waivers" % (a, ref, ", ".join(diff), ", ".join(str(s[k]) for k in diff),
                                           ", ".join(str(sigs[ref][k]) for k in diff)))
    return probs


# ------------------------------------------------------------------ checks

def _exists(path, clip):
    p = Path(path)
    return (p if p.is_absolute() else ROOT / p).is_file() or (CLIPS / clip / p).is_file()


INTERACTION_KINDS = ("catch", "hug", "hands", "fight", "carry", "handover")
INTERACTION_NOTES = ("joints", "weight", "timing")      # what the bent joints, the weight transfer and the timing are


def _contact_problems(entry, clip, stage="plan"):
    probs = []
    name = entry.get("name")
    if entry.get("kind") not in INTERACTION_KINDS:
        probs.append("interaction %r: kind must be one of %s" % (name, ", ".join(INTERACTION_KINDS)))
    for k in INTERACTION_NOTES:
        if not str(entry.get(k) or "").strip():
            probs.append("interaction %r: say what the %s are (%s)" % (name, k, {"joints": "which knees and elbows bend, how far",
                         "weight": "who takes whose weight, and how it shows", "timing": "when contact starts, holds and ends"}[k]))
    if stage in ("evidence", "final") and not _exists(entry.get("motion_sample") or "", clip):
        probs.append("interaction %r: no motion sample (a short clip or contact sheet of the action)" % name)
    rep = entry.get("contact_report")
    if not rep or not _exists(rep, clip):
        return probs + ["interaction %r: no contact report (python tools/contact_report.py <scene> --json <file>)" % name]
    p = Path(rep)
    p = p if p.is_absolute() else (ROOT / p if (ROOT / p).is_file() else CLIPS / clip / p)
    data = json.loads(p.read_text(encoding="utf-8"))
    cs = data.get("contacts") or {}
    if entry.get("kind") in ("handover", "hands", "hug", "carry") and len({k.split(" / ")[0] for k in cs}) < 2:
        probs.append("interaction %r: only one person's hands hold on: a hand-over, held hands, a hug or a carry needs both "
                     "(a prop that vanishes is not a hand-over)" % name)
    if not cs:
        probs.append("interaction %r: the report has no contacts: a gesture near someone is not a hug or a catch" % entry.get("name"))
    for name, c in cs.items():
        if not c.get("touching"):
            probs.append("interaction %r: %s never touches (max %.2f studs)" % (entry.get("name"), name, c.get("max_dist") or -1))
        if (c.get("max_pen") or 0) > 0.06:
            probs.append("interaction %r: %s goes %.2f studs into the body" % (entry.get("name"), name, c["max_pen"]))
    for who, a in (data.get("actors") or {}).items():
        for k in ("floating_frames", "sinking_frames"):
            if a.get(k):
                probs.append("interaction %r: %s has %d %s" % (entry.get("name"), who, a[k], k.replace("_", " ")))
    return probs


def check(clip, stage="plan"):
    L = load(clip)
    d = ddir(clip)
    probs = []
    for key, f in (("script_sha256", "script.txt"), ("director_sha256", "director_prompt.md")):
        if not (d / f).is_file() or sha(d / f) != L["inputs"].get(key):
            probs.append("%s changed since init: the inputs are kept word for word (R15, R4)" % f)
    prompt = (d / "director_prompt.md").read_text(encoding="utf-8") if (d / "director_prompt.md").is_file() else ""
    flat = " ".join(prompt.split())
    reqs = L.get("requirements") or []
    covered = " ".join(" ".join((r.get("quote") or "").split()) for r in reqs + (L.get("notes") or []))
    for _shot, _section, u in units(prompt):
        if " ".join(u.split()) not in covered:
            probs.append("prompt line not covered by any requirement or note: %r" % u[:90])
    for n in L.get("notes") or []:
        if not n.get("why_not_a_requirement"):
            probs.append("note %r: say why it is not a requirement" % (n.get("quote") or "")[:60])
    for r in reqs:
        rid = r.get("id")
        if " ".join((r.get("quote") or "").split()) not in flat:
            probs.append("%s: quote is not an exact piece of the director prompt" % rid)
        st = r.get("status")
        if st not in STATUSES:
            probs.append("%s: status %r is not one of %s (approval is the user's, R1)" % (rid, st, ", ".join(STATUSES[1:])))
        elif st == "open":
            probs.append("%s still open: %s" % (rid, (r.get("quote") or "")[:70]))
        if st in ("implemented", "verified") and not r.get("implementation"):
            probs.append("%s: say where and how it is implemented" % rid)
        if st == "deferred" and not r.get("user_said"):
            probs.append("%s deferred without the user's words: a cut or stand-in needs their yes (R15)" % rid)
        if st == "blocked" and not r.get("reason"):
            probs.append("%s blocked: say what blocks it and who can unblock it" % rid)
        if st == "verified" and stage == "final" and not [e for e in r.get("evidence") or [] if _exists(e, clip)]:
            probs.append("%s verified without evidence files" % rid)
    planned = {str(s.get("id")) for s in L.get("shots") or []}
    if not planned:
        probs.append("no shot plan: every significant shot needs " + ", ".join(SHOT_FIELDS))
    for s in L.get("shots") or []:
        miss = [f for f in SHOT_FIELDS if not str(s.get(f) or "").strip()]
        if miss:
            probs.append("shot %s: missing %s" % (s.get("id"), ", ".join(miss)))
    for r in reqs:
        if r.get("shot") and planned and str(r["shot"]) not in planned:
            probs.append("%s belongs to shot %s, which is not in the shot plan" % (r.get("id"), r["shot"]))
    major = (L.get("cast") or {}).get("major") or []
    if not major:
        probs.append("cast.major is empty: list the episode's major characters (sNN:id)")
    probs += cast_problems(major, (L.get("cast") or {}).get("waivers"))
    for e in L.get("interactions") or []:
        probs += _contact_problems(e, clip, stage)
    if stage in ("evidence", "final"):
        for k in EVIDENCE_ITEMS:
            e = (L.get("evidence") or {}).get(k) or {}
            if not [p for p in e.get("paths") or [] if _exists(p, clip)]:
                probs.append("evidence %s: no existing still, sheet or clip" % k)
            if e.get("looked_at") not in LOOKED:
                probs.append("evidence %s: looked_at must be inspected (you looked) or owner_to_verify (you could not)" % k)
            if not e.get("note"):
                probs.append("evidence %s: write what the picture shows, or what the owner should check" % k)
    if stage == "final":
        for k in GATES:
            g = (L.get("gates") or {}).get(k) or {}
            if g.get("status") not in GATE_STATUS:
                probs.append("gate %s (%s): status must be pass, fail or owner_to_verify" % (k, GATES[k]))
            elif g["status"] == "fail":
                probs.append("gate %s failed: %s" % (k, g.get("note") or GATES[k]))
            if not [p for p in g.get("evidence") or [] if _exists(p, clip)]:
                probs.append("gate %s: no evidence file (a checkbox is not evidence)" % k)
            if not g.get("note"):
                probs.append("gate %s: no note on what the evidence shows" % k)
    return probs


def status(clip):
    L = load(clip)
    rows = {}
    for r in L.get("requirements") or []:
        rows.setdefault(r.get("category"), {}).setdefault(r.get("status"), 0)
        rows[r.get("category")][r.get("status")] += 1
    print("requirements by category and status:")
    for c in sorted(rows):
        print("  %-12s %s" % (c, ", ".join("%s %d" % kv for kv in sorted(rows[c].items()))))
    still = [r for r in L.get("requirements") or [] if r.get("status") in ("open", "blocked", "deferred")]
    for r in still:
        print("  %s %-8s %s" % (r["id"], r["status"], (r.get("quote") or "")[:80]))
    ev = L.get("evidence") or {}
    print("evidence:", ", ".join("%s %s" % (k, (ev.get(k) or {}).get("looked_at") or "missing") for k in EVIDENCE_ITEMS))
    g = L.get("gates") or {}
    print("visual gates:", ", ".join("%s %s" % (k, (g.get(k) or {}).get("status") or "-") for k in GATES))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("init")
    a.add_argument("clip")
    a.add_argument("--script", required=True)
    a.add_argument("--director", required=True)
    a.add_argument("--force", action="store_true")
    a = sub.add_parser("check")
    a.add_argument("clip")
    a.add_argument("--stage", choices=("plan", "evidence", "final"), default="plan")
    a = sub.add_parser("status")
    a.add_argument("clip")
    a = sub.add_parser("cast")
    a.add_argument("actors", nargs="+")
    o = ap.parse_args(argv)
    if o.cmd == "init":
        init(o.clip, o.script, o.director, o.force)
        return 0
    if o.cmd == "status":
        status(o.clip)
        return 0
    if o.cmd == "cast":
        probs = cast_problems(o.actors)
        for a in o.actors:
            print(a, json.dumps(signature(a)))
    else:
        probs = check(o.clip, o.stage)
    for p in probs:
        print("PROBLEM:", p)
    print("%d problem(s)%s" % (len(probs), "" if o.cmd == "cast" else " at stage %s" % o.stage))
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main())
