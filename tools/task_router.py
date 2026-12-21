"""Task routing for progressive disclosure: which instruction files an AI agent needs for one request (no AI, no packages).

`python tools/oddtown.py route "<words>"` calls `enrich()` after the workflow match. It adds:

    task          one of TASKS (or None: ask one short question)
    genres        genre ids named in the request (romance, fantasy, ...); nothing is guessed
    duration_s    seconds named in the request, or None
    format        the length format (production/formats/lengths.json); `format_source` says whether it was named or the owner's default
    aspect        "9:16" / "16:9"; `aspect_source` says named, from the format, or unknown
    renderer      "blender" / "threejs"; `renderer_source` says named or the default (Blender is the only renderer implemented today)
    read          the instruction files to read now: production/RULES.md plus the task's cards (small, measured in docs.json)
    then          cards a routine run reaches at a later step (voice, staging, preview, QA): read each when its step comes
    story         genre and story files for the story stage (task-specific knowledge)
    on_demand     manuals to open only when a card or a `check` message points to them (never read whole up front)
    gates         rule ids from production/RULES.md that apply to this task
    mode          "cinematic" when the request carries a director prompt or asks for cinematic production (adds the
                  cinematic card and R15), else "standard"
    missing       consequential decisions the user has not made (ask; never guess)

Explicitly stated genre, duration, aspect, visual style and renderer are recognised; a style is never picked for the user unless they
leave it to us (the existing `auto_style`).
"""
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CARDS = "production/cards/"
RULES = "production/RULES.md"

TASKS = {   # task -> (cards, rule ids). Cards are read in order after RULES.md.
    "ideas":          (["ideas.md"], ["R11", "R13"]),
    "script":         (["script.md"], ["R4", "R5", "R11", "R12", "R13"]),
    "script_review":  (["script.md"], ["R4", "R13"]),
    "production":     (["production.md"], ["R1", "R2", "R4", "R5", "R6", "R7", "R8", "R9", "R12", "R13"]),
    "character":      (["character.md"], ["R1", "R2", "R6", "R7", "R10", "R11"]),
    "environment":    (["environment.md"], ["R2", "R6", "R7", "R10"]),
    "animation":      (["animation.md"], ["R5", "R6"]),
    "camera":         (["camera.md"], ["R5", "R6", "R10"]),
    "audio":          (["audio.md"], ["R1", "R2", "R7", "R12", "R13"]),
    "render":         ([], ["R2", "R8", "R9"]),            # the renderer card is added below
    "preview":        (["preview.md"], ["R1", "R4", "R5", "R8", "R13"]),
    "qa":             (["qa.md"], ["R1", "R7", "R11", "R13"]),
    "engine":         (["engine.md"], ["R1", "R3", "R6", "R7", "R8", "R9"]),
    "final":          (["qa.md"], ["R1", "R2", "R7", "R8", "R13"]),
    "continue":       (["production.md"], ["R1", "R4", "R5", "R6", "R8"]),
}
THEN = {   # cards a routine run reaches at later steps (read when the step comes; counted as mandatory in the benchmark)
    "production": ["animation.md", "audio.md", "preview.md", "qa.md"],
    "continue": ["preview.md", "qa.md"],
}
SHORT_FORMATS = {"micro_short", "standard_short", "extended_short"}
RENDER_CARD = {"blender": "render_blender.md", "threejs": "render_threejs.md"}
RENDER_TASKS = {"production", "render", "preview", "final"}       # tasks that always render (a renderer card is added)
WORKFLOW_FILES = {   # existing short workflow files kept as the card for these jobs
    "refine": "production/workflows/refine.md", "replace_music": "production/workflows/refine.md",
    "change_wardrobe": "production/workflows/refine.md", "final": "production/workflows/final_publish.md",
    "thumbnail_title": "production/workflows/final_publish.md", "resume": "production/workflows/landscape_longform_series.md",
    "series_continue": "production/workflows/landscape_longform_series.md",
}
WORKFLOW_TASK = {
    "ideas": "ideas", "script": "script", "improve_script": "script", "own_script": "script", "review_script": "script_review",
    "video": "production", "surprise": "production", "own_audio": "audio", "character": "character", "environment": "environment",
    "preview": "preview", "refine": "preview", "replace_music": "audio", "change_wardrobe": "character", "final": "final",
    "thumbnail_title": "qa", "dub": "audio", "resume": "continue", "series_continue": "continue",
    "engine": "engine", "render": "render", "audio": "audio", "camera": "camera", "animation": "animation", "qa": "qa",
}
NEW_STORY = {"production"}      # a new video starts from a story: the script card and genre files ride along

# Secondary intents: only used to name a task when the workflow match found none, or to add a specialist card.
INTENTS = [   # (task, regex) first match wins for the primary task
    ("engine", r"\b(?:diagnos\w*|debug\w*|bugs?|crash\w*|errors?|tracebacks?|broken|failing|fails?|refactor\w*|unit tests?|"
               r"test suite|engine (?:code|maintenance))\b"),
    ("render", r"\brender(?:s|ing|er)?\b|\bblender\b|\bthree\.?js\b"),
    ("audio", r"\b(?:voice|narration|narrator|tts|music|soundtrack|sound effects?|sfx|audio|elevenlabs|fish audio|ai studio)\b"),
    ("camera", r"\b(?:camera|framing|close-?ups?|lens|shot list|angles?)\b"),
    ("animation", r"\b(?:animat\w*|acting|performance|poses?|gestures?|walk cycle|movement)\b"),
    ("qa", r"\b(?:quality (?:control|check)|qa)\b"),
]

GENRES = [   # (genre id, regex, genre files). "romantic fantasy" names both.
    ("romance", r"\bromance\b|\bromantic\b|\blove story\b|\bcrush\b", ["character_comedy_drama_romance.md"]),
    ("fantasy", r"\bfantasy\b|\bmagic(?:al)?\b|\bfairy ?tale\b", ["speculative_worlds.md"]),
    ("science_fiction", r"\bsci-?fi\b|\bscience fiction\b", ["speculative_worlds.md"]),
    ("comedy", r"\bcomedy\b|\bfunny\b", ["character_comedy_drama_romance.md"]),
    ("drama", r"\bdrama\b|\bslice of life\b", ["character_comedy_drama_romance.md"]),
    ("mystery_horror", r"\bmystery\b|\bhorror\b|\bthriller\b|\bsuspense\b|\bsupernatural\b", ["suspense_mystery_thriller_horror.md"]),
    ("action", r"\baction\b|\badventure\b|\bsurvival\b|\brevenge\b|\bbetrayal\b", ["conflict_action_survival.md"]),
    ("time", r"\bregression\b|\btime loop\b|\btime travel\b|\bisekai\b|\breincarnat\w*\b|\bsecond chance\b",
     ["time_and_second_chance.md"]),
    ("progression", r"\blitrpg\b|\bsystem\b.*\blevels?\b|\bprogression\b|\bsuperpowers?\b", ["systems_and_progression.md"]),
]
SETTING_WORDS = {"modern": r"\bmodern\b|\bcontemporary\b|\btoday\b", "historical": r"\bhistorical\b|\bperiod\b"}

_NUM = r"(\d+(?:\.\d+)?)"
DURATION = re.compile(_NUM + r"\s*(?:-\s*|\s)?(s|secs?|seconds?|m|mins?|minutes?)\b")
ASPECTS = [("9:16", r"\b9\s*[:x/]\s*16\b|\bvertical\b|\bportrait\b"), ("16:9", r"\b16\s*[:x/]\s*9\b|\blandscape\b|\bhorizontal\b|\bwidescreen\b")]
OTHER_ASPECT = re.compile(r"\b(\d{1,2})\s*:\s*(\d{1,2})\b|\b(square)\b")
SUPPORTED_ASPECTS = ("9:16", "16:9")              # bounce/camera/aspect.py
RENDERERS = [("threejs", r"three\.?js\b|\bthree js\b|\bwebgl\b"), ("blender", r"\bblender\b")]
_NOT = r"\b(?:not|no|without|except|avoid|never|instead of|rather than|other than|skip)\b(?:\s+(?:using|use|with|in|the|a))?\s+"
FORMAT_NAMES = [("micro_short", r"\bmicro[- ]?shorts?\b"), ("standard_short", r"\bstandard[- ]?shorts?\b"),
                ("extended_short", r"\bextended[- ]?shorts?\b"), ("long_form", r"\blong[- ]?form\b"),
                ("town_classic", r"\b(?:town[- ]classic|classic town)\b")]
NO_RENDER = re.compile(r"\bwithout (?:making|generating|rendering|creating|producing|drawing|voicing) (?:a |the |any )?(?:videos?|shorts?|renders?|voice)\b"
                       r"|\b(?:do not|don'?t|no need to|no|never)\s+(?:\w+\s+){0,2}?(?:render\w*|videos?|voice\w*|preview\w*)\b"
                       r"|\b(?:only|just)\b.{0,20}\bscript\b|\bscript[- ]only\b")
SCRIPT_ONLY = re.compile(r"\b(?:only|just)\b.{0,20}\bscripts?\b|\bscripts?[- ]only\b")


def renderer_choice(text):
    """-> (renderer or None, source, problem or None). A named renderer wins; an excluded one is never chosen; naming both
    without choosing, or excluding both, is a decision for the user (never guessed)."""
    named, excluded = [], []
    for rid, rx in RENDERERS:
        if re.search(_NOT + r"(?:\w+\s+){0,1}(?:" + rx + r")", text):
            excluded.append(rid)
        elif re.search(rx, text):
            named.append(rid)
    named = [r for r in named if r not in excluded]
    if len(named) == 1:
        return named[0], "named", None
    if len(named) > 1:
        return None, "ambiguous", "renderer: the request names both Blender and Three.js; ask which one renders this video"
    if excluded:
        rest = [rid for rid, _ in RENDERERS if rid not in excluded]
        if len(rest) == 1:
            return rest[0], "the other renderer was excluded", None
        return None, "excluded", "renderer: both renderers were excluded; ask what they want"
    return None, None, None
# cinematic director mode (production/cards/cinematic.md): a director prompt, or cinematic production asked for by name
DIRECTOR = re.compile(r"\bdirector'?s?(?: cinematic)? (?:prompt|notes|brief|treatment|instructions)\b"
                      r"|\bcinematic (?:production|mode|director|preview|short|video|episode|film|scene|version)\b"
                      r"|\bshot[- ]by[- ]shot\b")
SHOT_HEADINGS = re.compile(r"(?im)^\s*(?:#+\s*)?(?:shot|scene)\s*#?\s*\d+\b")
CINEMATIC_TASKS = {"production", "preview", "continue", "animation", "camera"}


def cinematic(text):
    """A director prompt named, cinematic production asked for, or a pasted prompt with three or more shot headings."""
    return bool(DIRECTOR.search(text.lower())) or len(SHOT_HEADINGS.findall(text)) >= 3


REVIEW_SCRIPT = re.compile(r"\b(?:review|critique|assess|evaluate|check|read over|feedback on)\b.{0,40}\b(?:script|story|bible|narration)\b")


def _lengths():
    with open(ROOT / "production" / "formats" / "lengths.json", encoding="utf8") as f:
        return json.load(f)


def duration(text):
    """Seconds named in the request ("50-second", "2 minutes", "55 s"), or None. Ranges ("40-60 s") give None (not one target)."""
    if re.search(_NUM + r"\s*(?:-|to)\s*" + _NUM + r"\s*(?:s|secs?|seconds?|m|mins?|minutes?)\b", text):
        return None
    m = DURATION.search(text)
    if not m:
        return None
    n = float(m.group(1))
    if not math.isfinite(n) or n <= 0:
        return None
    return n * 60 if m.group(2).startswith("m") else n


def format_for(seconds):
    """-> (format name, source). A named duration picks the narrowest named format that holds it; outside all of them: custom."""
    data = _lengths()
    if seconds is None:
        return data["default"], "owner default (production/formats/lengths.json)"
    fits = [(f["max_s"] - f["min_s"], name) for name, f in data["formats"].items()
            if f["min_s"] <= seconds <= f["max_s"] and "legacy" not in f.get("label", "").lower()]
    if fits:
        if any(name == data["default"] for _, name in fits):
            return data["default"], "named duration"
        return sorted(fits)[0][1], "named duration"
    return "custom", "named duration (outside the named formats: --format custom --target %g)" % seconds


def enrich(result, text):
    """Add task routing to a `route()` result. Pure: reads only lengths.json."""
    t = text.strip().lower()
    result.setdefault("auto_style", False)
    result.setdefault("needs_style", False)
    no_render = bool(NO_RENDER.search(t))
    t_clean = NO_RENDER.sub(" ", t)
    workflow = result.get("workflow")
    if REVIEW_SCRIPT.search(t_clean) and workflow in ("ask", "script", "improve_script", "own_script", "video"):
        workflow = "review_script"
        result["workflow"] = workflow
        result["scope"] = "read and report on the script only: no voice, no render, no edits to a locked script"
        result["needs_style"] = False
    if SCRIPT_ONLY.search(t) and workflow in ("video", "surprise", "own_script"):
        workflow = "script"
        result["workflow"] = workflow
        result["scope"] = "script and story bible only: no render"
    task = WORKFLOW_TASK.get(workflow)
    intent = next((name for name, rx in INTENTS if re.search(rx, t_clean)), None)
    if task is None and intent:
        task = intent
    if task in ("production", "preview") and intent == "engine":
        task = "engine"                        # "fix the crash in my preview" is maintenance, not a new production
    if workflow in ("ask",) and task is not None:
        result["workflow"] = {"render": "render"}.get(task, task)
        result["scope"] = {"engine": "diagnose and fix with a test; no new production",
                           "render": "render work inside the authorised budget",
                           "audio": "voice and audio only", "camera": "camera direction only",
                           "animation": "animation and performance only", "qa": "quality control only"}.get(task, result.get("scope", ""))
        result["needs_style"] = result.get("needs_style") and task in ("production",)
    if no_render:
        result.setdefault("constraints", []).append("no video: read and report only (nothing rendered or voiced)")
        if task in RENDER_TASKS:
            task = "qa"

    genres, story = [], []
    for gid, rx, files in GENRES:
        if re.search(rx, t_clean):
            genres.append(gid)
            for f in files:
                p = "production/genres/" + f
                if p not in story:
                    story.append(p)
    setting = [k for k, rx in SETTING_WORDS.items() if re.search(rx, t_clean)]

    seconds = duration(t_clean)
    warnings = []
    named_fmt = next((name for name, rx in FORMAT_NAMES if re.search(rx, t_clean)), None)
    if named_fmt:
        fmt, fmt_source = named_fmt, "named format"
        f = _lengths()["formats"][named_fmt]
        if seconds is not None and not f["min_s"] <= seconds <= f["max_s"]:
            warnings.append("%g s is outside %s (%d-%d s): ask, or use --format custom --target %g"
                            % (seconds, f["label"], f["min_s"], f["max_s"], seconds))
    else:
        fmt, fmt_source = format_for(seconds)
    aspect = next((a for a, rx in ASPECTS if re.search(rx, t_clean)), None)
    other = OTHER_ASPECT.search(t_clean) if not aspect else None
    if other and not re.search(r"\d\s*:\s*\d\d\s*(?:am|pm)\b", t_clean):
        aspect = "1:1" if other.group(3) else "%s:%s" % (other.group(1), other.group(2))
    if aspect:
        aspect_source = "named"
    elif fmt == "custom":
        aspect, aspect_source = ("9:16" if (seconds or 0) <= 90 else "16:9"), "from the custom duration"
    else:
        aspect, aspect_source = _lengths()["formats"][fmt]["aspect"], "from the format"
    renderer, renderer_source, renderer_problem = renderer_choice(t_clean)

    cards, gates = ([], [])
    if task in TASKS:
        cards, gates = list(TASKS[task][0]), list(TASKS[task][1])
    if task in NEW_STORY and workflow not in ("resume", "series_continue"):
        cards = ["script.md"] + cards            # the story stage: a draft, or the user's own words kept exactly
    if task in ("audio",) and workflow == "own_audio" and "video" in (result.get("also") or []):
        cards.append("production.md")
    mode = "cinematic" if task in CINEMATIC_TASKS and cinematic(text) else "standard"
    if mode == "cinematic":
        at = cards.index("production.md") + 1 if "production.md" in cards else len(cards)
        cards.insert(at, "cinematic.md")
        gates.append("R15")
    needs_renderer = task in RENDER_TASKS or renderer is not None
    if needs_renderer and task not in ("script", "script_review", "ideas") and not renderer_problem:
        if renderer is None:
            renderer, renderer_source = "blender", "default: no renderer named; Blender is the only one implemented today (R9)"
        card = RENDER_CARD[renderer]
        if card not in cards:
            cards.append(card)
    read = [RULES] + [CARDS + c for c in dict.fromkeys(cards)]
    extra = WORKFLOW_FILES.get(workflow)
    if extra and extra not in read:
        read.append(extra)

    then = [CARDS + c for c in THEN.get(task, []) if CARDS + c not in read]
    if task in NEW_STORY and workflow not in ("resume", "series_continue") and (fmt in SHORT_FORMATS or (
            fmt == "custom" and (seconds or 0) <= 90)):
        story = story + ["production/writing/short_form.md"]
    on_demand = sorted({p for c in read + then for p in _pointers(c)} - set(then) - set(read) - set(story)
                       - ({"production/workflows/story_bible.md"} if task in NEW_STORY else set()))
    missing = []
    if result.get("needs_style"):
        missing.append("visual style: show the looks (`python tools/oddtown.py menu`) and ask")
    if renderer_problem and task not in ("script", "script_review", "ideas"):
        missing.append(renderer_problem)
    if aspect not in SUPPORTED_ASPECTS:
        missing.append("aspect %s: the engine draws 9:16 or 16:9 only; ask which to use (or whether to crop afterwards)" % aspect)
    result.update(mode=mode, warnings=warnings, task=task, genres=genres, setting=setting, duration_s=seconds, format=fmt, format_source=fmt_source,
                  aspect=aspect, aspect_source=aspect_source, renderer=renderer, renderer_source=renderer_source,
                  read=read, then=then, story=(story + (["production/workflows/story_bible.md"] if task in NEW_STORY and workflow not in
                                                      ("resume", "series_continue") else []))
                  if task in ("production", "ideas", "script", "script_review") else [],
                  on_demand=on_demand, gates=sorted(set(gates), key=lambda g: int(g[1:])), missing=missing)
    return result


_PATH = re.compile(r"`((?:bounce|production|docs|tools|audio_tools|\.claude|blender)/[\w./-]+\.(?:md|py|json))`|`([A-Z]+\.md)`")


def _pointers(path):
    """Files a card names (opened on demand only)."""
    p = ROOT / path
    if not p.is_file():
        return []
    found = []
    for a, b in _PATH.findall(p.read_text(encoding="utf8")):
        f = a or b
        if (ROOT / f).is_file() and f.endswith(".md"):
            found.append(f)
    return found
