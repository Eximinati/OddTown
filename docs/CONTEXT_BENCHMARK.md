# Context benchmark (Phase 1A)

- Date: 2026-12-20. Baseline: `4c14bfb` (Phase 0 merged into main). After: the final correction commit on `phase1a-skill-optimization`.
- Tool: `python tools/context_budget.py benchmark --before <checkout of 4c14bfb>`.
- **Unit: bytes, measured.** Tokens were **not** measured: there is no tokenizer and no provider usage log in the cloud container,
  and no model session was run against the six requests. Where a token figure appears it is labelled an estimate (bytes / 4, the
  audit's rough rule).

## How "required files" were decided

- **Before**: for each request, the files the Phase 0 instructions told an agent to read, each with the instruction that requires
  it (listed in `tools/context_budget.py`, `BEFORE`). Tool outputs the instructions require (`route`, `menu <look>`, which printed
  all of producer.md) were measured by running the baseline's own tool. This follows the audit's 124 KB list and adds what the
  same instructions name for the request (for example the genre file and the town-story-scripts skill for a new story). It is
  conservative: files a step reaches later (review checklists, missing-asset guide, sound notes) are not counted before.
- **After**: taken from the router itself (`route` -> `read`, `story`, `then`), plus CLAUDE.md, the slim oddtown skill, the route
  output and `menu <look>` when a look applies. `then` (cards a routine run reaches later: animation, audio, preview, QA) is
  counted, so the after figure is the whole routine run, not just its first step.
- Request C: before Phase 1A there was no Three.js guidance; the baseline router answered "ask", and the Blender production path
  is counted as what an agent would follow. Request E: before, the oddtown skill was not counted; after, it is (it triggers on
  render requests), which works against the after figure.

## Results

### By tool and by stage (bytes)

| request | Claude Code before | Claude Code initial | + later steps | = routine total | Antigravity before | Antigravity routine total | on-demand manuals (upper bound, not counted) |
|---|---|---|---|---|---|---|---|
| A. 50 s modern romance, Style 02, Blender | 128.6 KB | 20.3 KB | 19.6 KB | **39.9 KB** | 137.9 KB | 45.2 KB | 84.4 KB |
| B. 55 s romantic fantasy, a suitable look | 133.3 KB | 20.5 KB | 22.2 KB | **42.8 KB** | 142.6 KB | 48.1 KB | 84.4 KB |
| C. Style 02 Short for Three.js | 125.6 KB | 20.3 KB | 16.6 KB | **36.8 KB** | 135.0 KB | 42.2 KB | 77.8 KB |
| D. review an approved script, no video | 43.7 KB | 14.4 KB | 0 | **14.4 KB** | 53.0 KB | 19.7 KB | 28.7 KB |
| E. diagnose a Blender rendering problem | 29.4 KB | 15.2 KB | 0 | **15.2 KB** | 38.7 KB | 20.5 KB | 57.8 KB |
| F. a new reusable character design | 43.1 KB | 17.9 KB | 0 | **17.9 KB** | 52.4 KB | 23.3 KB | 29.4 KB |

- **Claude Code**: CLAUDE.md loads automatically; the oddtown skill triggers on video requests.
- **Antigravity** (also Codex and Cursor): AGENTS.md loads first and sends the agent to CLAUDE.md; the agent finds the
  `.agents/skills/oddtown` pointer, then the real skill. Measured as the instructions are written: no Antigravity session was run,
  so whether Antigravity actually opens each file is not observed.
- **Initial**: read before the first action (entry, skill, `route` output, `menu <look>`, the rules and the task's cards).
  **Later steps**: the story stage (genre files, short_form.md, story_bible.md) and the cards a routine run reaches later
  (animation, audio, preview, QA). The routine total is what the owner's 40 KB target compares against.
- **On-demand manuals**: everything the cards point to (STORY_PIPELINE, performance.md, the staging playbook, the animation guide
  and others), shown as their whole size. They are opened one section at a time when a card or a `check` message points there, so
  real use is a small part of this; the column is an upper bound and is not added to the totals.
- **Tokens**: not measured. No figure here is a token count, and no cost saving is derived from these bytes.

The 40 KB target holds for single-genre routine production (A, C). B is 42.8 KB because a two-genre story loads two genre files;
the owner accepted this budget on 2026-12-20.

### Before and after, file by file (request A)

| before | bytes | after | bytes |
|---|---|---|---|
| CLAUDE.md | 7,201 | CLAUDE.md | 3,662 |
| oddtown skill | 9,074 | oddtown skill | 3,081 |
| `route` output | 170 | `route` output (now names task, files, gates) | 926 |
| `menu style_02` output (look notes + all of producer.md) | 10,804 | `menu style_02` (look notes + producer brief) | 1,706 |
| town-story-scripts skill | 9,726 | production/RULES.md | 5,283 |
| story_bible.md | 8,371 | story_bible.md | 6,534 |
| romance genre file | 2,959 | romance genre file | 3,006 |
| make-town-video skill | 12,347 | cards: script, production, render_blender | 5,676 |
| staging_playbook.md | 6,915 | short_form.md | 2,811 |
| STORY_PIPELINE.md (whole file) | 39,204 | cards read later: animation, audio, preview, QA | 7,218 |
| plan_story docstring | 2,851 | | |
| examples/demo/plan.json | 5,279 | | |
| performance.md | 10,584 | | |
| workflows/video.md | 3,126 | | |
| **total** | **128,611** | **total** | **39,903** |

What happened to the large files: STORY_PIPELINE, performance.md, the staging playbook, the plan_story docstring and the demo plan
are still in the repository unchanged and are opened **by section** where a card or a `check` problem tag points
(`python tools/oddtown.py docs <file> --section "<heading>"`). A session that hits several `check` problems will read some of
those sections; that is task-specific, on-demand context and is not counted above. The largest single section an agent would
typically open during staging is STORY_PIPELINE "5. Check before delivering" (2.3 KB).

### Novelist (separate context; request A)

| | before | after (short mode) |
|---|---|---|
| agent definition | 19,422 | 20,313 (adds the short-mode section) |
| writing files (motion, craft, hooks, originality) | 7,270 | 0 (rules already in the agent file; files optional) |
| short_form.md | - | 2,811 |
| performance.md | 10,584 | 10,584 |
| STORY_PIPELINE.md, "the last three sections" | 39,204 (whole-file read; no section tool) | 0 (optional in short mode) |
| genre + my-notes | 3,071 | 3,118 |
| **total** | **79,551** | **36,826** |

If a novelist had read only the three named STORY_PIPELINE sections (about 3.5 KB) instead of the whole file, the before figure
would be about 43.8 KB and the saving about 16%. Output is smaller too: short mode asks for a compact plan of at least the narration
length (120 words minimum) instead of a light novel of at least 300 words or twice the narration.

## Dynamic context (story and production data)

No story bible is committed in the repository, so bible sizes cannot be measured here. Production data measured on two existing
clips (bytes): ai_after_the_war: script 723, plan.json 9,128, project.json 6,637; moon_pendant: script 1,254, plan.json 16,118,
project.json 1,282. plan.json varies widely (up to 175 KB for broom_999) and is unchanged by Phase 1A. `my-notes/what-works.md` is
112 bytes. A recurring-universe context pack is capped at 6 KB by default (`tools/universe.py`).

## Per request: gates, missing capabilities, knowledge still reachable

| request | gates (route) | missing decisions | missing capabilities | knowledge still reachable |
|---|---|---|---|---|
| A | R1 R2 R4 R5 R6 R7 R8 R9 R12 R13 | none (look and renderer named) | decided per story by `bible todo` (no story written in this benchmark); known gaps from the audit: romance verbs, romance faces, romantic music (OT-P0-01) | yes: cards name every manual and section |
| B | same | none: "a suitable existing style" sets `auto_style` (the agent picks and says why) | same as A, plus fantasy effects per story | yes |
| C | same | none | the Three.js renderer itself (Phase 1B); the card says prepare-only and lists the report to make | yes; `docs/THREEJS_BENCHMARK.md` in the repo |
| D | R4 R13 | none | none (no render, no voice) | yes: review checklist and originality review on demand |
| E | R1 R3 R6 R7 R8 R9 | none | none | yes: notes_blender36, render_profiles, reliability, STORY_PIPELINE "4. Render" |
| F | R1 R2 R6 R7 R10 R11 | the look (asked, never guessed) | none for a block character; a new shape needs that look's builder (R6) | yes: CHARACTERS.md by section, missing_assets.md |

## Entry points by tool

| tool | before | after |
|---|---|---|
| Claude Code (CLAUDE.md, automatic) | 7.2 KB | 3.7 KB |
| Codex, Cursor, Antigravity (AGENTS.md, which sends them to CLAUDE.md) | 15.6 KB | 8.1 KB |

## Repository totals (inventory, not per task)

`python tools/context_budget.py inventory` on both commits. Total instruction text in the repository grew slightly (rules file
and 14 cards added, about 11 KB net) while what one task reads fell by about two thirds. Exact repeated lines (50+ characters)
across instruction files: 23 lines / 4.6 KB before, 22 lines / 4.1 KB after; most remaining repeats are the deliberately identical
pointer skills. Paraphrased duplicates (the same rule worded differently in five or six files) are what Phase 1A removed; the line
metric cannot see those, so the consolidation is listed rule by rule in `docs/SKILL_ARCHITECTURE.md`.

| category | files before | KB before | files after | KB after |
|---|---|---|---|---|
| entry points | 2 | 15.6 | 2 | 8.1 |
| rules and cards | 0 | 0.0 | 15 | 26.7 |
| skills | 15 | 52.1 | 15 | 30.2 |
| agents (novelist) | 1 | 19.4 | 1 | 20.3 |
| workflows | 11 | 39.7 | 12 | 34.8 |
| writing and genres | 11 | 28.8 | 13 | 41.0 |
| direction, audio, QA | 7 | 22.9 | 8 | 25.8 |
| indexes and formats | 11 | 26.4 | 11 | 28.9 |
| templates and examples | 2 | 5.5 | 2 | 5.5 |
| manuals | 7 | 129.8 | 7 | 129.8 |
| memory | 5 | 7.4 | 5 | 7.4 |
| series | 9 | 10.7 | 9 | 10.7 |
| history docs (records, not instructions) | 55 | 336.6 | 58 | 352.7 |

## Not measured

Model input and output tokens, files actually opened in a live session, and check iterations: these need a real production
session on the owner's PC. The benchmark requests and the tool are in the repository so the same
measurement can be repeated there.
