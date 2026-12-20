"""Measure how much instruction text an AI agent reads for a task (bytes, files, duplicates). No AI, no tokenizer, no packages.

    python tools/context_budget.py inventory [--root DIR] [--json]     every instruction file by category, with bytes and duplicates
    python tools/context_budget.py benchmark [--before DIR] [--json]   the six Phase 1A sample requests, before and after
    python tools/context_budget.py index [--write]                     production/index/docs.json with real byte counts

Bytes are measured; tokens are NOT measured here (no tokenizer is available offline). Where a report shows tokens it says
"estimate" and uses bytes / 4, the audit's rough rule, never as a measurement.

"Before" file lists describe what the instructions at the Phase 0 baseline told an agent to read for each request; each entry
names the instruction that requires it (see docs/CONTEXT_BENCHMARK.md). "After" lists come from `tools/oddtown.py route` itself.
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CATEGORIES = [   # (category, glob patterns), first match wins
    ("entry points", ["CLAUDE.md", "AGENTS.md"]),
    ("rules and cards", ["production/RULES.md", "production/cards/*.md"]),
    ("skills", [".claude/skills/*/SKILL.md", ".agents/skills/*/SKILL.md", ".agent/skills/*/SKILL.md", "skills/*/SKILL.md"]),
    ("agents (novelist)", [".claude/agents/*.md"]),
    ("workflows", ["production/workflows/*.md", "production/README.md"]),
    ("writing and genres", ["production/writing/*.md", "production/genres/*.md"]),
    ("direction, audio, QA", ["production/direction/*.md", "production/audio/*.md", "production/qa/*.md", "production/roles.md"]),
    ("indexes and formats", ["production/index/*.json", "production/formats/*.json", "production/characters/*.json",
                             "production/styles/*.json"]),
    ("templates and examples", ["examples/demo/plan.json", "examples/demo/script.txt"]),
    ("manuals", ["bounce/*.md", "CHARACTERS.md", "TUTORIAL.md", "README.md"]),
    ("memory", ["memory/*.json", "my-notes/*.md"]),
    ("series", ["series/*/*.md", "series/*/*.json"]),
    ("history docs (not instructions)", ["docs/**/*.md"]),
]

REQUESTS = {
    "A": "Produce an original 50-second modern romance Short using Style 02 and Blender.",
    "B": "Produce an original 55-second romantic fantasy Short using a suitable existing style.",
    "C": "Prepare a Style 02 Short for the future Three.js renderer.",
    "D": "Review an approved script without generating a video.",
    "E": "Diagnose an existing Blender rendering problem.",
    "F": "Create a new reusable character design.",
}

# What the Phase 0 baseline instructions required, per request. (path or "$tool args", why). "$menu x" and "$route" are the
# measured output of that baseline's `tools/oddtown.py`; "$docstring path" is a module docstring the instructions name.
_CORE = [("CLAUDE.md", "loaded automatically by Claude Code"),
         (".claude/skills/oddtown/SKILL.md", "CLAUDE.md: any whole-production request uses the oddtown skill"),
         ("$route", "oddtown skill, step 0")]
_STAGING = [  # make-town-video step 3: "Before the first video in a session, read" (+ the audit's list)
    (".claude/skills/make-town-video/SKILL.md", "CLAUDE.md skill table; oddtown skill cites its step 6 review questions"),
    ("production/workflows/staging_playbook.md", "make-town-video step 3.1"),
    ("bounce/STORY_PIPELINE.md", "make-town-video step 3.1: 'the whole file'"),
    ("$docstring bounce/tools/plan_story.py", "make-town-video step 3.2"),
    ("examples/demo/plan.json", "make-town-video step 3.3"),
    ("production/direction/performance.md", "make-town-video step 3.4; oddtown skill 'read before staging any video'"),
    ("production/workflows/video.md", "producer.md step 1 -> production/README.md -> workflow file"),
]
_STORY = [
    (".claude/skills/town-story-scripts/SKILL.md", "make-town-video step 1: draft the script with this skill"),
    ("production/workflows/story_bible.md", "oddtown skill and video.md step 2: every new video"),
]
BEFORE = {
    "A": _CORE + [("$menu style_02", "oddtown skill: menu <look> prints the look and producer.md")] + _STORY
         + [("production/genres/character_comedy_drama_romance.md", "production/README.md: genre files")] + _STAGING,
    "B": _CORE + [("$menu", "oddtown skill: needs_style -> the picker"),
                  ("$menu style_02", "after the pick (Style 02 measured)")] + _STORY
         + [("production/genres/character_comedy_drama_romance.md", "production/README.md: genre files"),
            ("production/genres/speculative_worlds.md", "production/README.md: compose several genres")] + _STAGING,
    "C": _CORE + [("$menu style_02", "oddtown skill (no Three.js guidance existed; the Blender production path applies)")]
         + _STORY + _STAGING,
    "D": _CORE + [("$menu style_02", "oddtown skill: an existing project reads its look, then menu <look>"),
                  (".claude/skills/town-story-scripts/SKILL.md", "CLAUDE.md: scripts -> town-story-scripts (scorecard)"),
                  ("production/README.md", "producer.md step 1"),
                  ("production/qa/review_checklists.md", "production/README.md: review"),
                  ("production/writing/craft.md", "production/README.md: writing a script"),
                  ("production/writing/originality_review.md", "story_bible.md section 3")],
    "E": [("CLAUDE.md", "loaded automatically by Claude Code"),
          (".claude/skills/setup/SKILL.md", "CLAUDE.md: anything fails -> setup"),
          (".claude/skills/make-town-video/SKILL.md", "CLAUDE.md skill table; holds 'Which Blender'"),
          ("docs/phase_1b/notes_blender36.md", "make-town-video 'Which Blender' and AGENTS.md"),
          ("$route", "oddtown skill, step 0")],
    "F": _CORE + [("$menu", "route needs_style -> the picker"), ("$menu style_02", "after the pick (Style 02 measured)"),
                  (".claude/skills/new-character/SKILL.md", "CLAUDE.md skill table"),
                  ("production/README.md", "producer.md step 1"),
                  ("production/workflows/missing_assets.md", "production/README.md: a missing asset"),
                  ("CHARACTERS.md", "oddtown skill: 'Characters in other looks' and 'Storybook designs'")],
}
NOVELIST_BEFORE = [(".claude/agents/oddtown-novelist.md", "the agent definition"),
                   ("production/writing/motion_camera_pacing.md", "novelist: binding rules"),
                   ("production/writing/craft.md", "novelist: may read"), ("production/writing/hooks_rehooks.md", "novelist: may read"),
                   ("production/writing/originality_review.md", "novelist: may read"),
                   ("production/direction/performance.md", "novelist: 'Read it before the shot list'"),
                   ("bounce/STORY_PIPELINE.md", "novelist: the last three sections (a whole-file read without a section tool)"),
                   ("my-notes/what-works.md", "novelist: if it exists")]
NOVELIST_AFTER_SHORT = [(".claude/agents/oddtown-novelist.md", "the agent definition"),
                        ("production/writing/short_form.md", "short mode reading list"),
                        ("production/direction/performance.md", "short mode reading list"),
                        ("my-notes/what-works.md", "if it exists")]
GENRE_FILES = {"A": ["character_comedy_drama_romance.md"], "B": ["character_comedy_drama_romance.md", "speculative_worlds.md"]}
DYNAMIC_SAMPLES = ["bounce/clips/ai_after_the_war", "bounce/clips/moon_pendant"]   # existing clips used as dynamic-context samples


def _size(p):
    """Bytes with LF line ends, so a Windows checkout (CRLF) measures the same as Linux."""
    return len(Path(p).read_bytes().replace(b"\r\n", b"\n"))


def _bytes(root, path):
    p = Path(root) / path
    return _size(p) if p.is_file() else None


def _tool_output(root, args):
    r = subprocess.run([sys.executable, "tools/oddtown.py"] + args, cwd=str(root), capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=120)
    return len((r.stdout or "").replace("\r\n", "\n").encode("utf8"))


def _docstring_bytes(root, path):
    import ast
    p = Path(root) / path
    return len((ast.get_docstring(ast.parse(p.read_text(encoding="utf8"))) or "").encode("utf8"))


def measure(root, entries, request=None):
    """-> list of (item, bytes, why). Missing files are reported with bytes None."""
    rows = []
    for item, why in entries:
        if item == "$route":
            n = _tool_output(root, ["route", request or ""])
        elif item.startswith("$menu"):
            n = _tool_output(root, ["menu"] + item.split()[1:])
        elif item.startswith("$docstring "):
            n = _docstring_bytes(root, item.split(" ", 1)[1])
        else:
            n = _bytes(root, item)
        rows.append((item, n, why))
    return rows


def after_entries(request, root=ROOT):
    """What the Phase 1A instructions require: CLAUDE.md, the slim oddtown skill, the route output and every file in `read` and
    `story` (task-specific). Taken from the router itself, so the benchmark cannot drift from the code."""
    sys.path.insert(0, str(Path(root) / "tools"))
    import oddtown
    r = oddtown.route(request)
    entries = [("CLAUDE.md", "loaded automatically by Claude Code"),
               (".claude/skills/oddtown/SKILL.md", "the skill that triggers on video requests"),
               ("$route", "step 1 of CLAUDE.md")]
    if r.get("style") or r.get("auto_style"):
        entries.append(("$menu style_02", "menu <look>: the look notes and producer.md (Style 02 measured)"))
    elif r.get("needs_style"):
        entries += [("$menu", "the picker (missing decision)"), ("$menu style_02", "after the pick (Style 02 measured)")]
    entries += [(f, "route `read`") for f in r["read"]] + [(f, "route `story`") for f in r["story"]]
    entries += [(f, "route `then` (a later step of the same run)") for f in r.get("then", [])]
    return entries, r


def dynamic_context(root=ROOT):
    """Story and production data an agent reads for one video, measured on existing clips (no story bible is committed)."""
    out = {}
    for clip in DYNAMIC_SAMPLES:
        d = Path(root) / clip
        files = {f: _bytes(root, "%s/%s" % (clip, f)) for f in ("script.txt", "plan.json", "project.json")}
        out[clip] = {k: v for k, v in files.items() if v is not None}
    return out


def _norm_lines(text):
    for line in text.splitlines():
        t = re.sub(r"[\s`*_>|#-]+", " ", line).strip().lower()
        if len(t) >= 50:
            yield t


def files_in(root, patterns):
    seen = []
    for pat in patterns:
        for p in sorted(Path(root).glob(pat)):
            if p.is_file() and p not in seen:
                seen.append(p)
    return seen


def inventory(root=ROOT):
    root = Path(root)
    cats, owner = {}, {}
    for cat, pats in CATEGORIES:
        rows = []
        for p in files_in(root, pats):
            rel = p.relative_to(root).as_posix()
            if rel in owner:
                continue
            owner[rel] = cat
            rows.append((rel, _size(p)))
        cats[cat] = rows
    # duplicated lines across instruction files (history docs excluded: they are records, not instructions)
    where = {}
    for rel, cat in owner.items():
        if cat.startswith("history") or not rel.endswith(".md"):
            continue
        for line in set(_norm_lines((root / rel).read_text(encoding="utf8", errors="replace"))):
            where.setdefault(hashlib.sha1(line.encode()).hexdigest(), (line, []))[1].append(rel)
    dups = [(line, files) for line, files in where.values() if len(files) > 1]
    dup_bytes = sum(len(line) * (len(files) - 1) for line, files in dups)
    return {"categories": {c: {"files": len(r), "bytes": sum(n for _, n in r), "list": r} for c, r in cats.items()},
            "duplicate_lines": len(dups), "duplicate_bytes": dup_bytes,
            "duplicate_examples": sorted(([line[:100], files] for line, files in dups), key=lambda x: -len(x[1]))[:15]}


def benchmark(before_root):
    res = {}
    for key, text in REQUESTS.items():
        before = measure(before_root, BEFORE[key], text)
        entries, r = after_entries(text)
        after = measure(ROOT, entries, text)
        res[key] = {"request": text, "before": before, "after": after,
                    "before_bytes": sum(n or 0 for _, n, _ in before), "after_bytes": sum(n or 0 for _, n, _ in after),
                    "before_files": len(before), "after_files": len(after),
                    "route": {k: r.get(k) for k in ("workflow", "task", "genres", "format", "aspect", "style", "auto_style",
                                                    "needs_style", "renderer", "renderer_source", "gates", "missing", "on_demand")}}
    nov_genres = [("production/genres/" + g, "genre file") for g in GENRE_FILES["A"]]
    res["novelist_A"] = {"before": measure(before_root, NOVELIST_BEFORE + nov_genres),
                         "after": measure(ROOT, NOVELIST_AFTER_SHORT + nov_genres)}
    for side in ("before", "after"):
        res["novelist_A"][side + "_bytes"] = sum(n or 0 for _, n, _ in res["novelist_A"][side])
    res["dynamic"] = dynamic_context()
    return res


def index(write=False):
    """docs.json: every production knowledge file with its real size and when to load it (old 'when' texts kept)."""
    path = ROOT / "production" / "index" / "docs.json"
    old = json.loads(path.read_text(encoding="utf8"))
    when = {d["path"]: d["when"] for d in old["docs"]}
    when.update({"production/RULES.md": "always: the one authoritative list of rules and gates",
                 "production/writing/short_form.md": "a 40-60 s Short's story plan; the novelist's short mode",
                 "production/writing/town_formula.md": "the optional 'In this town...' rule formula",
                 "production/direction/cinematic_staging.md": "shot types, mood presets, hard-won camera fixes",
                 "production/workflows/bible_to_plan.md": "checking or hand-fixing what `bible plan` wrote into plan.json",
                 "production/workflows/producer.md": "the full producer reference: tools table, effort modes, styles, delivery"})
    for c in sorted((ROOT / "production" / "cards").glob("*.md")):
        rel = c.relative_to(ROOT).as_posix()
        first = c.read_text(encoding="utf8").splitlines()[0].lstrip("# ").replace("Card: ", "")
        when.setdefault(rel, "task card: " + first)
    docs = []
    for rel in sorted(when):
        n = _bytes(ROOT, rel)
        if n is not None:
            docs.append({"path": rel, "bytes": n, "when": when[rel]})
    data = {"generated": "by tools/context_budget.py index --write", "note": "load only the row you need", "docs": docs}
    if write:
        path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf8")
    return data


def _kb(n):
    return "%.1f KB" % (n / 1000.0)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("inventory"); s.add_argument("--root", default=str(ROOT)); s.add_argument("--json", action="store_true")
    s = sub.add_parser("benchmark"); s.add_argument("--before", required=True, help="a checkout of the baseline commit")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("index"); s.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "inventory":
        inv = inventory(a.root)
        if a.json:
            return print(json.dumps(inv, indent=1))
        for c, v in inv["categories"].items():
            print("%-34s %3d files %10s" % (c, v["files"], _kb(v["bytes"])))
        print("duplicated lines across instruction files: %d (%s repeated)" % (inv["duplicate_lines"], _kb(inv["duplicate_bytes"])))
    elif a.cmd == "benchmark":
        res = benchmark(a.before)
        if a.json:
            return print(json.dumps(res, indent=1))
        for k in REQUESTS:
            r = res[k]
            print("%s  before %2d files %9s   after %2d files %9s   %s" % (k, r["before_files"], _kb(r["before_bytes"]),
                                                                        r["after_files"], _kb(r["after_bytes"]), r["request"]))
        n = res["novelist_A"]
        print("novelist (A)  before %9s   after %9s" % (_kb(n["before_bytes"]), _kb(n["after_bytes"])))
    else:
        data = index(a.write)
        print("%d docs%s" % (len(data["docs"]), " written" if a.write else ""))


if __name__ == "__main__":
    main()
