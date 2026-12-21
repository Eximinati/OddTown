"""/oddtown production helper: the deterministic half of the master skill (no AI, no Blender).

The skill (`.claude/skills/oddtown/SKILL.md`) decides WHAT to do; this tool answers questions and keeps records, so a model never has to
scan the repository. Every command prints compact text (or JSON with --json). Pure Python, no extra packages.

    python tools/oddtown.py route "make a 60 second regression story"      which workflow does this request mean?
    python tools/oddtown.py assets [--q words] [--category c] [--style s] [--tag t] [--id x] [--commercial] [--limit n]
    python tools/oddtown.py menu [look]                                    the looks to pick from; with a pick, everything else
    python tools/oddtown.py styles [style_02]                              the six style contracts and their real status
    python tools/oddtown.py prefs [show | set <key> <value> | reset]       editable production preferences (memory/preferences.json)
    python tools/oddtown.py project new <name> --request "..." [--style style_02] [--aspect 9:16] [--workflow video] [--renderer threejs]
    python tools/oddtown.py project status <name> | list | resume [name]
    python tools/oddtown.py project state <name> <state> [--note "..."]    lifecycle (see STATES)
    python tools/oddtown.py project sync <name>                            record plan / script / audio / asset versions + a revision when they changed
    python tools/oddtown.py project approve <name> <look|audio|final> --user-said "their words"     only ever the USER's words
    python tools/oddtown.py project feedback <name> "text" [--scope seg:2,3|audio|captions|look] [--change "..."]
    python tools/oddtown.py project budget <name> --res 540x960 --frames 1500 --max-s-per-frame 60 --user-said "..."
    python tools/oddtown.py project usage <name> [--model m] [--new-assets n] [--reused-assets n] [--render-s s] [--cache-hits n]
    python tools/oddtown.py script check <name>                            the beats' words must equal script.txt, which must equal the locked original
    python tools/oddtown.py script lock <name>                             keep an immutable copy of the script (script.original.txt)
    python tools/oddtown.py ideas add|list|seen ...                        idea history (memory/ideas.json): nothing is pitched twice
    python tools/oddtown.py lessons add|list ...                           distilled production lessons with evidence and scope
    python tools/oddtown.py performance add|list ...                       manual channel results (no API)
    python tools/oddtown.py series show|continuity <series>                the series bible, loaded in compact form
    python tools/oddtown.py estimate <name> [--res WxH]                    frames, hours on this computer, authorization text
    python tools/oddtown.py bible check|needs|covered <name>                the novelist's story bible: consistent? what does it need? all matched?
    python tools/oddtown.py bible plan <name> --cast id=avatar --set loc=set   write plan.json from the bible's shot list
    python tools/oddtown.py bible todo <name>                               the short checklist: what is left to build
    python tools/oddtown.py docs <file> --list | --section "words"           one section of a manual, not the whole file

Files: memory/*.json (preferences, ideas, lessons, performance), series/<id>/, bounce/clips/<name>/project.json.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MEMORY = ROOT / "memory"
CLIPS = ROOT / "bounce" / "clips"
SERIES = ROOT / "series"
STYLES_DIR = ROOT / "production" / "styles"
sys.path[:0] = [str(ROOT)]

STATES = ["requested", "researching", "idea_selected", "script_prepared", "script_locked", "production_planned", "assets_resolving",
          "assets_ready", "audio_ready", "storyboard_ready", "preview_ready", "refinement_requested", "preview_approved",
          "commercial_checks_pending", "final_authorized", "final_completed", "delivery_ready"]
REWORK = {"script_prepared", "production_planned", "assets_resolving", "audio_ready", "storyboard_ready", "refinement_requested",
          "preview_ready"}                     # a project may step back to these (feedback, a changed script, a new voice)
NEXT_ACTION = {
    "requested": "research or pick an idea (production/workflows/ideas.md). The user's own script: keep it as it is, `script lock`, then the novelist around it (production/workflows/story_bible.md)",
    "researching": "finish research, write the idea into the project (ideas add), pick one",
    "idea_selected": "draft the script (production/writing/), then the story bible (production/workflows/story_bible.md), originality review, user's yes, `script lock`",
    "script_prepared": "review the script (production/qa/review_checklists.md), then `script lock`",
    "script_locked": "story bible if there is none (production/workflows/story_bible.md), `bible needs`, then stage plan.json from it, `make_video.py check` to 0 problems",
    "production_planned": "resolve assets: `oddtown.py assets` for every id; build only what is missing (production/workflows/missing_assets.md)",
    "assets_resolving": "finish missing assets, register them (manifest + lock), then state assets_ready",
    "assets_ready": "make the narration: `make_video.py voice` (or the user's own recording with --own-audio --rights)",
    "audio_ready": "stills of the hook and every new insert (`story_still.py`), look at them, fix, then state storyboard_ready",
    "storyboard_ready": "render the preview inside the authorised budget (`make_video.py preview`, one Blender job at a time)",
    "preview_ready": "self-review with the sampled contact sheets, bounded fixes (max 2 passes), then show the user",
    "refinement_requested": "translate the note into a plan.json / voice / caption change, `preview --list-changes`, redraw only what changed",
    "preview_approved": "commercial checks: `provenance.py <clip> --mode commercial`, audio QA; then ask the user to authorise the final",
    "commercial_checks_pending": "fix what the commercial report names; never weaken the gate",
    "final_authorized": "`make_video.py final <name> --authorize-1080p` inside the authorised scope",
    "final_completed": "verify out.mp4 and out.provenance.json, then prepare the publishing package (manual publication only)",
    "delivery_ready": "done: the user publishes by hand",
    "blocked": "read project.json -> blockers and ask the user for exactly that",
}


# ------------------------------------------------------------------ small helpers

def now():
    return datetime.datetime.now().isoformat(timespec="seconds")


def sha(path):
    path = Path(path)
    if not path.is_file():
        return None
    data = path.read_bytes()
    if path.suffix.lower() in (".json", ".txt", ".md", ".py"):
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def read_json(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {} if default is None else default


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".%d.tmp" % os.getpid())
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def words(text):
    return re.findall(r"[^\s]+", text)


def norm_text(text):
    return " ".join(text.split())


def out(data, as_json=False):
    if as_json or not isinstance(data, str):
        print(json.dumps(data, indent=1, ensure_ascii=False))
    else:
        print(data)


# ------------------------------------------------------------------ intent routing (deterministic, tested)

ROUTES = [   # first match wins; (workflow, regex). `scope` tells the skill what NOT to do.
    ("video", r"\b(phase 3|creative intelligence|reference analysis|reference-inspired|creative-production|creative director)\b"),
    ("video", r"\b(analyze|study|inspect)\b.*\b(reference videos?|rejected (video|output)|creative references?)\b"),
    ("resume", r"\b(resume|continue|carry on|pick up)\b.*\b(previous|last|project|video|where)\b|^(?:/oddtown )?(?:please )?resume\b"),
    ("series_continue", r"\b(continue|next|sequel)\b.*\b(episode|season|series|part)\b|\bepisode \d+"),
    # "final", "music", "title"... are ordinary words in a story idea: they only name a job when they are used as one
    ("final", r"^(?:/oddtown )?(?:final|finali[sz]e|export|deliver)\b|\bfinal (?:video|render|export|version|cut|mp4)\b"
              r"|\b(?:render|draw|make|do|run|create|export)\b.{0,20}\bthe final\b|\bfinali[sz]e (?:it|the|my)\b"
              r"|\b(?:export|deliver) (?:it|the|my|this)\b"),
    ("thumbnail_title", r"\bthumbnails?\b|^(?:(?!\b(?:about|where|who|whose)\b).)*\b(?:titles?|description|tags)\b"),
    ("dub", r"\b(dub|translate|another language|in (spanish|hindi|urdu|french|german|arabic))\b"),
    ("replace_music", r"\b(?:replace|change|swap|remove|mute)\b.{0,24}\b(?:music|soundtrack)\b"
                      r"|\b(?:music|soundtrack)\b.{0,16}\b(?:replaced|changed|swapped|removed)\b"
                      r"|\b(?:different|other) (?:music|soundtrack)\b|^(?:/oddtown )?no music\b"),
    ("change_wardrobe", r"\b(clothes|outfit|wardrobe|costume|hair)\b.*\b(change|replace|new|different)\b|\b(change|replace)\b.*\b(clothes|outfit|hair)\b"),
    ("refine", r"\b(?:scene|beat) \d+\b"
              r"|\b(?:make|improve|change|fix|redo|remove)\b.{0,30}\b(?:scene|ending|opening|hook|shot|effect|clock|lighting|camera|captions?)\b"
              r"|^(?:/oddtown )?(?:the )?(?:ending|opening|hook|camera|captions?)\b"
              r"|\b(?:make (?:it|her|him|them|this|that)|looks?|make the .{0,30}) (?:a (?:bit|little) )?(?:more )?"
              r"(?:darker|brighter|longer|shorter|cinematic|dramatic|scared|slower|faster)\b"
              r"|^(?:/oddtown )?(?:a (?:bit|little) )?(?:darker|brighter|longer|shorter|slower|faster)\b"),
    ("preview", r"\b(preview|draft|render a test)\b"),
    ("styles", r"\b(show|list|what)\b.*\bstyles?\b"),
    ("characters_list", r"\b(show|list|see|which)\b.*\b(characters?|cast|actors?)\b"),
    ("character", r"\b(create|make|build|design|new)\b.*\bcharacters?\b"),
    ("environment", r"\b(build|create|make|design|new)\b.*\b(environment|set|location|room|hospital|school|town|forest|house|city|place)\b"),
    ("own_script", r"\b(use|here is|here's|my)\b.*\b(script|story text)\b.*\b(exactly|word for word|as is|as it is)\b|\bexactly\b.*\bscript\b"),
    ("improve_script", r"\b(improve|edit|rewrite|polish|fix)\b.*\b(my )?script\b"),
    ("own_audio", r"\b(from|use|with)\b.*\b(my|own|recorded)\b.*\b(audio|voice|recording)\b"),
    ("ideas", r"\b(ideas?|brainstorm|pitch|premises?|concepts?)\b"),
    ("script", r"\b(write|draft)\b.*\b(script|story|light novel)\b|\b(light novel|story bible|world bible|storyboard|production script)\b"),
    ("video", r"\b(make|create|produce|start|let's start|lets start|generate|prepare)\b.*\b(video|short|story|episode|film)\b"),
    ("surprise", r"\bsurprise\b"),
    ("video_genre", r"\b(suspense|horror|comedy|romance|romantic|mystery|regression|isekai|time loop|thriller|drama|fantasy)\b"),
]   # a genre word alone means a video; next to another job ("write a romance script") it only describes that job
# "make a video about ..." is new work, whatever words the story idea contains. Words between the article and "video" may
# describe it (horror, funny, 60 second) but not turn it into another job (a thumbnail for the video, a shorter video).
_NOT_A_DESCRIPTION = (r"(?:thumbnail|title|character|set|script|preview|test|draft|final|shorter|longer|darker|brighter|faster|slower|more|"
                      r"better|for|of|from|in|to|with)\b")
NEW_VIDEO = (r"\b(?:make|create|produce|generate)(?: me)? (?:a|an|another|one more)(?: new)?"
             r"(?: (?!" + _NOT_A_DESCRIPTION + r")[\w'-]+){0,4} (?:video|short|film|movie)\b"
             r"|\bmake (?:it|this) (?:into )?a (?:video|short)\b")

SCOPE = {   # what each workflow may produce; anything else is out of scope unless the user asks
    "ideas": "ideas only: no script, no render", "script": "script and story bible only: no render", "improve_script": "edit the script, keep the original",
    "own_script": "use the words exactly; stage, voice and render only what is asked", "own_audio": "keep the audio; derive timings from it",
    "character": "build and register the character only", "environment": "build and register the environment only",
    "styles": "read-only", "characters_list": "read-only", "resume": "continue the recorded project from its state",
    "series_continue": "load only the series bible and the characters needed", "preview": "preview render inside the authorised budget",
    "refine": "scoped change: redraw only affected segments", "replace_music": "audio-only: frames untouched",
    "change_wardrobe": "wardrobe variant (new id), then redraw only affected segments", "final": "needs preview approval and 1080p authorisation",
    "thumbnail_title": "publishing package pieces only", "dub": "voice + captions; staging reused", "video": "full production through preview",
    "surprise": "full production with autonomous creative choices; explain the significant ones",
}


# "you choose": the user leaves the look to us. Only when the thing chosen is the look, everything, or nothing in
# particular: "you decide the plot" or "you pick the cast" still gets the looks shown first.
_CHOOSE = r"\byou (?:can )?(?:choose|pick|decide)\b|\b(?:choose|pick|decide) for me\b"
AUTO_STYLE = (r"(?:" + _CHOOSE + r")(?=\s*(?:$|[.!?,;:]|(?:the |a |an |my )?(?:visual |art )?(?:look|style)\b"
              r"|everything\b|anything\b|it all\b|for me\s*(?:$|[.!?,;:])))"
              r"|\b(?:choose|pick|decide) (?:the |a )?(?:look|style) for me\b"
              r"|\bany (?:look|style) (?:is fine|works|you (?:like|want))\b"
              r"|\b(?:a |any |the )?(?:suitable|fitting|matching) (?:existing )?(?:look|style)\b")


def route(text):
    """-> dict(workflow=<primary>, also=[other intents found], scope=<what to do>, constraints=[rules that ride along]) plus the
    task routing of tools/task_router.py (task, genres, format, aspect, renderer, read, on_demand, gates, missing).
    Every matching intent is reported: 'use my script exactly and I will record my own audio' is own_script AND own_audio."""
    import task_router
    return task_router.enrich(_route(text), text)


def _route(text):
    t = text.strip().lower()
    named = style_named(t)
    if not t or t in ("start", "begin", "hello", "hi", "help"):
        return dict(workflow="menu", also=[], constraints=[], style=None, needs_style=True,
                    scope="show the looks (`oddtown.py menu`) and ask which one")
    found = []
    whole = bool(re.search(r"\b(video|short|story|episode|film)\b", t))
    asked = re.sub(r"\byou (choose|pick|decide) (the |a |an )?(title|music)\b", "", t)     # not a title / music job
    for name, rx in ROUTES:
        if name == "environment" and whole:             # "a video set in a school" is a video, not a request to build a set
            continue
        if re.search(rx, asked) and name not in found:
            found.append(name)
    if "video_genre" in found:
        found = [f for f in found if f != "video_genre"] or ["video"]
    if re.search(NEW_VIDEO, asked) and found[:1] != ["video"]:
        found = ["video"] + [f for f in found if f in ("own_script", "own_audio", "script", "ideas", "surprise")]
    if not found:
        return dict(workflow="ask", also=[], constraints=[], style=named, needs_style=named is None,
                    scope="request not understood: ask one short question")
    primary = found[0]
    if primary in ("script", "ideas", "own_script", "own_audio", "improve_script", "surprise") and "video" in found:
        primary = "video"                                 # a whole video includes its script and ideas
    if primary == "surprise" and "video" not in found:
        primary = "surprise"
    also = [f for f in found if f != primary]
    constraints = [SCOPE[c] for c in ("own_script", "own_audio") if c in found and c != primary]
    scope = SCOPE.get(primary, "")
    if primary == "video" and "own_script" in found:
        scope = "full production through preview, with the script untouched"
    auto = named is None and primary in NEW_WORK and bool(re.search(AUTO_STYLE, t))
    if auto:
        constraints = constraints + ["the user left the look to you: pick the one that fits the story and say why in one line"]
    return dict(workflow=primary, also=also, constraints=constraints, scope=scope, style=named,
                needs_style=named is None and primary in NEW_WORK and not auto, auto_style=auto)


# ------------------------------------------------------------------ style picker: the look comes first, the instructions after

NEW_WORK = {"menu", "ask", "ideas", "script", "video", "surprise", "own_script", "own_audio", "character", "environment"}
STYLE_WORDS = {   # words in a request that already name a look
    "style_01": r"\bstyle[ _-]?0?1\b|\bblocky (style|look)\b",
    "style_02": r"\bstyle[ _-]?0?2\b|\broblox look\b",        # "a roblox video" alone still gets the picker
    "style_03": r"\bstyle[ _-]?0?3\b|\bfantasy (style|look)\b",
    "style_04": r"\bstyle[ _-]?0?4\b|\b(robot|robotic) (style|look)\b",
    "style_05": r"\bstyle[ _-]?0?5\b|\bvoxel",
    "style_06": r"\bstyle[ _-]?0?6\b|\bfaceless (style|look|video|short)\b|\bin faceless\b",
    "style_07": r"\bstyle[ _-]?0?7\b|\bspirit[- ]?kin\b|\banime[- ](style|look|characters?|video|short)\b",
}


def style_named(text):
    found = [sid for sid, rx in STYLE_WORDS.items() if re.search(rx, text.lower())]
    return found[0] if len(found) == 1 else None          # none, or two named: ask


def all_styles():
    return [s for s in (read_json(f) for f in sorted(STYLES_DIR.glob("*.json"))) if s]


def ready_styles():
    return [s for s in all_styles() if s["implementation_status"].startswith("implemented")]


def menu(choice=None):
    """No choice: only the looks. A choice (number, id or name): that look, then everything else."""
    ready = ready_styles()
    if not choice:
        rows = ["PICK A LOOK FIRST. Show these to the user and ask which one. Nothing else starts until they answer.", ""]
        for n, s in enumerate(ready, 1):
            rows.append("  %d. %s  (%s)\n     %s" % (n, s["name"], s["id"], s["identity"]))
            if s.get("picture") and (ROOT / s["picture"]).is_file():
                rows.append("     picture: %s" % s["picture"])
            if s.get("compare_picture") and (ROOT / s["compare_picture"]).is_file():
                rows.append("     design next to its reference: %s" % s["compare_picture"])
        later = [s["name"] for s in all_styles() if s not in ready]
        if later:
            rows += ["", "  Not built yet (can be built first if they want one): " + ", ".join(later)]
        if (ROOT / "renders/styles/all_styles.png").is_file():
            rows += ["", "All of them in one picture: renders/styles/all_styles.png"]
        if (ROOT / "renders/styles/designs.png").is_file():
            rows += ["The storybook designs in their own places: renders/styles/designs.png"]
        rows += ["", "After they pick:  python tools/oddtown.py menu <number or id>"]
        return "\n".join(rows)
    key = str(choice).strip().lower()
    pick = None
    if key.isdigit() and 1 <= int(key) <= len(ready):
        pick = ready[int(key) - 1]
    for s in all_styles():
        if key in (s["id"], s["name"].lower()) or style_named(key) == s["id"]:
            pick = s
    if pick is None:
        return "no such look: %r\n\n%s" % (choice, menu())
    if pick not in ready:
        return "%s is not built yet (%s). Offer to build it, or pick another:\n\n%s" % (
            pick["name"], pick["implementation_status"], menu())
    rows = ["LOOK: %s (%s)" % (pick["name"], pick["id"]), pick["identity"], ""]
    cast = [a for a in styles_registry().all_avatars(ROOT) if styles_registry().style_of(a) == pick["id"]]
    if cast:
        rows.append("Cast already built: " + ", ".join(cast))
    if pick.get("sets"):
        rows.append("Places already built: " + ", ".join(pick["sets"]))
    rows.append("Major characters share one art direction (`python tools/director.py cast <ids>`); another look's cast only "
                "for a story reason, with the user's yes.")
    rows.append("(The story is still written without looking at these: new people and places get built.)")
    if pick.get("direction"):
        rows += ["", "How to direct this look:"] + ["- " + d for d in pick["direction"]]
    rows += ["", "Start the project with:  python tools/oddtown.py project new <name> --style %s --request \"...\"" % pick["id"],
             "", "=" * 70, "", PRODUCER_BRIEF]
    return "\n".join(rows)


PRODUCER_BRIEF = """Producer instructions (progressive: read only what the task needs)

1. `python tools/oddtown.py route "<their words>"`, then read its `read` files (production/RULES.md and the task's cards) and its
   `story` files when there is a story to write. Do the union of `workflow` and `also`. Ask only what `missing` lists or the rules
   reserve for the user (R1, R2, R6).
2. The picked look is the story's home look. Major characters stay in one art direction; a set may come from any look. Never
   fake a style by relabelling. A director prompt: `production/cards/cinematic.md` (R15).
3. Deterministic tools before reading files: `python tools/oddtown.py assets|project|script|bible|estimate|docs ...`.
   The full producer reference (tools table, effort modes, storybook designs, resume, delivery message):
   production/workflows/producer.md, opened when needed."""


# ------------------------------------------------------------------ asset index (derived; manifest stays the authority)

def _stub_bpy():
    for name in ("bpy", "mathutils", "bmesh"):
        sys.modules.setdefault(name, types.ModuleType(name))
    sys.modules["mathutils"].Vector = lambda *a: a


def styles_registry():
    sys.path.insert(0, str(ROOT / "bounce" / "core"))
    import styles
    return styles


def _load_engine():
    _stub_bpy()
    sys.path[:0] = [str(ROOT / "bounce/core"), str(ROOT / "bounce/camera"), str(ROOT / "bounce/render"), str(ROOT / "bounce/moves")]
    import cine, fx, lighting_presets, propinfo, provenance  # noqa: E401
    return cine, fx, lighting_presets, propinfo, provenance


def build_index():
    """Every discoverable thing as a small record: id, category, style, tags, commercial, status, note."""
    cine, fx, presets, propinfo, provenance = _load_engine()
    man = provenance.Manifest()
    recs = []

    def add(id_, category, style, tags, commercial, status="", note="", **extra):
        recs.append(dict(id=id_, category=category, style=style, tags=sorted({str(t).lower() for t in tags if t}), commercial=commercial,
                         status=status, note=note, **extra))

    for avatar in styles_registry().all_avatars(ROOT):
        f = Path(styles_registry().record_path(avatar, ROOT))
        sid = styles_registry().style_of(avatar)
        r = read_json(f)
        bad = provenance.check_actor(man, avatar)
        tags = ["character", sid, "student" if r["id"] in ("kai", "nora") else "teacher" if sid == "style_02" else "person", r["id"],
                r.get("body", {}).get("type", ""),
                r.get("personality", "").split(".")[0], r["outfit"]["asset_id"], r["hair"]["asset_id"], r.get("series", "")]
        tags += [a["asset_id"] for a in r.get("accessories", [])] + r.get("capabilities", []) + r.get("performance", {}).get("gestures", [])
        add(avatar, "character", sid, tags, bad is None, r.get("status", ""), r.get("personality", ""),
            rig=r.get("body", {}).get("rig"), version=r.get("version"), actions=r.get("capabilities", []), sha256=sha(f),
            wardrobe=[r["outfit"]["asset_id"]] + [a["asset_id"] for a in r.get("accessories", [])], reason=bad)
    for f in sorted((ROOT / "bounce/render/setlib").glob("*.py")):
        bad = provenance.check_set(man, f.stem)
        meta = read_json(f.with_suffix(".json"))
        spots = meta.get("spots", {})
        spot_names = list(spots.keys()) if isinstance(spots, dict) else [str(x) for x in spots]
        add("set:" + f.stem, "environment", meta.get("style") or ("style_02" if (f.stem == "classroom" or bad is None) else "legacy"), [f.stem, "environment", meta.get("use", ""),
            meta.get("look", "")] + spot_names[:12], bad is None,
            "cleared" if bad is None else "blocked", meta.get("use", ""), reason=bad, spots=spot_names)
    proplib = (ROOT / "bounce/render/proplib.py").read_text(encoding="utf-8")
    school = set(re.findall(r"def (\w+)\(k\):\n(?:    .*\n)*?    from (?:school|dragon)_props import", proplib))
    for name, info in sorted(propinfo.PROPS.items()):
        s02 = name in school
        add("prop:" + name, "prop", "style_02" if s02 else "legacy", [name.replace("_", " "), "prop", "hand-held" if info.get("hand") else "placed",
            "school" if s02 else ""], True if s02 else "engine-procedural", "built in code" if s02 else "Roblox-styled engine prop",
            "size studs %s" % (info["size"],), size=info["size"], hand=bool(info.get("hand")))
    for kind in fx.KINDS:
        add("fx:" + kind, "visual effect", "any", [kind, "effect"], True, "verified", "bounce/render/fx.py")
    for name, t in cine.TYPES.items():
        add("shot:" + name, "camera", "any", [name, "shot", t.get("purpose", "")], True, "verified", t.get("purpose", ""))
    for name in sorted(presets.PRESETS):
        add("light:" + name, "lighting", "any", [name, "lighting", "mood"] + name.split("_"), True, "verified")
    for name, what in (("holo", "blue manhwa status window"), ("holo_red", "red warning window"),
                       ("jade", "murim jade System window"), ("jade_red", "murim jade warning window")):
        add("window:" + name, "system window", "any", ["system window", "sign", "level", "status", "quest", "reward", "warning",
            "above head", "follow", "hud", "top of screen", "manhwa", name], True, "verified",
            '%s: plan.json signs {"text", "follow": actor | "hud": true, "style": "%s"}' % (what, name))
    src = (ROOT / "bounce/tools/plan_story.py").read_text(encoding="utf-8")
    verbs = sorted(set(re.findall(r'verb == "(\w+)"', src)) | {v for grp in re.findall(r'verb in \(([^)]*)\)', src) for v in re.findall(r'"(\w+)"', grp)})
    for v in verbs:
        add("verb:" + v, "animation", "style_02", [v, "action", "animation"], True, "verified", "plan.json do:%s" % v)
    import face_state
    for e in sorted(set(face_state.EMOTIONS) | set(face_state.ALIASES)):
        add("face:" + e, "expression", "style_02", [e, "emotion", "face"], True, "verified", "bounce/core/face_state.py")
    for f in sorted((ROOT / "assets/sfx").glob("*.wav")):
        bad = provenance.check_path(man, f)                     # the same test the gate applies: manifest entry + locked hash
        add("sfx:" + f.stem, "sound effect", "any", [f.stem.replace("_", " "), "sfx", "sound"], bad is None, "cleared" if bad is None else "NOT CLEARED",
            "assets/sfx", reason=bad)
    for f in sorted((ROOT / "assets/fonts").glob("*.ttf")):
        bad = provenance.check_path(man, f)
        add("font:" + f.stem, "typography", "any", [f.stem, "font"], bad is None, "cleared-ofl" if bad is None else "NOT CLEARED", reason=bad)
    for e in man.entries:
        cat = e.get("category", "")
        status = e.get("commercial_usage_status", "")
        if cat in ("voice-provider", "audio", "story", "tool", "engine", "environment", "texture", "clothing", "hair", "accessory", "face",
                   "character-head", "props", "character", "font"):
            add("manifest:" + e["asset_id"], cat, e.get("style", ""), [e["asset_id"], cat] + list(e.get("tags", [])), man.usable(e), status,
                (e.get("license_evidence", "") or "")[:140], version=e.get("version"), generator=e.get("generator"))
    status_file = ROOT / "assets" / "character_status.json"      # generated from the gate (tools/character_status.py)
    per_style = read_json(status_file).get("styles", {}) if status_file.is_file() else {}
    for f in sorted(STYLES_DIR.glob("*.json")) if STYLES_DIR.is_dir() else []:
        s = read_json(f)
        n = per_style.get(s["id"], {"cleared": 0, "total": 0})
        add("style:" + s["id"], "style", s["id"], [s["id"], s.get("name", ""), "style"], n["cleared"] > 0,
            "%s; %d of %d characters cleared" % (s.get("implementation_status", ""), n["cleared"], n["total"]),
            s.get("identity", "")[:140])
    return recs


def search(recs, q="", category=None, style=None, tag=None, id_=None, commercial=False, limit=30):
    qs = [w for w in re.split(r"\W+", q.lower()) if w]
    res = []
    for r in recs:
        if id_ and r["id"] != id_ and not r["id"].endswith(":" + id_):
            continue
        if category and category.lower() not in r["category"].lower():
            continue
        if style and style.lower() not in str(r["style"]).lower():
            continue
        if tag and tag.lower() not in r["tags"]:
            continue
        if commercial and r["commercial"] is not True:
            continue
        hay = " ".join([r["id"], r["category"], r["note"]] + r["tags"]).lower()
        score = sum(hay.count(w) for w in qs)
        if qs and any(w not in hay for w in qs):
            continue
        res.append((-score, r["id"], r))
    res.sort(key=lambda x: (x[0], x[1]))
    return [r for _, _, r in res[:limit]]


def fmt_asset(r):
    com = {True: "commercial-ok", False: "BLOCKED"}.get(r["commercial"], str(r["commercial"]))
    return "%-34s %-14s %-9s %-13s %s" % (r["id"], r["category"], str(r["style"])[:9], com, (r["status"] or "")[:28])


# ------------------------------------------------------------------ preferences

DEFAULT_PREFS = {
    "_doc": "Editable production preferences. Defaults are suggestions, NOT approvals. Change with `oddtown.py prefs set key value`.",
    "effort": "balanced", "preferred_styles": ["style_02"], "typical_duration_s": 60, "language": "en",
    "narration": {"mode": "own-recording-preferred", "guide_voice": "kokoro:am_michael"}, "music": "none-by-default",
    "captions": "word", "preferred_genres": [], "research_depth": "focused", "preview": {"profile": "preview", "draft_first": False},
    "approved_rendering": {"note": "set per project with `project budget`; nothing is pre-approved"},
    "publishing": "manual", "artistic_feedback": [],
}
EFFORT = {
    "economy": "prefer existing assets; one agent; compact plan; deterministic checks; targeted stills only",
    "balanced": "focused research when useful; strong story; relevant specialist review; build missing assets; selective refinement",
    "premium": "deeper research; advisor for key decisions; several specialist views when justified; up to 2 bounded refinement passes",
}


def load_prefs():
    p = read_json(MEMORY / "preferences.json")
    merged = dict(DEFAULT_PREFS)
    merged.update(p)
    return merged


def cmd_prefs(a):
    path = MEMORY / "preferences.json"
    if a.action in (None, "show"):
        p = load_prefs()
        p["_effort_meaning"] = EFFORT.get(p.get("effort"), "")
        return out(p, True)
    if a.action == "reset":
        write_json(path, DEFAULT_PREFS)
        return out("preferences reset to the editable defaults")
    p = load_prefs()
    key, value = a.args[0], a.args[1]
    if key == "effort" and value not in EFFORT:
        sys.exit("effort must be economy, balanced or premium")
    try:
        value = json.loads(value)
    except ValueError:
        pass
    cur = p
    parts = key.split(".")
    for part in parts[:-1]:
        cur = cur.setdefault(part, {})
    cur[parts[-1]] = value
    write_json(path, p)
    out("saved %s" % key)


# ------------------------------------------------------------------ projects

def _safe_id(name, kind="project"):
    if not name or "/" in name or "\\" in name or ".." in name or name in (".", ".."):
        sys.exit("invalid %s name %r (must be a plain folder name)" % (kind, name))
    return name


def _write_locked_json(lock_dir, lock_name, path, data, label):
    from bounce.core import joblock
    lock_dir.mkdir(parents=True, exist_ok=True)
    with joblock.JobLock(lock_dir / lock_name, label):
        write_json(path, data)


def pdir(name):
    _safe_id(name, "project")
    d = CLIPS / name
    if not d.is_dir():
        sys.exit("no project %r (bounce/clips/%s). Create it: oddtown.py project new %s --request \"...\"" % (name, name, name))
    return d


def load_project(name):
    d = pdir(name)
    p = read_json(d / "project.json")
    if not p:
        sys.exit("%s has no project.json yet: oddtown.py project new %s --request \"...\"" % (name, name))
    return p


def save_project(name, p):
    from bounce.core import joblock
    d = pdir(name)
    p["updated"] = now()
    lock = joblock.JobLock(d / ".project.lock", "oddtown.py project write %s" % name)
    with lock:
        write_json(d / "project.json", p)


AUTO_REQUEST = "started with make_video.py new"


RENDERERS = ("blender", "threejs")       # production/RULES.md R9: both approved, chosen apart from the look


def new_project(name, request, style="style_02", aspect="9:16", workflow="video", series=None, renderer=None):
    _safe_id(name, "project")
    d = CLIPS / name
    if (d / "project.json").exists():
        old = read_json(d / "project.json")
        if old.get("request") == AUTO_REQUEST and request != AUTO_REQUEST:      # the empty record `new` made: fill it in, keep the rest
            old.update(request=request, style=style, aspect=aspect, aspect_requested=aspect, workflow=workflow, series=series)
            if renderer:
                old["renderer"] = renderer
            save_project(name, old)
            return old
        sys.exit("project %s already exists (use `project resume %s`)" % (name, name))
    d.mkdir(parents=True, exist_ok=True)
    p = dict(schema=1, id=name, title=name.replace("_", " ").title(), request=request, workflow=workflow, state="requested",
             created=now(), updated=now(), bible_required=True, history=[dict(ts=now(), state="requested", note="project created")], style=style, aspect=aspect, aspect_requested=aspect,
             series=series, genre={}, idea={}, research=[], script=dict(versions=[]), cast=[], environments=[], assets={}, audio={}, render={},
             approvals={}, feedback=[], revisions=[], exports=[], blockers=[],
             usage=dict(models=[], new_assets=0, reused_assets=0, render_seconds=0.0, cache_hits=0, refinements=0, regenerated_segments=0))
    if renderer:
        p["renderer"] = renderer
    save_project(name, p)
    return p


def set_state(name, state, note=""):
    p = load_project(name)
    cur = p["state"]
    if state != "blocked" and state not in STATES:
        sys.exit("unknown state %r (states: %s, blocked)" % (state, ", ".join(STATES)))
    if state == "blocked":
        if not note:
            sys.exit("a blocked project needs the exact blocker: --note \"...\"")
        p["blockers"].append(dict(ts=now(), blocker=note, was=cur if cur != "blocked" else p.get("blocked_from")))
        p["blocked_from"] = cur if cur != "blocked" else p.get("blocked_from")
    else:
        if cur == "blocked":
            prev_state = p.pop("blocked_from", None)
            if prev_state in STATES and STATES.index(state) < STATES.index(prev_state) and state not in REWORK:
                sys.exit("cannot move back from %s to %s (rework states: %s)" % (prev_state, state, ", ".join(sorted(REWORK))))
            p["blockers"] = [dict(b, cleared=now()) if "cleared" not in b else b for b in p["blockers"]]
        elif STATES.index(state) < STATES.index(cur) and state not in REWORK:
            sys.exit("cannot move back from %s to %s (rework states: %s)" % (cur, state, ", ".join(sorted(REWORK))))
        if state == "final_authorized":
            probs = final_gate(name)
            if probs:
                sys.exit("%s is not allowed yet: %s. (project approve %s look|audio|final --user-said \"<their words>\")" % (state, "; ".join(probs), name))
        elif state in ("final_completed", "delivery_ready"):
            probs = final_gate(name, post_final=True)
            prov = read_json(pdir(name) / "out.provenance.json")
            live_video = current_hashes(name).get("video")
            if not prov or not prov.get("publishable_assets") or prov.get("out_sha256") != live_video:
                probs.append("out.provenance.json does not certify the current out.mp4 as publishable commercial output")
            if probs:
                sys.exit("%s is not allowed yet: %s" % (state, "; ".join(probs)))
    p["state"] = state
    p["history"].append(dict(ts=now(), state=state, note=note))
    save_project(name, p)
    return p


COVERS = {"look": ["plan", "story_py", "timings", "video"], "audio": ["voice", "timings", "script", "music"],
          "final": ["plan", "story_py", "timings", "voice", "script", "music", "captions", "video"]}
NEGATIVE = re.compile(r"\b(no|nope|not|never|don'?t|do not|stop|wait|reject(ed)?|bad|wrong|redo|cancel|disapprove|refuse)\b", re.I)
# An approval must SAY yes. These read like a refusal word by word but are a yes, so they are read first.
_YES_ANYWAY = re.compile(r"\bno (?:more )?(?:changes?|notes?|problems?|issues?|edits?)(?: needed)?\b|\bnothing (?:is )?(?:wrong|to (?:change|fix))\b"
                         r"|\bnot bad(?: at all)?\b|\b(?:do not|don'?t) (?:change (?:a thing|anything|it)|ask(?: me)?)\b|\bno need to (?:change|ask)\b")
_HOLDS_BACK = re.compile(r"\b(?:maybe|later|idk|unsure|not sure|hmm+|but|terrible|awful|sucks?|horrible|hate|worse|worst|boring|ugly|broken|nahi+n?)\b")
_SAYS_YES = re.compile(r"\b(?:yes|yeah|yep|yup|ya|ok|okay|okey|sure|approved?|good|great|perfect|nice|love|fine|ship(?: it)?|go ahead|proceed|do it|"
                       r"publish|lgtm|awesome|amazing|cool|right|correct|haan|han|theek|thik|sahi|ach+a|bilkul)\b")


def approval_words_problem(said):
    """Why these words cannot be recorded as the user's yes (None = they can). The real protection is that an approval is tied
    to the exact files it was about; this only stops the obvious mistakes."""
    t = said.strip().lower().replace("\u2019", "'")
    rest = _YES_ANYWAY.sub(" ", t)
    if t.endswith("?"):
        return "that is a question, not a yes"
    if NEGATIVE.search(rest):
        return "that reads as a no"
    if _HOLDS_BACK.search(rest):
        return "that holds back or criticises the video"
    if not _SAYS_YES.search(rest) and rest == t:
        return "nothing in it says yes"
    return None


def current_hashes(name):
    """Fingerprints of everything an approval can be about: plan, story.py, timings, script, narration, music, captions, rendered video."""
    d = pdir(name)
    music = [sha(f) for f in sorted((d / "audio").glob("music.*"))]
    pick = d / "audio" / "music_pick.json"              # library tracks: which ones, and their exact bytes
    if pick.is_file():
        music += [sha(pick)] + [sha(ROOT / str(f)) or "missing" for _, f in sorted(read_json(pick).items())]
    caps = [sha(f) for f in (d / "captions.json", d / "post.json") if f.is_file()]
    return dict(plan=sha(d / "plan.json"), story_py=sha(d / "story.py"), timings=sha(d / "timings.json"),
                script=sha(d / "script.txt"), voice=sha(d / "audio" / "vo.wav"),
                music=hashlib.sha256("|".join(music).encode()).hexdigest() if music else None,
                captions=hashlib.sha256("|".join(caps).encode()).hexdigest() if caps else None, video=sha(d / "out.mp4"))


def approval_problem(p, scope, live, ignore_video=False):
    """Why this approval is not valid right now (None = valid): missing, or any covered fingerprint changed since it was given."""
    a = p["approvals"].get(scope)
    if not a:
        return "no %s approval from the user yet" % scope
    keys = [k for k in COVERS[scope] if not (ignore_video and k == "video")]
    changed = [k for k in keys if a.get("hashes", {}).get(k) != live.get(k)]
    if changed:
        return "the %s approval is out of date: %s changed since the user gave it" % (scope, ", ".join(changed))
    return None


def final_gate(name, post_final=False):
    """Everything the user must have approved, checked against the files as they are NOW (not a cached flag). -> list of problems.
    post_final=True allows out.mp4 to match the newly certified commercial final render while still validating all other hashes."""
    p = load_project(name)
    d = pdir(name)
    live = current_hashes(name)
    ignore_video = False
    if post_final and live["video"]:
        prov = read_json(d / "out.provenance.json")
        ignore_video = bool(prov.get("mode") == "commercial" and prov.get("publishable_assets") is True
                            and prov.get("out_sha256") == live["video"])
    probs = [approval_problem(p, sc, live, ignore_video=ignore_video) for sc in ("look", "audio", "final")]
    if not live["video"]:
        probs.append("there is no rendered preview (out.mp4) for the user to have approved")
    probs.extend(script_check(name, require_plan=True))
    return [x for x in probs if x]


def sync(name):
    """Record what the project is made of NOW: asset versions + hashes, script/plan/audio hashes; a new revision when plan, script or audio changed."""
    p = load_project(name)
    d = pdir(name)
    plan = read_json(d / "plan.json")
    h = current_hashes(name)
    recs = {r["id"]: r for r in build_index()}
    cast = sorted(set((plan.get("cast") or {}).values()))
    sets = sorted({b.get("set") for b in plan.get("beats", []) if b.get("set")})
    props = sorted({pr.get("prop") for b in plan.get("beats", []) for pr in b.get("props", []) if pr.get("prop")}
                   | {x.get("item") for b in plan.get("beats", []) for x in b.get("do", []) if x.get("do") == "hold" and x.get("item")})
    fx = sorted({e.get("kind") for b in plan.get("beats", []) for e in b.get("fx", []) if e.get("kind")})
    shots = sorted({s.get("type") for b in plan.get("beats", []) for s in b.get("shots", []) if s.get("type")})
    lights = sorted({b.get("lighting") for b in plan.get("beats", []) if b.get("lighting")})
    pinned = {}
    for key in [c for c in cast] + ["set:" + s for s in sets] + ["prop:" + x for x in props] + ["fx:" + x for x in fx] + \
               ["shot:" + x for x in shots] + ["light:" + x for x in lights]:
        r = recs.get(key)
        pinned[key] = dict(version=r.get("version") if r else None, sha256=r.get("sha256") if r else None, commercial=r["commercial"] if r else None) if r \
            else dict(missing=True)
    p["cast"], p["environments"], p["assets"] = cast, ["set:" + s for s in sets], pinned
    p["aspect"] = plan.get("aspect") or "9:16"                   # what the render will really use (make_video reads plan.json only)
    prov = read_json(d / "audio" / "voice_provenance.json")
    if prov:
        p["audio"] = dict(provider=prov.get("provider"), voice=prov.get("voice"), raw_sha256=prov.get("sha256"), vo_sha256=h["voice"],
                          rights_attestation=prov.get("rights_attestation"), script_sha256=prov.get("script_sha256"))
    else:
        p["audio"] = {}
    tm = read_json(d / "timings.json")
    if tm:
        p["audio"]["duration_s"] = tm.get("duration")
        p["audio"]["words"] = len(tm.get("words", []))
    prev = p["revisions"][-1] if p["revisions"] else {}
    keys = ("plan", "script", "voice", "music", "captions", "video")
    changed = [k for k in keys if prev.get(k) != h[k]]
    if changed or not p["revisions"]:
        p["revisions"].append(dict(n=len(p["revisions"]) + 1, ts=now(), changed=changed or ["initial"], **{k: h[k] for k in keys}))
    stale = []
    for scope, appr in list(p["approvals"].items()):
        if approval_problem(p, scope, h):
            appr["stale"] = True
            stale.append(scope)
        else:
            appr.pop("stale", None)
    warnings = []
    asked = p.get("aspect_requested")
    if asked and asked != p["aspect"]:
        warnings.append("the project was created as %s but plan.json says %s (the render follows plan.json): fix whichever is wrong" % (asked, p["aspect"]))
    save_project(name, p)
    missing = [k for k, v in pinned.items() if v.get("missing")]
    return dict(revision=p["revisions"][-1]["n"], changed=changed, stale_approvals=stale, missing_assets=missing, pinned=len(pinned), warnings=warnings)


def approve(name, scope, said):
    """Records the USER's approval. Code cannot know who typed the words: the skill rule is that `said` is a quote of the user's own
    message. What code CAN do: refuse empty or negative words, refuse approval of something that does not exist, and bind the approval
    to the exact files it was about."""
    if scope not in COVERS:
        sys.exit("scope must be look, audio or final")
    if not isinstance(said, str) or len(said.strip()) < 2:
        sys.exit("an approval is only ever the USER's own words: --user-said \"...\" (never write one for them)")
    why = approval_words_problem(said)
    if why:
        sys.exit("those words do not read as an approval (%r: %s). Ask the user again; record only a clear yes." % (said.strip(), why))
    d = pdir(name)
    need = {"look": d / "out.mp4", "audio": d / "audio" / "vo.wav", "final": d / "out.mp4"}[scope]
    if not need.is_file():
        sys.exit("there is nothing to approve yet: %s does not exist" % need.relative_to(d))
    sync(name)
    p = load_project(name)
    if scope == "final":
        early = [approval_problem(p, sc, current_hashes(name)) for sc in ("look", "audio")]
        if any(early):
            sys.exit("the final approval needs valid look and audio approvals first: %s" % "; ".join(x for x in early if x))
    p["approvals"][scope] = dict(user_said=said.strip(), ts=now(), revision=p["revisions"][-1]["n"], hashes=current_hashes(name))
    save_project(name, p)
    return "recorded the user's %s approval for revision %d" % (scope, p["revisions"][-1]["n"])


def valid_approval(p, scope, live=None):
    a = p["approvals"].get(scope)
    if not a or a.get("stale"):
        return False
    return live is None or approval_problem(p, scope, live) is None


def project_status(name):
    p = load_project(name)
    d = pdir(name)
    from bounce.core import joblock
    lock = joblock.describe(joblock.status(d / ".job.lock"))
    segs = sorted((d / "segs").glob("*/cache_key.json")) if (d / "segs").is_dir() else []
    return dict(id=p["id"], title=p["title"], state=p["state"], next=NEXT_ACTION.get(p["state"] if p["state"] != "blocked" else "blocked"),
                style=p["style"], aspect=p["aspect"], series=p.get("series"), cast=p["cast"], environments=p["environments"],
                revision=(p["revisions"][-1]["n"] if p["revisions"] else 0), segments_cached=len(segs),
                approvals={k: ("valid" if approval_problem(p, k, current_hashes(name)) is None else "STALE (changed since)") for k, v in p["approvals"].items()},
                blockers=[b for b in p["blockers"] if "cleared" not in b], lock=lock, usage=p["usage"], updated=p["updated"],
                budget=p.get("render", {}).get("authorized_budget"))


def list_projects():
    rows = []
    for d in sorted(CLIPS.iterdir()) if CLIPS.is_dir() else []:
        pj = d / "project.json"
        if pj.is_file():
            p = read_json(pj)
            rows.append((p.get("updated", ""), p.get("id"), p.get("state"), p.get("title")))
    return sorted(rows, reverse=True)


_BUILTIN_SFX = {"thud", "whoosh", "pop", "chime", "bell", "alarm", "tick", "rumble", "sparkle", "creak", "page",
                "crash", "boom", "hit", "zap", "ding", "click", "splat", "bounce"}


def _sfx_names(beat):
    names = set()
    for c in beat.get("sfx", []):
        if isinstance(c, (list, tuple)) and c:
            names.add(str(c[0]))
        elif isinstance(c, dict) and (c.get("sfx") or c.get("name")):
            names.add(str(c.get("sfx") or c.get("name")))
    for x in beat.get("do", []):
        if x.get("do") == "sfx" and (x.get("sfx") or x.get("name")):
            names.add(str(x.get("sfx") or x.get("name")))
    for sg in beat.get("signs", []):
        if sg.get("sfx"):
            names.add(str(sg["sfx"]))
    return names


def _plan_refs(plan):
    """Collect asset and capability ids referenced across all beats of a plan.json."""
    beats = plan.get("beats", [])
    cast = dict(plan.get("cast") or {})
    sets = sorted({b.get("set") for b in beats if b.get("set")})
    lights = [b.get("lighting") or "default" for b in beats]
    props = sorted({pr.get("prop") for b in beats for pr in b.get("props", []) if pr.get("prop")}
                   | {x.get("item") for b in beats for x in b.get("do", []) if x.get("item")})
    verbs = sorted({x.get("do") for b in beats for x in b.get("do", []) if x.get("do")})
    faces = sorted({x.get("face") for b in beats for x in b.get("do", []) if x.get("face")}
                   | {x.get("accent") for b in beats for x in b.get("do", []) if x.get("accent")})
    gazes = sorted({x.get("dir") or x.get("gaze") or x.get("to") for b in beats for x in b.get("do", [])
                    if x.get("do") == "gaze" and (x.get("dir") or x.get("gaze") or x.get("to"))})
    shots = sorted({s.get("type") for b in beats for s in b.get("shots", []) if s.get("type")})
    fx = sorted({e.get("kind") for b in beats for e in b.get("fx", []) if e.get("kind")})
    signs = sorted({sg.get("text") for b in beats for sg in b.get("signs", []) if sg.get("text")})
    sfx = sorted({s for b in beats for s in _sfx_names(b)})
    dialogue = sorted({x.get("who") for b in beats for x in b.get("do", []) if x.get("do") == "say" and x.get("who")})
    return dict(cast=cast, sets=sets, lights=lights, props=props, verbs=verbs, faces=faces,
                gazes=gazes, shots=shots, fx=fx, signs=signs, sfx=sfx, dialogue=dialogue)


def project_breakdown(name, save=False):
    """Build a structured production breakdown from project.json, plan.json, timings.json and the asset index."""
    d = pdir(name)
    p = load_project(name)
    plan = read_json(d / "plan.json")
    tm = read_json(d / "timings.json")
    recs = {r["id"]: r for r in build_index()}
    refs = _plan_refs(plan)
    beats = plan.get("beats", [])
    dur = tm.get("duration") or round(len(words(beat_text(plan))) / 2.6, 1)
    fmt = "short" if dur <= 75 else ("extended" if dur <= 180 else "long-form")
    chars = []
    for role, aid in sorted(refs["cast"].items()):
        r = recs.get(aid, {})
        chars.append(dict(role=role, id=aid, wardrobe=r.get("wardrobe", []), rig=r.get("rig"),
                          commercial=r.get("commercial", False)))
    rels = read_json(SERIES / p["series"] / "characters.json") if p.get("series") else {}
    continuity_states = [
        dict(beat=i, set=b.get("set"), lighting=b.get("lighting"),
             props=sorted({pr.get("prop") for pr in b.get("props", []) if pr.get("prop")}
                          | {x.get("item") for x in b.get("do", []) if x.get("do") == "hold" and x.get("item")}),
             signs=[sg.get("text") for sg in b.get("signs", []) if sg.get("text")],
             fx=[e.get("kind") for e in b.get("fx", []) if e.get("kind")])
        for i, b in enumerate(beats)
    ]
    check_ids = (list(refs["cast"].values()) + ["set:" + s for s in refs["sets"]] + ["prop:" + x for x in refs["props"]]
                 + ["fx:" + x for x in refs["fx"]] + ["shot:" + x for x in refs["shots"]]
                 + ["light:" + x for x in set(refs["lights"]) if x != "default"]
                 + ["sfx:" + x for x in refs["sfx"] if x not in _BUILTIN_SFX])
    missing = [k for k in check_ids if k not in recs]
    blocked = [k for k in check_ids if k in recs and recs[k].get("commercial") is not True]
    bd = dict(
        story_id=p["id"], title=p["title"], genre=p.get("genre", {}), duration_s=round(dur, 1),
        format=fmt, aspect=plan.get("aspect") or p.get("aspect", "9:16"), visual_style=p.get("style", "style_02"),
        characters=chars, character_relationships=rels, locations=refs["sets"],
        lighting_progression=refs["lights"], important_objects=refs["props"], actions=refs["verbs"],
        facial_expressions=refs["faces"], gazes=refs["gazes"], camera_requirements=refs["shots"],
        effects=refs["fx"], signs=refs["signs"],
        sound_requirements=dict(narration_words=len(words(beat_text(plan))), dialogue_actors=refs["dialogue"],
                                sfx=refs["sfx"], audio=p.get("audio", {}),
                                music=any((d / "audio").glob("music.*"))),
        continuity_states=continuity_states, missing_capabilities=missing, blocked_commercial=blocked,
    )
    if save:
        p["breakdown"] = bd
        save_project(name, p)
    return bd


def _asset_credits(p, d):
    """Collect required attribution lines for assets, fonts and sfx used by a clip."""
    from bounce.core import provenance
    man = provenance.Manifest()
    credits = []
    for cid in p.get("cast", []):
        if styles_registry().parse(cid):
            credits.append("%s: Original Studio Character (%s)" % (cid, Path(styles_registry().record_path(cid, "")).as_posix()))
    if "set:classroom" in p.get("environments", []):
        e = man.by_id.get("set-classroom-modern", {})
        if e:
            credits.append("set-classroom-modern: %s (%s)" % (e.get("license"), e.get("creator", "Oddtown Studio")))
    credits.append("Fonts: Fredoka & Montserrat (SIL Open Font License 1.1, assets/fonts/)")
    if (d / "sfx.json").is_file() or (d / "amb.json").is_file():
        credits.append("SFX/Ambience: Kenney (CC0 1.0) & BigSoundBank / Joseph Sardin (royalty-free, no raw resale; assets/sfx/LICENSES.md)")
    from bounce.core import credits as needed
    return needed.required(d) + credits


def _rel(path):
    try:
        return Path(path).resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return Path(path).as_posix()


def project_package(name, write=False):
    """Prepare a manual-only publishing package summary (never uploads, never invents approvals or metrics)."""
    d = pdir(name)
    p = load_project(name)
    plan = read_json(d / "plan.json")
    aspect = plan.get("aspect") or p.get("aspect", "9:16")
    out_mp4 = d / "out.mp4"
    prov = read_json(d / "out.provenance.json")
    blockers = list(final_gate(name, post_final=True))
    if not prov:
        blockers.append("no out.provenance.json yet (run `make_video.py final` or preview/post in commercial mode)")
    elif not prov.get("publishable_assets"):
        blockers.extend(prov.get("problems") or ["out.provenance.json says publishable_assets=false"])
    elif out_mp4.is_file() and prov.get("out_sha256") != sha(out_mp4):
        blockers.append("out.provenance.json does not match the current out.mp4 bytes (rerun final or commercial post)")
    thumbs_dir = ROOT / "bounce" / "out" / "thumbs"
    thumbs = sorted(_rel(x) for x in thumbs_dir.glob("*.png")) if thumbs_dir.is_dir() else []
    pkg = dict(
        id=p["id"], title=p["title"], aspect=aspect,
        format_guidance=("Vertical Short (9:16, <=60-75s, keep focal action inside mobile-safe centre)"
                         if aspect == "9:16" else "Landscape video (16:9, custom thumbnail + chapters recommended)"),
        ready_for_manual_publish=(not blockers and out_mp4.is_file()),
        blockers=blockers,
        files=dict(video=_rel(out_mp4) if out_mp4.is_file() else None,
                   subtitles=_rel(d / "subtitles.srt") if (d / "subtitles.srt").is_file() else None,
                   thumbnail_candidates=thumbs,
                   thumbnail_command="python bounce/tools/thumb.py render",
                   project_archive=_rel(d)),
        required_credits=_asset_credits(p, d),
        provenance_summary=prov or None,
        metadata_scaffold=dict(title_suggestions=[p["title"]],
                               description_notes=p.get("idea", {}).get("premise", ""),
                               tags=sorted(set([p.get("genre", {}).get("primary")] + list(p.get("genre", {}).get("flavours", []))) - {None, ""}),
                               manual_publish_only=True,
                               no_guarantees="No monetization, copyright-claim immunity, or view performance is guaranteed."),
    )
    if write:
        write_json(d / "publishing_package.json", pkg)
    return pkg


def cmd_project(a):
    c = a.action
    if c == "new":
        p = new_project(a.name, a.request or "", a.style, a.aspect, a.workflow, a.series, a.renderer)
        return out("created bounce/clips/%s/project.json (state %s)" % (a.name, p["state"]))
    if c == "list":
        rows = list_projects()
        return out("\n".join("%-20s %-26s %s  %s" % (r[1], r[2], r[0], r[3]) for r in rows) or "no projects yet")
    if c == "resume":
        name = a.name
        if not name:
            open_ = [r for r in list_projects() if r[2] != "delivery_ready"]
            if not open_:
                return out("nothing to resume: no unfinished project")
            name = open_[0][1]
        s = project_status(name)
        return out(s, True)
    if not a.name:
        sys.exit("give the project name")
    if c == "status":
        return out(project_status(a.name), a.json)
    if c == "breakdown":
        return out(project_breakdown(a.name, save=a.save), True)
    if c == "package":
        return out(project_package(a.name, write=a.save), True)
    if c == "state":
        p = set_state(a.name, a.value, a.note or "")
        return out("%s -> %s. Next: %s" % (a.name, p["state"], NEXT_ACTION.get(p["state"], "")))
    if c == "sync":
        return out(sync(a.name), True)
    if c == "approve":
        return out(approve(a.name, a.value, a.user_said))
    if c == "feedback":
        p = load_project(a.name)
        p["feedback"].append(dict(ts=now(), text=a.value, scope=a.scope, change=a.change, revision=(p["revisions"][-1]["n"] if p["revisions"] else 0)))
        p["usage"]["refinements"] += 1
        save_project(a.name, p)
        return out("recorded feedback #%d" % len(p["feedback"]))
    if c == "budget":
        if not a.user_said:
            sys.exit("a render budget is the user's decision: --user-said \"...\"")
        p = load_project(a.name)
        p["render"]["authorized_budget"] = dict(renderer="Blender 3.6 legacy EEVEE on Intel HD 4600", resolution=a.res, frames=a.frames,
                                                max_seconds_per_frame=a.max_s_per_frame, stop_conditions=["first driver reset or crash",
                                                "a frame slower than max_seconds_per_frame", "memory pressure"], user_said=a.user_said, ts=now())
        save_project(a.name, p)
        return out("budget recorded: %s, up to %s frames" % (a.res, a.frames))
    if c == "usage":
        p = load_project(a.name)
        u = p["usage"]
        if a.model and a.model not in u["models"]:
            u["models"].append(a.model)
        u["new_assets"] += a.new_assets or 0
        u["reused_assets"] += a.reused_assets or 0
        u["render_seconds"] = round(u["render_seconds"] + (a.render_s or 0), 1)
        u["cache_hits"] += a.cache_hits or 0
        u["regenerated_segments"] += a.regen or 0
        save_project(a.name, p)
        return out(u, True)
    sys.exit("unknown project action %r" % c)


# ------------------------------------------------------------------ scripts

def beat_text(plan):
    return norm_text(" ".join(b.get("text", "") for b in plan.get("beats", [])))


def active_script_file(d, p):
    """The script that counts: the latest recorded revision (asked for by the user), else the locked original."""
    versions = [v for v in p.get("script", {}).get("versions", []) if v.get("n", 0) > 0]
    return (d / ("script.v%d.txt" % versions[-1]["n"])) if versions else (d / "script.original.txt")


def script_check(name, require_plan=False):
    d = pdir(name)
    p = read_json(d / "project.json")
    problems = []
    script = norm_text((d / "script.txt").read_text(encoding="utf-8")) if (d / "script.txt").is_file() else None
    plan = read_json(d / "plan.json")
    if script is None:
        return ["no script.txt"]
    beats = plan.get("beats") or []
    if require_plan and not beats:
        problems.append("plan.json has no beats: the staged story cannot be compared with the script")
    if beats and beat_text(plan) != script:
        a, b = words(beat_text(plan)), words(script)
        i = next((k for k, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
        problems.append("plan.json beats do not spell script.txt: first difference at word %d (%r vs %r)" % (
            i, " ".join(a[max(0, i - 2):i + 3]), " ".join(b[max(0, i - 2):i + 3])))
    locked = bool(p.get("script", {}).get("locked"))
    orig = d / "script.original.txt"
    if locked and not orig.is_file():
        problems.append("the script was locked but script.original.txt is gone: restore it (the lock is meaningless without it)")
    elif locked:
        if p["script"].get("original_sha256") and sha(orig) != p["script"]["original_sha256"]:
            problems.append("script.original.txt was changed after it was locked")
        active = active_script_file(d, p)
        if not active.is_file():
            problems.append("the recorded script revision %s is missing" % active.name)
        elif norm_text(active.read_text(encoding="utf-8")) != script:
            problems.append("script.txt differs from the locked script (%s): the user did not ask for edits? Restore it, or record their "
                            "request with `script lock --revise`" % active.name)
    tm = read_json(d / "timings.json")
    if tm and [w for w in tm.get("words", [])] != words(script):
        problems.append("timings.json was made for a different script: run `make_video.py voice` again")
    prov = read_json(d / "audio" / "voice_provenance.json")
    if prov.get("script_sha256") and prov["script_sha256"] != hashlib.sha256(script.encode("utf-8")).hexdigest():
        problems.append("the narration was made for an earlier version of the script")
    return problems


def script_lock(name, revise_note=None):
    d = pdir(name)
    text = (d / "script.txt").read_text(encoding="utf-8")
    orig = d / "script.original.txt"
    p = load_project(name)
    if p.get("script", {}).get("locked") and not orig.is_file():
        sys.exit("cannot lock: script was previously locked and script.original.txt is missing (restore it rather than overwriting)")
    if orig.is_file():
        active = active_script_file(d, p)
        if not active.is_file():
            sys.exit("cannot lock: recorded script revision %s is missing" % active.name)
        if norm_text(active.read_text(encoding="utf-8")) != norm_text(text):
            if not revise_note:
                sys.exit("script.txt differs from the locked script. Keep it only if the USER asked for changes: --revise \"what they asked\"")
            n = max([v.get("n", 0) for v in p["script"]["versions"]] + [0]) + 1
            (d / ("script.v%d.txt" % n)).write_text(text, encoding="utf-8")
            p["script"]["versions"].append(dict(n=n, ts=now(), note=revise_note, sha256=sha(d / ("script.v%d.txt" % n))))
    else:
        orig.write_text(text, encoding="utf-8")
        p["script"]["versions"].append(dict(n=0, ts=now(), note="original", sha256=sha(orig)))
    p["script"]["original_sha256"] = sha(orig)
    p["script"]["locked"] = True
    save_project(name, p)
    return "script locked (%d words)" % len(words(text))


def cmd_bible(a):
    """The novelist's story bible (tools/story_bible.py; flow in production/workflows/story_bible.md)."""
    sys.path.insert(0, str(ROOT / "tools"))
    import story_bible
    d = pdir(a.name)
    if a.action == "check":
        brand_new = not (d / "project.json").exists() and not (d / "script.txt").exists()      # an AI draft: its bible comes before `new`
        probs = story_bible.check(d, strict=story_bible.required(d) or brand_new)
        out("bible ok: complete and consistent (a person still judges whether it is good)" if not probs
            else "\n".join("PROBLEM: " + x for x in probs))
        if probs:
            sys.exit(1)
    elif a.action == "needs":
        try:
            out(story_bible.needs(d))
        except ValueError as e:
            sys.exit(str(e))
    elif a.action in ("plan", "todo"):
        import bible_plan
        try:
            if a.action == "todo":
                return out(bible_plan.todo(d))
            pairs = {}
            for flag, given in (("--cast", a.cast), ("--set", a.set)):
                pairs[flag] = {}
                for x in given or []:
                    k, eq, v = x.partition("=")
                    if not (k and eq and v):
                        raise ValueError("write it as %s id=name, not %r" % (flag, x))
                    pairs[flag][k] = v
            out(bible_plan.write(d, pairs["--cast"], pairs["--set"], a.replace))
        except ValueError as e:
            sys.exit(str(e))
    else:
        probs, build = story_bible.covered(d, {r["id"] for r in build_index()}, NEGATIVE)
        lines = ["PROBLEM: " + x for x in probs] + ["TO BUILD: " + x for x in build]
        out("\n".join(lines) if lines else "covered: every element of the bible is matched to something real or signed off")
        if probs:
            sys.exit(1)


# ------------------------------------------------------------------ memory stores

def store(name):
    return MEMORY / (name + ".json")


def cmd_ideas(a):
    s = read_json(store("ideas"), {"ideas": []})
    s.setdefault("ideas", [])
    if a.action == "add":
        key = re.sub(r"\W+", " ", a.text.lower()).strip()
        for i in s["ideas"]:
            if i["key"] == key:
                return out("already recorded (%s): do not pitch it again" % i["status"])
        s["ideas"].append(dict(key=key, text=a.text, status=a.status, genres=a.genres, ts=now(), sources=a.source or [], note=a.note))
        _write_locked_json(MEMORY, ".memory.lock", store("ideas"), s, "oddtown.py ideas add")
        return out("recorded (%s)" % a.status)
    if a.action == "seen":
        words_q = set(re.findall(r"\w+", a.text.lower()))
        hits = []
        for i in s["ideas"]:
            w = set(re.findall(r"\w+", i["key"]))
            if words_q and len(words_q & w) / max(1, len(words_q | w)) >= 0.5:
                hits.append(i)
        return out("\n".join("SIMILAR (%s): %s" % (i["status"], i["text"]) for i in hits) or "not seen before")
    rows = [i for i in s["ideas"] if not a.status or i["status"] == a.status]
    out("\n".join("%-9s %s" % (i["status"], i["text"][:110]) for i in rows) or "no ideas recorded")


def cmd_lessons(a):
    s = read_json(store("lessons"), {"lessons": []})
    s.setdefault("lessons", [])
    if a.action == "add":
        if a.kind not in ("verified-fact", "user-preference", "hypothesis", "experimental", "deprecated"):
            sys.exit("kind must be verified-fact, user-preference, hypothesis, experimental or deprecated")
        if a.kind == "user-preference" and not a.evidence:
            sys.exit("a user preference needs the user's own words as --evidence")
        s["lessons"].append(dict(id=len(s["lessons"]) + 1, kind=a.kind, text=a.text, scope=a.scope, evidence=a.evidence, ts=now()))
        _write_locked_json(MEMORY, ".memory.lock", store("lessons"), s, "oddtown.py lessons add")
        return out("lesson #%d recorded as %s" % (len(s["lessons"]), a.kind))
    rows = [x for x in s["lessons"] if (not a.kind or x["kind"] == a.kind) and (not a.scope or a.scope in x["scope"])]
    out("\n".join("#%d [%s | %s] %s" % (x["id"], x["kind"], x["scope"], x["text"]) for x in rows) or "no lessons")


def cmd_performance(a):
    s = read_json(store("performance"), {"videos": []})
    s.setdefault("videos", [])
    if a.action == "add":
        rec = dict(ts=now(), published_id=a.video_id, style=a.style, genre=a.genre, hook_type=a.hook, duration_s=a.duration, title=a.title,
                   thumbnail=a.thumbnail, published=a.published, views=a.views, avg_view_duration_s=a.avd, retention=a.retention,
                   swiped_away_pct=a.swiped, subs_gained=a.subs, comments=a.comments, notes=a.notes, source="manual entry")
        s["videos"].append({k: v for k, v in rec.items() if v is not None})
        _write_locked_json(MEMORY, ".memory.lock", store("performance"), s, "oddtown.py performance add")
        return out("recorded %d video(s). %s" % (len(s["videos"]), "Too few results to draw creative conclusions yet." if len(s["videos"]) < 10 else ""))
    out("\n".join("%s | %s | %s | views %s | avg %s s" % (v.get("published_id"), v.get("style"), v.get("genre"), v.get("views"),
                                                       v.get("avg_view_duration_s")) for v in s["videos"]) or "no results recorded (enter them by hand; nothing is invented)")


def series_check(series_id, clip_name):
    """Validate a clip's plan.json against series/<id>/ characters, world rules and cross-beat state survival."""
    _safe_id(series_id, "series")
    sd = SERIES / series_id
    if not sd.is_dir():
        sys.exit("no series %r in series/" % series_id)
    cd = pdir(clip_name)
    plan = read_json(cd / "plan.json")
    p = read_json(cd / "project.json")
    chars = read_json(sd / "characters.json")
    rules = read_json(sd / "world-rules.json")
    cont = read_json(sd / "continuity.json")
    problems, warnings = [], []
    if p.get("series") and p["series"] != series_id:
        problems.append("project %s belongs to series %r, not %r" % (clip_name, p["series"], series_id))
    for role, aid in (plan.get("cast") or {}).items():
        if aid not in chars:
            problems.append("actor %r (%s) is not registered in series/%s/characters.json" % (aid, role, series_id))
    beats = plan.get("beats", [])
    prev_props, prev_signs = set(), set()
    for i, b in enumerate(beats):
        text = b.get("text", "").lower()
        cur_props = {pr.get("prop") for pr in b.get("props", []) if pr.get("prop")} | {
            x.get("item") for x in b.get("do", []) if x.get("item")}
        cur_signs = {sg.get("text") for sg in b.get("signs", []) if sg.get("text")}
        for pr in sorted(prev_props - cur_props):
            if pr.replace("_", " ") in text:
                warnings.append("beat %d mentions %r from previous beat without re-specifying it (fresh Blender scene)" % (i, pr))
        for sg in sorted(prev_signs - cur_signs):
            if sg.lower() in text:
                warnings.append("beat %d mentions sign %r from previous beat without re-specifying it" % (i, sg))
        for e in b.get("fx", []):
            if e.get("kind") == "clock" and not any(k in e for k in ("at", "time", "from", "to", "hour")):
                warnings.append("beat %d clock fx lacks explicit time parameters" % i)
        prev_props, prev_signs = cur_props, cur_signs
    return dict(series=series_id, clip=clip_name, ok=not problems, problems=problems, warnings=warnings,
                rules_count=len(rules.get("rules", [])) if isinstance(rules, dict) else 0,
                episodes_recorded=len(cont.get("episodes", [])))


def series_record(series_id, clip_name, note=None):
    """Idempotently record a clip into series/<id>/continuity.json from its project.json and plan.json."""
    from bounce.core import joblock
    _safe_id(series_id, "series")
    sd = SERIES / series_id
    if not sd.is_dir():
        sys.exit("no series %r in series/" % series_id)
    cd = pdir(clip_name)
    p = load_project(clip_name)
    if p.get("series") and p["series"] != series_id:
        sys.exit("project %s belongs to series %r, not %r" % (clip_name, p["series"], series_id))
    plan = read_json(cd / "plan.json")
    with joblock.JobLock(sd / ".series.lock", "oddtown.py series record %s %s" % (series_id, clip_name)):
        cont = read_json(sd / "continuity.json", {"episodes": [], "open_threads": [], "object_states": {}})
        eps = cont.setdefault("episodes", [])
        props = sorted({pr.get("prop") for b in plan.get("beats", []) for pr in b.get("props", []) if pr.get("prop")}
                       | {x.get("item") for b in plan.get("beats", []) for x in b.get("do", []) if x.get("item")})
        entry = dict(id=p["id"], title=p["title"], state=p["state"], premise=p.get("idea", {}).get("premise", ""),
                     cast=sorted((plan.get("cast") or {}).values()),
                     sets=sorted({b.get("set") for b in plan.get("beats", []) if b.get("set")}),
                     props=props, note=note or p.get("request", ""), updated=now())
        idx = next((i for i, e in enumerate(eps) if e.get("id") == p["id"]), None)
        if idx is None:
            eps.append(entry)
        else:
            eps[idx] = entry
        write_json(sd / "continuity.json", cont)
    return entry


def cmd_series(a):
    _safe_id(a.series, "series")
    d = SERIES / a.series
    if not d.is_dir():
        sys.exit("no series %r in series/: %s" % (a.series, ", ".join(x.name for x in SERIES.iterdir() if x.is_dir())))
    if a.action == "show":
        bible = (d / "series-bible.md").read_text(encoding="utf-8") if (d / "series-bible.md").is_file() else ""
        chars = read_json(d / "characters.json")
        rules = read_json(d / "world-rules.json")
        return out(dict(id=a.series, bible_head=bible[:1200], characters=chars if len(json.dumps(chars)) < 2500 else list(chars)[:20],
                        world_rules=rules if len(json.dumps(rules)) < 2500 else list(rules)[:20]), True)
    if a.action == "check":
        if not a.clip:
            sys.exit("give the clip name: series check <series> <clip>")
        res = series_check(a.series, a.clip)
        out(res, True)
        if not res["ok"]:
            sys.exit(1)
        return
    if a.action == "record":
        if not a.clip:
            sys.exit("give the clip name: series record <series> <clip>")
        return out(series_record(a.series, a.clip, a.note), True)
    out(read_json(d / "continuity.json"), True)


# ------------------------------------------------------------------ cost estimate

# Seconds per frame measured on the computer this was built on (i7-4790, Intel HD 4600, Blender 3.6, December 2026: 9,000 preview
# frames from 12 videos, 2,800 full-size frames from 2 videos). Used only until this computer has drawn enough to measure itself.
FALLBACK_RATES = {(540, 960): (1.8, 4.2), (1080, 1920): (8.2, 11.8)}


def measured_rate(res):
    """(low, high, videos) seconds per frame at this resolution, from the videos already drawn here; None if too few.
    Each finished segment leaves render_record.json, so the time between two of them is the time the second one took."""
    want = sorted(int(x) for x in res.split("x"))
    per_clip = []
    for clip in sorted(CLIPS.iterdir()) if CLIPS.is_dir() else []:
        done = []
        for rec in (clip / "segs").glob("*/render_record.json"):
            r = read_json(rec)
            fr, size = r.get("frames") or [], r.get("resolution") or []
            if len(fr) == 2 and len(size) == 2:
                done.append((rec.stat().st_mtime, fr[1] - fr[0] + 1, sorted(size)))
        done.sort()
        rates = sorted((t1 - t0) / n for (t0, _, _), (t1, n, size) in zip(done, done[1:])
                       if size == want and n >= 24 and 0.8 < (t1 - t0) / n < 120)
        if rates:
            per_clip.append(rates[len(rates) // 2])
    if not per_clip:
        return None
    per_clip.sort()
    n = len(per_clip)
    if n < 4:
        return per_clip[0] * 0.85, per_clip[-1] * 1.2, n
    return per_clip[n // 4], per_clip[(3 * n) // 4], n


def _duration_text(minutes):
    return "%d min" % round(minutes) if minutes < 90 else "%.1f hours" % (minutes / 60)


def estimate(name, res=None):
    d = pdir(name)
    tm = read_json(d / "timings.json")
    plan = read_json(d / "plan.json")
    dur = tm.get("duration") or len(words(beat_text(plan))) / 2.6
    frames = int(round(dur * 24))
    segs = len(plan.get("beats", []))
    cached = sum(1 for s in (d / "segs").glob("*/cache_key.json")) if (d / "segs").is_dir() else 0
    p = read_json(d / "project.json")
    res = res or ("960x540" if plan.get("aspect") == "16:9" else "540x960")
    size = tuple(sorted(int(x) for x in res.split("x")))
    found = measured_rate(res)
    if found:
        lo_s, hi_s = found[0], found[1]
        basis = "Based on %d video(s) already drawn at this size on this computer" % found[2]
    elif size in FALLBACK_RATES:
        lo_s, hi_s = FALLBACK_RATES[size]
        basis = "This computer has not drawn this size yet, so this is from the computer the engine was built on and may be far off"
    else:
        scale = max(1.0, (size[0] * size[1] / (540 * 960)) ** 0.7)
        lo_s, hi_s = FALLBACK_RATES[(540, 960)][0], FALLBACK_RATES[(540, 960)][1] * scale
        basis = "Nobody has timed this size, so this is a rough guess"
    lo, hi = frames * lo_s / 60, frames * hi_s / 60
    text = "%.0f s of video = %d frames in %d segments (%d already cached). At %s: about %s to %s (%.1f-%.1f s a frame). %s." % (
        dur, frames, segs, cached, res, _duration_text(lo), _duration_text(hi), lo_s, hi_s, basis)
    if size[1] >= 1920:
        text += " Full size is unqualified until the user asks for it: it needs --authorize-1080p."
    else:
        text += " Full size (1080p) is unqualified until the user asks for it, and takes several times longer: run estimate with --res 1080x1920."
    return dict(seconds=round(dur, 1), frames=frames, segments=segs, segments_cached=cached, resolution=res,
                seconds_per_frame=[round(lo_s, 1), round(hi_s, 1)], minutes_low=round(lo), minutes_high=round(hi), authorization_text=text,
                budget=p.get("render", {}).get("authorized_budget"))


# ------------------------------------------------------------------ styles

def cmd_styles(a):
    files = sorted(STYLES_DIR.glob("*.json")) if STYLES_DIR.is_dir() else []
    if not files:
        sys.exit("production/styles/ is missing")
    if a.style:
        f = STYLES_DIR / (a.style + ".json")
        return out(read_json(f) or "no such style", True) if f.exists() else sys.exit("styles: " + ", ".join(x.stem for x in files))
    rows = []
    for f in files:
        s = read_json(f)
        rows.append("%-10s %-30s %-16s %s" % (s["id"], s["name"], s["implementation_status"], s.get("launch_priority", "")))
    out("\n".join(rows))


# ------------------------------------------------------------------ CLI

def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")      # the instructions contain arrows; old consoles choke
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("route"); s.add_argument("text", nargs="+"); s.add_argument("--json", action="store_true")
    s = sub.add_parser("assets")
    s.add_argument("--q", default=""); s.add_argument("--category"); s.add_argument("--style"); s.add_argument("--tag"); s.add_argument("--id")
    s.add_argument("--commercial", action="store_true"); s.add_argument("--limit", type=int, default=30); s.add_argument("--json", action="store_true")
    s = sub.add_parser("styles"); s.add_argument("style", nargs="?")
    s = sub.add_parser("menu"); s.add_argument("choice", nargs="*")
    s = sub.add_parser("prefs"); s.add_argument("action", nargs="?"); s.add_argument("args", nargs="*")
    s = sub.add_parser("project"); s.add_argument("action"); s.add_argument("name", nargs="?"); s.add_argument("value", nargs="?")
    s.add_argument("--request"); s.add_argument("--style", default="style_02"); s.add_argument("--aspect", default="9:16")
    s.add_argument("--renderer", choices=RENDERERS, help="project new: the renderer this video is for (Blender when left out)")
    s.add_argument("--workflow", default="video"); s.add_argument("--series"); s.add_argument("--note"); s.add_argument("--user-said")
    s.add_argument("--scope"); s.add_argument("--change"); s.add_argument("--res"); s.add_argument("--frames", type=int)
    s.add_argument("--max-s-per-frame", type=float, default=60.0); s.add_argument("--model"); s.add_argument("--new-assets", type=int)
    s.add_argument("--reused-assets", type=int); s.add_argument("--render-s", type=float); s.add_argument("--cache-hits", type=int)
    s.add_argument("--regen", type=int); s.add_argument("--save", action="store_true"); s.add_argument("--json", action="store_true")
    s = sub.add_parser("script"); s.add_argument("action", choices=["check", "lock"]); s.add_argument("name"); s.add_argument("--revise")
    s.add_argument("--require-plan", action="store_true", help="check: also fail when plan.json has no beats (use before voice/preview/final)")
    s = sub.add_parser("ideas"); s.add_argument("action", choices=["add", "list", "seen"]); s.add_argument("text", nargs="?", default="")
    s.add_argument("--status", default=None); s.add_argument("--genres", nargs="*", default=[]); s.add_argument("--source", nargs="*"); s.add_argument("--note")
    s = sub.add_parser("lessons"); s.add_argument("action", choices=["add", "list"]); s.add_argument("text", nargs="?", default="")
    s.add_argument("--kind"); s.add_argument("--scope", default="project"); s.add_argument("--evidence")
    s = sub.add_parser("performance"); s.add_argument("action", choices=["add", "list"])
    for f in ("video-id", "style", "genre", "hook", "title", "thumbnail", "published", "retention", "comments", "notes"):
        s.add_argument("--" + f)
    for f, t in (("duration", float), ("views", int), ("avd", float), ("swiped", float), ("subs", int)):
        s.add_argument("--" + f, type=t)
    s = sub.add_parser("series"); s.add_argument("action", choices=["show", "continuity", "check", "record"]); s.add_argument("series"); s.add_argument("clip", nargs="?"); s.add_argument("--note")
    s = sub.add_parser("estimate"); s.add_argument("name"); s.add_argument("--res")
    s = sub.add_parser("docs"); s.add_argument("file"); s.add_argument("--section"); s.add_argument("--list", action="store_true")
    s = sub.add_parser("bible"); s.add_argument("action", choices=["check", "needs", "covered", "plan", "todo"]); s.add_argument("name")
    s.add_argument("--cast", action="append"); s.add_argument("--set", action="append"); s.add_argument("--replace", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "route":
        r = route(" ".join(a.text))
        if not a.json:                       # one line, read every request; the cards already name their manuals
            r.pop("on_demand", None)
        return print(json.dumps(r, indent=1 if a.json else None, ensure_ascii=False))
    if a.cmd == "assets":
        res = search(build_index(), a.q, a.category, a.style, a.tag, a.id, a.commercial, a.limit)
        return out(res, True) if a.json else out("\n".join(fmt_asset(r) for r in res) or "nothing found: this may need to be built (production/workflows/missing_assets.md)")
    if a.cmd == "styles":
        return cmd_styles(a)
    if a.cmd == "menu":
        return out(menu(" ".join(a.choice)))
    if a.cmd == "prefs":
        return cmd_prefs(a)
    if a.cmd == "project":
        return cmd_project(a)
    if a.cmd == "script":
        if a.action == "check":
            probs = script_check(a.name, a.require_plan)
            text = "script ok: the words are exactly the script" if not probs else "\n".join("PROBLEM: " + x for x in probs)
            out(text)
            if probs:
                sys.exit(1)
            return
        return out(script_lock(a.name, a.revise))
    if a.cmd == "ideas":
        a.status = a.status or ("pitched" if a.action == "add" else None)
        return cmd_ideas(a)
    if a.cmd == "lessons":
        return cmd_lessons(a)
    if a.cmd == "performance":
        return cmd_performance(a)
    if a.cmd == "series":
        return cmd_series(a)
    if a.cmd == "estimate":
        return out(estimate(a.name, a.res), True)
    if a.cmd == "bible":
        return cmd_bible(a)
    if a.cmd == "docs":
        sys.path.insert(0, str(ROOT / "tools"))
        import doc_sections
        try:
            return out(doc_sections.section(a.file, a.section) if a.section else doc_sections.listing(a.file))
        except ValueError as e:
            sys.exit(str(e))


if __name__ == "__main__":
    main()
