# Phase 1A report: character and world development

Branch `phase-1a-character-world`. Date 2026-12-03. Status of everything below: **improved but unapproved**.
No artistic approval or rating has been given by the user.

## 1. Executive assessment

**Phase 1B: CONDITIONAL GO.** The cast, faces, classroom and pipeline work end to end and the 30 s story renders from
Style 02 assets. Two conditions: you review the pictures and say what you reject, and the graphics card problem is
checked before Phase 1B, whose lighting and material work needs many renders.

| Area | Completed | Visibly improved | Incomplete or weak (opinion, not a rating) |
|---|---|---|---|
| Faces and facial animation | Yes | Strongly | No dedicated multi-angle face study; angles are shown inside story shots. |
| Hairstyles | Yes, 5 | Yes | Nora's fall reads as a loose ponytail from the side. No hair-with-every-accessory fit sheet. |
| Clothing and accessories | Yes | Yes | Rigid R6 boxes limit silhouette. Fine stitching vanishes at phone size. |
| Identity and movement | Yes | Modestly | Body differences are subtle; no elbows or knees. |
| Classroom, furniture, props | Yes | Strongly | Brighter and paler than the old room. |
| Integration | Yes | Yes | Many shots are plain wall behind one actor. Close reaction poses are arm-heavy. |
| GPU measurement (R1) | Measured | n/a | The card is unstable (section 6). |

## 2. Multi-model collaboration

Codex ran through the official CLI (`codex-cli 0.169.0`, ChatGPT sign-in, model `gpt-6.2-sol`, reasoning high, as
printed in each run header). Token counts are what the CLI printed. No API credits were bought.

| Task | Why delegated | Tokens | Outcome and lead review |
|---|---|---:|---|
| Wardrobe: 3 outfits, 4 accessories | Bounded asset module | 168,203 | Accepted. Lead widened Nora's cardigan to close an arm gap. |
| Hair: 5 styles | Bounded asset module | 179,878 | Accepted after lead rework of Nora's long style. |
| Classroom, furniture, props | Separate files | 263,318 | Accepted. Lead later added occluder options and floor aprons. |
| First review (read-only) | Independent check of lead code | 127,144 | 10 findings, 9 fixed. |
| Second review (read-only) | Check of later changes | 116,487 | 10 findings: 5 fixed, 1 partly, 4 left (below). |

Faces, movement, cast loader, pipeline integration and staging were written by the lead (Claude Sonnet 5.5); their
token use was not measured. The Advisor (set to Sonnet 5.5) was consulted at key points; whether it bills separately
was **not verified**.

First review, left as it was: `make_video.py check` prints problems but exits with status 0 (predates this phase).

Second review, fixed: held chalk words rewrote themselves after every cut; a negative pause switched gentle mode
off; resume could reuse frames from other settings; no floor beyond the teaching wall; the speech determinism test
never exercised speech. Partly fixed: a frame that fails inside Blender now stops the run, but `run.py` still does
not check Blender's exit code. These fixes were **not re-reviewed** by Codex; tests and shot checks cover them.
Second review, **left open**:
1. Two renders started from two windows at once are not blocked (gentle mode serialises within one command).
2. One of Nora's rear hair locks dips about 0.11 stud into the cardigan in at least one pose (reviewer's measurement).
3. Furniture closer than 1.2 studs to the subject is never hidden (intended margin, can leave legs covered).
4. Vance's "strict" point is a fixed forward pose and ignores the target position.

## 3. Character development

- **Cast:** `s02:kai`, `s02:nora`, `s02:vance`; records in `assets/style02/cast/`. A missing asset stops the render.
- **Faces:** 23 emotions, intensity levels, gaze, blink, speech mouths, accents, composed from layers
  (`bounce/core/face_state.py`). Speech changes only the mouth and belongs to the actor who has the line.
- **Hair:** `blender/style02_hair.py`, five styles, notes in [notes_hair.md](notes_hair.md).
- **Clothing:** `blender/style02_wardrobe.py`, notes in [notes_wardrobe.md](notes_wardrobe.md).
- **Movement:** `bounce/moves/persona.py`: Kai eager, Nora watchful, Vance strict (gaits, idle, reactions, writing).

## 4. Environment

22 x 20 studs kept. Teaching wall at -Y, matching story coordinates (the old room was built mirrored). Two desk
aisles of 4.15 studs; the proposed 5-stud main aisle was **not** built. 209,294 triangles against 8,374 before.
The teacher desk edge is 1.45 studs from the doorway walking line. `tools/check_clearance.py` checks torso and arm
footprints along paths, not full swept meshes. Details: [notes_classroom.md](notes_classroom.md).

## 5. Design system application

Stable style IDs, token palette and material roles, signature colours and the asset manifest are used by the real
render path. Each render writes `render_record.json` (commit, view settings, set, token revision, cast assets); the
`device` field reads "unknown" in background renders. AgX "Medium High Contrast", exposure 0.45, unchanged.

**Please decide:** the story pipeline applies its existing "vivid" colour boost after rendering, as before this
phase. It pushes skin and wood toward orange, away from the token colours. Compare
`integrated/blackboard_s02_full.mp4` (boost) with `blackboard_s02_nograde.mp4` (none).

**Provenance:** `assets/manifest.json` lists 27 entries. New Phase 1A assets are original, generated by code in this
repository. The three Style 02 characters use no upstream or Roblox-owned art. Upstream characters remain in the
repo for legacy clips and are stamped "diagnostic, not cleared for publishing" in render records. Narration, music
and sound effects are carried over unchanged and need their own rights check before publishing.

## 6. Technical results

- 15 tests pass. Art-direction validator: 0 problems. `make_video.py check`: 0 problems on `blackboard_s02`,
  `p1a_performance` and legacy `blackboard_10s`. Clearance: 0 failures, 0 warnings on both new clips.
- Hair and wardrobe also have Blender build tests (`render_hair_studies.py -- test`, `render_wardrobe_studies.py --
  test`). They were not re-run after the final fixes; those two modules have not changed since they passed.
- Coverage gaps: no automated UV or material-appearance test; ground contact is checked by sole height only.
- **GPU (R1):** the benchmark script now counts frames actually written. Its one run failed all four tests
  (`renders/benchmarks/host_eevee_report.json`). Windows logs show graphics driver resets and unclean shutdowns since
  at least 2026-11-21, before this project. Cause not identified. See [BENCHMARKS.md](../BENCHMARKS.md).
- **Gentle mode** (on for this PC): one job, one frame at a time with rests, stop at first failure, resume. After a
  restart, 2 frames, then 114 frames, then 68 frames (four short runs, glow and colour on the card) were drawn at
  540x960 with no driver reset. The owner's "medium" setting for **final-quality (1080x1920) renders is untested**;
  the review videos are 540x960.
- **Blockers for later phases:** card stability. A processor-only render option was discussed and not built.

## 7. Visual review package

All under `renders/phase_1a/`.

| What | File |
|---|---|
| Whole story with voice and captions (30 s) | `integrated/blackboard_s02_full.mp4`, `blackboard_s02_nograde.mp4` |
| 11 s integrated excerpt, 24 FPS | `integrated/integrated_11s.mp4` |
| Hero stills | `integrated/hero_blackboard.png`, `hero_object_reveal.png`, `hero_reaction.png` |
| Movement test (25 s, silent, no colour boost) | `performance/performance.mp4` |
| Face sheets, faces in scene, talking and listening preview | `expressions/` |
| Hair lineup and turnarounds | `hairstyles/` |
| Clothing and accessories | `wardrobe/` |
| Cast lineup and turnarounds | `cast/` |
| Room, floor plan, clearance, furniture, props | `classroom/`, `furniture/`, `props/` |
| Before and after, phone-size check (cameras and staging differ) | `comparisons/` |

The 68 redrawn frames (held chalk words) are in `blackboard_s02_full.mp4` and `_nograde.mp4`; the 11 s excerpt is
unchanged by them.
Videos are rendered frame by frame; stills show a look, not smooth motion. **Audio has not been listened to**: please
check voice and music. Hero stills and the movement test predate the last floor fixes. Cast, hair, clothing and
furniture studies use their own neutral lighting, so colours differ from the story.

Other weak points: Vance or the frame edge hides part of the board words in some shots; the held mug looks oversized; Vance's glasses are slightly wide; Kai's hood reads as a flat patch
from behind; the pizza box overhangs the teacher desk; hair tips graze the shoulders on one head pose; furniture that
blocks a shot is hidden for that shot, so a desk can be present in one shot and gone in the next.

## 8. Phase 1B handoff

Not started. Suggested order: your review; graphics card check; materials and textures; lighting and the colour
decision; camera and composition; animation polish.

You described your end goal: type an idea, get a script, check the engine has good visuals for it, build or improve
reusable assets, and receive the video with as little model usage as possible. Phase 1A gives the reusable parts
(character records, hair and wardrobe IDs, props, checks). The missing piece is the flow that reads a script, lists
what is not in the catalogue and builds only that. The lead recommends doing it before more visual polish.
