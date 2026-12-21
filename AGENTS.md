# OddTown Studio: agent entry point (Codex, OpenCode, Cursor, Antigravity and others)

Read `CLAUDE.md` in this folder and follow it: despite the name it is the entry point for every AI tool. It sends you to
`python tools/oddtown.py route "<request>"`, which names the few files a task needs (`production/RULES.md` plus a task card).
The rules are in `production/RULES.md` only; do not restate them elsewhere.

## Where each tool finds the skills
The real skills are in `.claude/skills/<name>/SKILL.md`; `.agents/skills/<name>/SKILL.md` and `.agent/skills/` hold pointers.

| tool | reads this file | finds skills in |
|---|---|---|
| Claude Code | `CLAUDE.md` | `.claude/skills/` |
| Codex | `AGENTS.md` | `.agents/skills/` |
| OpenCode | `AGENTS.md` | `.agents/skills/` and `.claude/skills/` |
| Cursor | `AGENTS.md` | `.agents/skills/` |
| Antigravity | `AGENTS.md` | `.agents/skills/` (older versions: `.agent/skills/`) |

No skills listed in your tool? Open the SKILL.md file yourself and follow it; "make a romance short about a lantern keeper" is enough.

## Steps worded for Claude Code, and what to do instead

| the skill says | if your tool does not have that |
|---|---|
| `AskUserQuestion` | ask in chat with numbered options and wait |
| the `oddtown-novelist` agent / Agent tool | `python tools/novelist.py <clip> --with codex` (or `opencode`, `agy`, `claude`): a fresh AI that has not seen the engine. In Cursor, or if that fails, leave out `--with`: it prints what to paste into a new, empty chat. Never write the story in this chat |
| `SendMessage` to that agent | do the fix yourself the same way |
| `run_in_background` | run the render in a normal long-running terminal; never start a second one |
| "Read the image" | open the PNG/JPG with your image tool; if you cannot, say so, give the user the path and the exact question, and never report the picture as checked |
| "use the advisor" | skip it |

## Looks (all seven built, all unapproved production candidates)
01 Blocky, **02 Roblox-like (first launch priority)**, 03 Fantasy, 04 Robotic (optional future series), **05 Voxel (second)**,
**06 Faceless (third)**, 07 Spirit-kin (anime-style). `python tools/oddtown.py menu` is the picker; `python tools/style_sheet.py` draws them.
01, 03, 04, 05 and 06 have storybook designs on a jointed body (`production/styles/reference/`); the rest use the six-part block rig
(`CHARACTERS.md`; check: `python tools/rig_check.py`).

## Owner's machine (the facts the rules refer to)
- Windows 10, Intel Core i7-4790, 16 GB RAM, Intel HD Graphics 4600 (do not investigate the old RX 590).
- Blender 3.6.23 legacy EEVEE (Blender 5.3 crashes on this GPU); other machines set their own `blender_version` (R9). About 3-20 s per
  540x960 frame. 1080p is unqualified here (R8).
- Antigravity's `run_command` has no GPU context: renders run from a normal terminal or by the user.

## Engineering
Reuse `bounce/`; extend through `bounce/render/setlib/`, `bounce/clips/`, `assets/` before core modules; new engine capability needs
the owner's yes first (R6). Tests: `python -m unittest discover tests`, `python tools/character_status.py --check` (CI runs both on
Linux and Windows). Cache narration, alignments and bakes. Card: `production/cards/engine.md`.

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
