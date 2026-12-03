# Phase 1A report: character and world development

Branch `phase-1a-character-world`. Date 2026-12-03. Status of everything below: **improved but unapproved**.
No artistic approval or rating has been given by the user.

## 1. Verdict

**Phase 1B: CONDITIONAL GO.** The cast, faces, classroom and pipeline work end to end, and the 30 s story renders
from Style 02 assets. The condition is your review of the picture: look at the videos and say what you reject before
materials and lighting are tuned on top of it.

| Area | State | Opinion of the lead (not a rating) |
|---|---|---|
| Faces and facial animation | Complete | Largest gain. Clear, distinct, readable on a phone. |
| Hairstyles (5) | Complete, weak spot | Kai, Vance, crop and side part hold up. Nora's fall reads as a loose ponytail from the side. |
| Clothing and accessories | Complete | Three distinct outfits. Fine stitching vanishes at phone size. Rigid R6 boxes limit silhouette. |
| Identity and movement | Complete, modest | Faces and timing carry personality. Body differences are subtle; there are no elbows or knees. |
| Classroom, furniture, props | Complete | Much more convincing than before. Brighter and paler than the old room. |
| Integration | Complete with limits | Story checks pass. Some shots are plain wall behind one actor; close reaction poses are arm-heavy. |
| GPU measurement (R1) | Measured: card unstable | Do not rely on long GPU renders until the card is checked. |

## 2. Multi-model collaboration

Codex ran through the official CLI (`codex-cli 0.169.0`, ChatGPT sign-in, model `gpt-6.2-sol`, reasoning high, as
printed in each run header). Token counts are what the CLI printed. No API credits were bought.

| Task | Owner | Tokens | Result and review |
|---|---|---:|---|
| Wardrobe: 3 outfits, 4 accessories | Codex | 168,203 | Accepted. Lead widened Nora's cardigan to close an arm gap. |
| Hair: 5 styles | Codex | 179,878 | Accepted after lead rework of Nora's long style. |
| Classroom, furniture, props | Codex | 263,318 | Accepted. Lead later added occluder options and a floor apron. |
| Review of lead-written code | Codex (read-only) | 127,144 | 10 findings. 9 fixed, 1 left (see below). |
| Faces, movement, loader, pipeline, staging | Lead (Claude Sonnet 5.5) | not measured | Reviewed by Codex as above. |

Findings fixed: untracked hair module, upstream face fallback on later frames, crash on dictionary poses, point
action skipping face checks, old chalk words staying on the board, brows moving on blink, shared temporary file in
the face cache, occluder change leaking into other sets, determinism test not covering faces.
Left as it was: `make_video.py check` prints problems but exits with status 0. That behaviour predates this phase.

Advisor: set to Sonnet 5.5. Whether it bills separately was **not verified**.

## 3. Characters

- **Cast:** `s02:kai`, `s02:nora`, `s02:vance`; records in `assets/style02/cast/`. A missing asset stops the render.
- **Faces:** 23 emotions, intensity levels, gaze, blink, speech mouths and accents composed from layers
  (`bounce/core/face_state.py`). Speech changes only the mouth and belongs to the actor who has the line. Narration
  moves no mouths.
- **Movement:** profiles in `bounce/moves/persona.py` (Kai eager, Nora watchful, Vance strict): gaits, idle,
  reactions, writing, pointing. Same rigid six-joint rig as before.

## 4. Classroom

22 x 20 studs kept. Teaching wall at -Y, matching story coordinates (the old room was built mirrored). Two desk
aisles of 4.15 studs between desktops. 209,294 triangles against 8,374 before. Details and evidence:
[notes_classroom.md](notes_classroom.md).

- The proposed 5-stud main aisle was **not** built; two equal aisles replaced it.
- The teacher desk edge is 1.45 studs from the doorway walking line. `tools/check_clearance.py` reports no
  collision for the two story clips; it checks torso and arm footprints along paths, not full swept meshes.

## 5. Design system

Stable style IDs, token palette and material roles, signature colours and the asset manifest are used by the real
render path, and each render writes `render_record.json` (commit, device, view settings, set, token revision, cast
assets). AgX "Medium High Contrast" at exposure 0.45 is unchanged.

**Colour boost, please decide:** the story pipeline applies its existing "vivid" grade after rendering, as it did
before this phase. It pushes skin and wood toward orange and away from the token colours. Both versions are saved:
`renders/phase_1a/integrated/blackboard_s02_full.mp4` (boost) and `blackboard_s02_nograde.mp4` (no boost).

## 6. Technical results

- 13 tests pass, art-direction validator 0 problems, `make_video.py check` 0 problems on the story and movement clips,
  `tools/check_clearance.py` 0 failures and 0 warnings on both. These ran before the last camera and floor edits;
  the story checks were repeated after them, the tests were not.
- EEVEE renders both clips on the RX 590 from the Claude Code shell (blackboard_s02 717 frames, movement test 603).
- **GPU benchmark (R1): ran once, failed.** All four tests crashed with an access violation, 0 frames, and the fixed
  script reported them as failed (`renders/benchmarks/host_eevee_report.json`). In the same session the movement
  test also crashed in all 7 parts. The user reports screen lines and stops on this card. Cause not verified; up to
  four renders had been running at once. No further GPU runs until the user agrees. `performance.mp4` is the
  version rendered before the last floor fix.
- The story pipeline has no CPU render option today.
- Before/after sheets and a phone-size check were made from frames already on disk. Hero stills predate the last
  floor fix.
- Added a gentle GPU mode (see `docs/BENCHMARKS.md`). **Not yet tried on the card.** Final second review not done.

## 7. Review package

All under `renders/phase_1a/`.

| What | File |
|---|---|
| Whole story, with voice and captions | `integrated/blackboard_s02_full.mp4`, `integrated/blackboard_s02_nograde.mp4` |
| 11 s integrated excerpt | `integrated/integrated_11s.mp4` |
| Hero stills | `integrated/hero_blackboard.png`, `hero_object_reveal.png`, `hero_reaction.png` |
| Movement test (silent, no colour boost) | `performance/performance.mp4` |
| Face sheets and talking/listening preview | `expressions/` |
| Hair lineup and turnarounds | `hairstyles/` |
| Clothing and accessories | `wardrobe/` |
| Cast lineup and turnarounds | `cast/` |
| Room, floor plan, clearance, furniture, props | `classroom/`, `furniture/`, `props/` |
| Before and after, phone-size check (cameras and staging differ) | `comparisons/` |

Videos are rendered frame by frame from baked animation. Stills show a look, not smooth motion. The movement test
and face preview are the evidence for motion. **Audio has not been listened to**: please check voice and music.

## 8. Known weak points

1. Nora's long hair in side view; hair tips graze the shoulders by up to 0.18 stud on one head pose.
2. Rigid arms: held poses and close reactions read as large blocks, and the held mug looks oversized.
3. Several story shots have a bare wall or ceiling taking much of the frame. Composition is Phase 1B work.
4. Vance's glasses are slightly wide for the eyes. Kai's hood reads as a flat patch from behind.
5. The pizza box overhangs the teacher desk. Some wide side shots still show a pale strip past the floor edge.
6. Cast and furniture studies use their own neutral lighting, so colours differ from the story renders.
7. Furniture is hidden per shot when it blocks the view. This is deliberate staging, and a desk can be present in
   one shot and absent in the next.

## 9. Phase 1B handoff

Not started. Suggested order: your review of this package; materials and textures; lighting and the grade decision;
camera and composition; animation polish.

You also described your end goal: type an idea, get a script, check that the engine has good visuals for it, build
or improve assets that can be reused, and receive the video with as little model usage as possible. Phase 1A gives
the reusable parts (character records, hair and wardrobe IDs, props, checks). The missing piece is the flow that
reads a script, lists what is not in the catalogue, and builds only that. The lead recommends doing it before more
visual polish. The choice is yours.
