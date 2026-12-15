# Phase 2 handoff: `/oddtown` (the master skill IS implemented; this file keeps the engine-level instructions)

Start with `oddtown_guide.md` (how to use it) and `.claude/skills/oddtown/SKILL.md` (how the agent works). Then: `asset_ids.md` (all ids), `capability_inventory.md` (what exists, what is planned, the six styles), `render_profiles.md` (draft / preview / final
on the Intel HD 4600), `commercial_gate.md` (what may ship), `reliability.md` (what survives a crash or a second process).
Branch `phase-2-oddtown-master-skill`. Nothing is published. Nobody has approved any look, voice or rating.

## Fixed production defaults (from the user's brief)

* Short about 60 s (normal 50-75 s, extended 75-180 s, long-form 5-10 min and more). 24 fps.
* Draft 360x640, preview 540x960, final 1080x1920 **subject to qualification** (not benchmarked on this hardware; `final` refuses
  without `--authorize-1080p`).
* Renderer: Blender 3.6 legacy EEVEE on the Intel HD 4600 (i7-4790, about 16 GB). The RX 590 is gone. Do not investigate it and do not
  go back to 5.3 (EEVEE crashes on the HD 4600; 5.3 Cycles CPU works at about 28 s per 540x960 frame). Keep code 5.x-compatible (`BC_IN`).
* Reuse assets first. Originality and commercial provenance are mandatory (`--mode commercial`, the default for `final`).
* Publishing is manual and needs the user's explicit approval. No GPU job without explicit authorisation of renderer, resolution,
  frames, quality and stop conditions.

## Commands (all run from the repo root)

```
python make_video.py new <name> --text "script"        start a clip (plan.json is written by the agent, see below)
python make_video.py voice <name> --target <sec>       narration + vo_prep + vo_attest.json (takes the clip lock)
python make_video.py check <name>                      staging problems, clock audit, asset clearance (advisory)
python make_video.py preview <name> [--profile draft] [--mode commercial]
python make_video.py preview <name> --list-changes     what would be redrawn and why; writes nothing
python make_video.py preview <name> --segs 2,3         only these segments   (--force-segs 2 to redraw one that is cached)
python make_video.py post <name> [--grade X --captions phrase --music-db 17]   audio / captions / grade only; frames untouched
python make_video.py final <name> --authorize-1080p    only after the user decides
python make_video.py status <name>                     lock state, what is cached
python bounce/core/provenance.py <clip> --mode commercial          asset clearance report (exit 1 on problems)
python bounce/core/provenance.py --lock                re-pin cleared files after a human reviewed a change in assets/
python bounce/tools/story_still.py <clip> <beat> <t1,t2> --out <dir>   one still of any moment; no full render
python bounce/tools/clock_audit.py <clip>              clock vs narration
python tools/reliability_demo.py                       the lock / interruption / cache demo (about 35 min)
python tools/asset_index.py > docs/phase_2/asset_ids.md   regenerate the id tables
python -m unittest discover tests                      all tests (192, about 75 s)
```

## Instructions for each `/oddtown` step

Each row says what to do with what exists today. "missing" means a human or the agent does it by hand for now.

| Step | Do this | Exists | Missing / limit |
|---|---|---|---|
| Original idea research | Brainstorm with `.claude/skills/town-story-scripts` (hook, beat map, word budget, scorecard). Keep a note of every source of inspiration; copy no plot, name, line or character from existing work | skill | no similarity check against existing stories |
| Scriptwriting | Same skill; one idea per beat; every noun and verb must be drawable (`check` enforces picture words). If the user supplies a script, use it word for word | skill, `picture_check` | |
| Mixed-genre storytelling | Pick a lighting preset per beat (`bounce/render/lighting_presets.py`: bright_everyday, warm_afternoon, comedy, suspense, dramatic_confrontation, night_interior, supernatural_mystery) and shot purposes (`bounce/camera/cine.py`); switch genre at a beat boundary, with a hook-style cut | presets, shot types | no genre-to-preset helper; dim presets are lit (see `diagnosis_board_black.md`) |
| Hooks and re-hooks | Visible rule and a big movement in the first second (`check` enforces). Re-hook: a new reveal, reversal or effect at least every 10-15 s in a 60 s short | first-second check | re-hook spacing is a guideline, not checked |
| Asset discovery | Search in this order: `python tools/oddtown.py assets --q ...`, `asset_ids.md` (generated: cast, sets, presets, shots, fx, manifest ids), `assets/manifest.json`, `assets/style02/cast/`, `bounce/render/setlib/`. **Do not use `make_video.py cast` or Roblox catalogue search for commercial work: they list restricted Roblox-origin avatars (diagnostic only)** | `oddtown.py assets`, manifest, cast, setlib | |
| Missing asset creation | Make it procedurally and original: characters/outfits/hair via `blender/style02_*.py` + a cast record in `assets/style02/cast/`; props via `blender/school_props.py`; sets via `bounce/render/setlib/<name>.py` + `.json`. Add a manifest entry (`cleared-original`, generator path) and run `provenance.py --lock` | generators | no generator for voxel (05), faceless (06), fantasy (03), robotic (04) |
| Persistent asset reuse | Cast records, sets and manifest entries are the memory: refer to ids, never re-describe a character. Cached frames survive code-neutral changes (see `reliability.md`) | records, caches | no project-level story bible file; create `story_bible.json` per series when you start |
| Character / world continuity | Same cast record every episode; keep outfits/accessories in the record (`continuity` field). `tests/test_phase_2_stabilization.py::Continuity` shows how to test board text and lighting per beat. Every beat is a fresh Blender scene: set clock times, board words and props again in each beat that shows them | cast records, tests | continuity of props between beats is manual |
| Audio generation | `make_video.py voice` (provider in `settings.json`, or `--own-audio <file> --rights "..."`), then `tools/audio_qa.py`; mix with `audio_tools/mix.py` (done by post). **Edge TTS: previews only. Kokoro: files hashed in `kokoro_review.md`, awaiting user clearance (`candidate-pending-review`). ElevenLabs: no plan recorded. User-supplied `--own-audio`: cleared with user's rights statement.** | all four paths, QA | cleared TTS provider or user recording; nobody has listened |
| Camera direction | `shots` in plan.json by purpose (establishing, close, reaction, insert, pull_back ...); `check` reports ceiling, occlusion, sky, text, back-of-head; look at one still (`story_still.py`) for every new insert | cine + checks | landscape aspect (`ASPECT` 9/16) |
| Preview rendering | `preview --profile draft` first, then `preview`; contact sheets are written next to the clip; the agent looks at stills but cannot hear audio and must say so | verified | |
| Natural-language refinement | Translate a note ("make the reveal slower", "darker mood") into a plan.json edit, run `check`, run `--list-changes` to see the cost, then redraw only what changed | plan.json + `--list-changes` | no automatic note-to-edit mapping |
| Selective regeneration | `--list-changes`, `--segs`, `--force-segs`, `post --only-post`: a shot change redraws only its segment; audio, captions, grade and music never touch 3D frames | verified, `reliability.md` | |
| Final export | `check` = 0, `provenance.py --mode commercial` clean, `tools/audio_qa.py` pass, user approves look and audio, user authorises 1080p, then `final --authorize-1080p`. Output stamp `out.provenance.json` | gate + stamp | 1080p unqualified |
| Project resumption | `make_video.py status <clip>`; rerun the same command: finished segments are skipped, interrupted ones continue from the missing frames; a busy clip says who holds the lock. Project memory (auto-memory) holds decisions | verified | |

## Hard rules carried forward

No fabricated approvals. No publication. Keys only in `keys.env`, never in chat. Do not mix Blender versions inside one video.
Do not run `run.py --frames` on a finished clip (legacy path, see `codex_review.md` 13-15).
A commercial render needs: Style 02 characters (`s02:`), a cleared set (`classroom`, `school_library`, or `guild_rooftop`), assets in the manifest and lock,
fonts from `assets/fonts`, and a voice whose provider is cleared.

## Remaining blockers (see the final report for the short list)

1. No cleared narration voice. Two ways forward: the user's own recording with a rights statement (works today), or Kokoro after the user reads `kokoro_review.md` (files are downloaded and hashed).
2. 1080x1920 is unqualified on the HD 4600.
3. The existing 30 s and 55 s previews were drawn before the board-light, clock and effect fixes; they must be redrawn to show them
   (about 2 h for both on this hardware; not done, not authorised).
4. Nobody has watched or listened to anything.
5. Styles 05, 06, 01 (production), 03 and 04 do not exist yet; cleared Style 02 sets are `classroom`, `school_library`, and `guild_rooftop`.
6. Open items: `face_state.verify_cached` (unused, weaker; gate uses `bounce/core/facecheck.py`), sky apron geometry (Codex pass 1 #20), and third-pass Codex CLI re-review (quota-blocked during Phase 2 follow-up; covered by read-only subagent review). (Frame digests and legacy `run.py` commercial/project guard are now implemented.)

## Status of the Phase 2 demos (2026-12-05, final)

Full report: `oddtown_final_report.md`.

| Test | State | Evidence |
|---|---|---|
| A: original 53 s Style 02 Short (`present_roll`) | **drawn** (540x960, diagnostic, not publishable: voice not cleared); unwatched, unheard | `bounce/clips/present_roll/out.mp4`, `sheet_*.jpg`; 1,273 frames, render interrupted three times for low memory and resumed |
| B: reuse (`roll_call_e02`) | staged, check = 0, 14 assets reused / 0 new, 3 stills; no video | `renders/phase_2/oddtown_demos` |
| C: user script exact (`user_script_demo`) | stand-in script (written for the test) locked, check ok, 3 stills; no video | same |
| D: refinement | **done**: one segment redrawn (79 frames), 9 cached | `renders/phase_2/oddtown_test_a/stills_d` |
| E: fresh-session resume | **done** (headless session, read-only) | final report item 3 |
| F: landscape | 4 stills; plumbing tested; not polished | `renders/phase_2/landscape` |
| G: gate rejections | **done**, 17 cases | `renders/phase_2/oddtown_gate/report.json` |

Narration for A, B, C is a Kokoro *guide* voice (diagnostic). Full suite: 192 tests pass (`oddtown_final_report.md`).
