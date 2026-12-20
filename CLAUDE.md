# OddTown Studio: read this first (every AI tool)

This folder makes original animated story videos (romance and romantic fantasy first): vertical Shorts by default, long-form too.
Blender draws the pictures today (Three.js is the second approved renderer, implemented in Phase 2); Python does everything else, on the user's own
computer, free.

## Who you are talking to
Often a beginner, new to coding and the terminal. Short sentences, plain words, one step at a time. Do the work yourself; ask them only
for what you cannot do (click an installer, sign in, approve, paste their own key into keys.env). Never ask for a password, key or
cookie in the chat. When something fails, explain it in one sentence, fix it and carry on. Tell them exactly where a finished video is.

## Start every request here
1. No settings.json yet? The `setup` skill first (`.claude/skills/setup/SKILL.md`).
2. `python tools/oddtown.py route "<their words>"`. It names the task, the genre, length, aspect, look and renderer they stated,
   the gates, and `read`: `production/RULES.md` plus one or two short task cards. Read exactly those. `missing` lists decisions
   that are theirs (for example the look): ask, never guess.
3. Open a manual only where a card or a `check` message points, one section at a time:
   `python tools/oddtown.py docs <file> --section "<heading words>"`.

The rules (approvals, script lock, story bible, missing capabilities, commercial gate, render authorization, look, originality,
length, honesty) live in `production/RULES.md` and nowhere else. Card index: `production/cards/README.md`.

## Skills
`oddtown` (any video request; same steps as above), `setup`, `new-character`, `town-story-scripts` (the optional "In this town..."
formula), `make-town-video` (the beginner walk-through). Every new video's story bible is written by the `oddtown-novelist` agent
(`production/workflows/story_bible.md`), which never sees the engine.

## Commands you run
```
python setup_check.py [--fix]                        is everything installed? (--fix installs only what this machine's settings name)
python make_video.py new|voice|check|preview|final <name> ...   the one video command (python make_video.py -h)
python tools/oddtown.py route|menu|assets|project|script|bible|estimate|docs ...   the deterministic helper (its docstring)
python -m unittest discover tests                    the cheap test suite (no Blender, no renders)
```

<!-- ARCHEUS:MEMORY:START -->
## Project memory (archeus — auto-maintained)
<!-- Written by archeus from this project's semantic memory graph. Do not edit here — the next pass replaces it. Rebuild: the project's Memory tab -> Build with Claude -->

- **oddtown-studio** — Oddtown Studio is a local animation pipeline that generates vertical story videos from scripts using Roblox-style blocky characters, procedural…
  modules: rbx, docs/subphase_1_1b, renders, series, production/genres, production/writing (+25)
- lessons: 52 learned
  · Never fabricate approval or ratings; user must explicitly approve before marking — Project requirement: no approvals are real until the user states them explicitly. Test passes…
  · Independent code review catches render-blocking bugs early — Having Codex review code before rendering large batches found critical bugs (board text…
  · Render recovery with BOUNCE_RESUME — When renders interrupt, use `BOUNCE_RESUME=1 python bounce/tools/story_render.py` to resume…
- depends: tests → bounce/core, tools → (root), tools → rbx
Detail on demand: run `archeus recall "<topic>"` (Bash) for the task-relevant subgraph of this project's memory.
<!-- ARCHEUS:MEMORY:END -->
