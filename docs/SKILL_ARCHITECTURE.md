# Skill architecture (Phase 1A): route, rules, cards, manuals on demand

## The layers

```
CLAUDE.md (entry, every tool)  ->  python tools/oddtown.py route "<request>"
                                     |  task, genres, duration/format, aspect, style, renderer, gates, missing decisions
                                     v
                     read:   production/RULES.md  +  1-3 task cards (production/cards/*.md)
                     story:  genre file(s), short_form.md, story_bible.md   (only when there is a story to write)
                     then:   the cards a routine run reaches later (animation, audio, preview, QA)
                     on demand: manuals, one section at a time:  python tools/oddtown.py docs <file> --section "..."
```

| layer | files | size | read when |
|---|---|---|---|
| entry | `CLAUDE.md` (Claude Code; also read by every other tool), `AGENTS.md` (Codex, OpenCode, Cursor, Antigravity) | about 4 KB each | always (automatic) |
| router | `tools/oddtown.py route` + `tools/task_router.py` | one line of JSON | every request |
| rules | `production/RULES.md` (R1-R15) | about 6 KB | every task |
| cards | `production/cards/*.md`, one per task | 1-3 KB each | as `route` lists |
| story knowledge | `production/genres/*.md`, `production/writing/short_form.md`, `production/workflows/story_bible.md` | 2.5-6.5 KB each | story stage only |
| manuals | `bounce/STORY_PIPELINE.md`, `production/direction/performance.md`, `production/workflows/staging_playbook.md`, `bounce/BOUNCE_ANIMATION_GUIDE.md`, `CHARACTERS.md`, the plan_story docstring, `production/workflows/producer.md` | 4-45 KB | one section, where a card or a `check` message points |
| novelist | `.claude/agents/oddtown-novelist.md` + its reading list (short mode: `short_form.md`, genre, `performance.md`) | separate context | the story bible step |

## Tasks routed

| task | how a request reaches it | cards |
|---|---|---|
| story ideas | ideas, brainstorm, pitch | `ideas.md` |
| scriptwriting | write or draft a script | `script.md` |
| script review | review/critique/check ... script | `script.md` (review section; no render, no voice) |
| approved script production / a new video | make/produce/prepare ... video or short | `script.md`, `production.md`, renderer card; later `animation.md`, `audio.md`, `preview.md`, `qa.md` |
| character design | create/design ... character | `character.md` |
| environment | build ... set/environment | `environment.md` |
| animation and performance | animation, acting, pose, gesture | `animation.md` |
| camera direction | camera, framing, shot list, angles | `camera.md` |
| voice and audio | voice, narration, music, sound | `audio.md` |
| Blender rendering | render/blender | `render_blender.md` |
| Three.js rendering | three.js, webgl | `render_threejs.md` (diagnostic previews since Phase 2) |
| preview | preview, draft, test render | `preview.md` + renderer card |
| quality control | QA, quality check; any "without generating a video" request | `qa.md` |
| engine maintenance | diagnose, debug, bug, crash, error, tests | `engine.md` + the renderer card when one is named |

Resume, refine, final, thumbnails and dubs keep their existing short workflow files (`production/workflows/`).

The renderer and the visual style are independent fields: "a voxel romance short in three.js" is `style_05` + `threejs`. A renderer
that is not named is reported as the default (Blender, the only one implemented) with its source. Naming both renderers without
choosing, or excluding both, is a `missing` decision; an excluded renderer ("not in Blender") is never chosen. A look that is not
named is a `missing` decision too (the user picks; `auto_style` only when they left it to us). Named formats ("extended short",
"long-form") win over the default; a duration outside a named format is a warning; an aspect the engine cannot draw (1:1, 4:5) is
a `missing` decision. "Just the script" and "don't render" requests load no rendering or production cards.

A video recorded for Three.js (`oddtown.py project new <name> --renderer threejs`) is never drawn with Blender by itself:
`make_video.py preview` refuses unless the user asked for a Blender reference preview (`--blender-reference`), and `final` refuses
until the user changes the video's renderer.

## Where each rule is enforced in code

| rule | enforced by |
|---|---|
| R1 approvals | `tools/oddtown.py project approve` (refuses empty or negative words; binds approvals to file hashes); every commercial render re-checks them (`bounce/core/commercial_gate.py`, called by `story_render.py` for final, post and direct runs) |
| R4 script lock | `tools/oddtown.py script lock/check` |
| R5 story first | `tools/story_bible.py gate` (`make_video.py preview` refuses without a passing bible) |
| R6 missing capabilities | `tools/bible_plan.py todo` ("Before production": reusable assets / engine capability / staged by hand / ask the user, from the effect, sound, face, lighting, camera, act, pair-interaction and renderer registries, plus a list of what is not checked automatically) |
| R7 legacy Roblox assets | `bounce/core/provenance.py` (`restricted-roblox-terms` blocks commercial renders) |
| R7 commercial gate | `bounce/core/commercial_gate.py` (project approvals, owner-approved characters with their quoted approval, then `provenance.py` assets/voice/music) for every entry point and renderer; `tools/character_status.py --check` |
| R8 render budget | `make_video.py final --authorize-1080p`, the GPU lock, `oddtown.py estimate` |
| R9 machine and renderer | `settings.py` (`blender_version`, exact-pin probe), `setup_check.py`; `make_video.py` refuses Blender renders of a Three.js video (`--blender-reference` preview only) |
| R11 adults-only romance | `tools/universe.py check` (romantic edges), the novelist's rules |
| R12 length | `bounce/core/formats.py`, `bounce/tools/vo_prep.py` |
| R15 director prompt | `tools/director.py check` (inputs unchanged by hash, every prompt line covered, no deferral without the user's words, one art direction, contact reports, evidence and visual gates); `route` adds `cinematic.md` |

## Consolidation decisions

| before | after | why |
|---|---|---|
| Rules repeated in CLAUDE.md, AGENTS.md, producer.md, the oddtown skill, story_bible.md and the novelist | `production/RULES.md` only; others cite ids | one authority; drift had produced contradictions |
| "Build without asking" (producer.md, oddtown skill, story_bible.md, video.md, town-story-scripts) | R6: assets through extension points are built and reported; new engine capability is reported and needs the user's yes | the owner's Phase 1A instruction; per-video engine coding was the costliest path (audit OT-TOK-02) |
| CLAUDE.md "never pixel or voxel blocks" against Style 05 Voxel being the second launch look | R10: each look's own direction decides its shapes | contradiction |
| "Kid-safe ... romance age-appropriate" (novelist) against the owner's "romance leads are adults" | R11, mirrored in the novelist | the owner's decision of 2026-12-20 |
| "Every script starts with In this town" (town-story-scripts) against "In this town is one option" (CLAUDE.md) | the formula moved to `production/writing/town_formula.md` as an optional template | no forced opening or plot shape |
| make-town-video: "this computer runs Blender 3.6" | per-machine settings (R9) | other machines use 5.x |
| make-town-video step 3: read the whole 39 KB STORY_PIPELINE and four more manuals before staging | cards + `docs --section` | the audit's largest single cost |
| `menu <look>` printed all of producer.md (about 10 KB) | the look notes + a short producer brief; producer.md on demand | the cards carry the steps |
| Three `.agents`-only skills pointing at Phase 1.1B records | kept, marked LEGACY, pointing at the router | references verified; nothing deleted |

Nothing was deleted: moved text lives in `production/writing/town_formula.md`, `production/direction/cinematic_staging.md`,
`production/workflows/bible_to_plan.md` and the cards, and every manual stays readable whole or by section.

## Short-form story planning

`bible_mode: short` in the novelist's brief (Shorts up to 90 s): the novel becomes a compact story plan (at least as many words as the
narration), and `production.json` carries a `story` block with typed fields (want as character id to motivation, stakes, hook, two or
more causal turns, two or more different feelings, a choice by a known character, the ending, its payoff, continuity facts) and an
`intent` per shot that is its own and not the narration repeated. `bible check` validates structure and types only; whether the
story is good stays a judgement for the producer and the user. The novelist stays independent and blind to the
engine; its short-mode reading list drops the files whose rules it already carries. Full mode is unchanged.

## Recurring universe

`tools/universe.py` (design: `docs/UNIVERSE.md`): plain JSON files, a context pack per story cut to a byte budget, the adults-only
romance check. No database or retrieval service.

## Measuring

`python tools/context_budget.py inventory` (every instruction file by category, duplicated lines) and
`python tools/context_budget.py benchmark --before <checkout of the baseline>` (the six sample requests). Bytes are measured; tokens
are not (no tokenizer offline).
