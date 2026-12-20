# Oddtown Studio — Agent & Production Guidelines

## Mission & Character Style Priorities
Produce original, high-quality, commercially monetizable 3D animated Shorts and long-form episodes (every length: `production/formats/lengths.json`; default Standard Short, 40-60 s) on local hardware with zero paid API dependencies.

### Finalized Character Styles
- **Style 01**: Blocky characters
- **Style 02**: **Roblox-like characters — FIRST launch priority**
- **Style 03**: Fantasy characters
- **Style 04**: Robotic characters *(optional future series, e.g., The Forbidden Protocol — NOT primary launch objective)*
- **Style 05**: **Voxel characters — SECOND launch priority**
- **Style 06**: **Faceless characters — THIRD launch priority**
- **Style 07**: Spirit-kin (anime-style, deliberately not quite human: fox / cat / oni)
- **Built now** (production candidates, unapproved): all seven. `python tools/oddtown.py menu` is the picker;
  `python tools/style_sheet.py` draws what each looks like. 01, 03, 04, 05 and 06 have a storybook design on a jointed body
  (bending elbows and knees) built to `production/styles/reference/`; the other casts use the six-part block rig
  (`CHARACTERS.md`; check: `python tools/rig_check.py`).

## Hardware & Render Environment (current, 2026-12-05)
- **CPU** Intel Core i7-4790 (4C/8T), **RAM** 16 GB, **GPU** Intel HD Graphics 4600 (the only GPU Windows lists; do not investigate the old RX 590), Windows 10.
- **Renderer**: **Blender 3.6.23** legacy EEVEE (`C:/Program Files/Blender Foundation/Blender 3.6/blender.exe`, set in `settings.json`): about 3-20 s per 540x960 frame.
  Blender 5.3 crashes on this GPU (missing OpenGL extensions): do not use it. Never mix Blender versions inside one video. Details: `docs/phase_1b/notes_blender36.md`.
- **One Blender job at a time** (the tools take a GPU lock); previews are 540x960 (960x540 landscape). **1080p is unqualified**: it needs its own bounded authorization, and a full final is not run without it.
- FFmpeg `C:/ffmpeg/bin/ffmpeg.exe`, Python 3.12 (`oddtown-studio/.venv`) or the system Python.
- Antigravity's `run_command` runs in an isolated desktop where Blender cannot open a GPU context: launch renders from a normal terminal, or let the person run them.

## Using this with any AI tool
Claude Code, Codex, OpenCode, Cursor, Antigravity, or anything else that can read files and run commands.

**Start here:** read `CLAUDE.md` in this folder. Despite the name it is the instructions for every AI tool: who you are talking to,
the commands and the house rules. Then, for anything to do with making a video, follow `.claude/skills/oddtown/SKILL.md`.

**Where each tool finds the skills.** The real skills are in `.claude/skills/<name>/SKILL.md`. `.agents/skills/<name>/SKILL.md` holds a
pointer to each one.

| tool | reads this file | finds skills in |
|---|---|---|
| Claude Code | `CLAUDE.md` | `.claude/skills/` |
| Codex | `AGENTS.md` | `.agents/skills/` |
| OpenCode | `AGENTS.md` | `.agents/skills/` and `.claude/skills/` |
| Cursor | `AGENTS.md` | `.agents/skills/` |
| Antigravity | `AGENTS.md` | `.agents/skills/` (older versions: `.agent/skills/`) |

If your tool lists no skills, nothing is lost: open the SKILL.md file yourself and follow it. There is no slash command to need;
"make a video about a cat who can lie" is enough.

**The few steps that are worded for Claude Code, and what to do instead:**

| the skill says | if your tool does not have that |
|---|---|
| `AskUserQuestion` | ask in chat, with numbered options, and wait for the answer |
| the `oddtown-novelist` agent / Agent tool / `subagent_type` | run `python tools/novelist.py <clip> --with codex` (or `opencode`, `agy`, `claude`: the tool you are in). It starts a fresh AI that has not seen the engine. In Cursor or if that fails, leave out `--with`: it prints what to paste into a new, empty chat. Do not write the story in this chat |
| `SendMessage` to that agent | do the fix yourself in the same way |
| `run_in_background` | run the render in a normal long-running terminal and wait for it; do not start a second one |
| "Read the image" / look at a sheet | open the PNG or JPG with your image tool; if you cannot see images, give the user the path and ask them to look |
| "use the advisor" | skip it |

## The /oddtown master skill
- **Story first**: every new video, whether you wrote the script or the user sent it, gets the story bible before staging (`production/workflows/story_bible.md`; agent `.claude/agents/oddtown-novelist.md`), written without looking at engine assets. `preview` refuses until `oddtown.py bible check` passes. Never simplify a story to fit them.
- Deterministic tools: `python tools/oddtown.py route|assets|styles|prefs|project|script|ideas|lessons|performance|series|estimate` (docstring lists every command).
- Knowledge (load only what the task needs): `production/README.md`. Memory: `memory/*.json`, `series/<id>/`, `bounce/clips/<name>/project.json`. Guide: `docs/phase_2/oddtown_guide.md`.
- Gates: user approvals are the user's own words only; paid/large downloads/new render workloads/commercial asset approval/final approval/publication need a question first; nothing is pushed or published automatically.

## Style 02 production candidates (Phase 1A, unapproved)
- Cast `s02:kai`, `s02:nora`, `s02:vance` (records `assets/style02/cast/`). Faces `bounce/core/face_state.py`; movement `bounce/moves/persona.py`; loader `blender/style02_cast.py`; interfaces `docs/phase_1a/CONTRACTS.md`.
- Acting and camera for any line (read before staging): `production/direction/performance.md`.
- Staging the bible into plan.json (recipes for trims, counts, drags, struggles, shadows; look at frame strips, `check` cannot see acting): `production/workflows/staging_playbook.md`.
- Extra plan verbs: `gesture` (talk, call, laugh, cry, ...), `gaze`, `say` (that actor's dialogue only, never narration), `accent`, `pose: fear|cheer`; chalk words: `"style": "chalk"` on a sign; System windows: `"follow": "<actor>"` (above a head) or `"hud": true` (top of screen) on a sign (`bounce/STORY_PIPELINE.md`).
- Checks: `python -m unittest discover tests`, `python tools/check_clearance.py <clip>`.

## Engineering Philosophy
1. Working end-to-end production > complex abstractions.
2. Reuse working engine code (`bounce/`); extend via `bounce/render/setlib/`, `bounce/clips/`, and `assets/` before modifying core modules.
3. Never use unknown-license or uncleared assets in publishable Oddtown series renders.
4. Always run `python make_video.py check <clip>` (must report `0 problem(s)`) and visually inspect rendered frames before finalizing.
5. Cache narration (`audio/vo.wav`), forced alignments (`timings.json`), and segment bakes (`segs/*/bake.json`).

## Key Commands
```powershell
python setup_check.py
python make_video.py cast
python make_video.py new <name> --text "..."
python make_video.py voice <name> --target 30
python make_video.py check <name>
python make_video.py preview <name>
python make_video.py final <name> --authorize-1080p   # unqualified: only with the user's explicit authorization
python tools/oddtown.py project resume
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
