# Full production through a preview (the order that avoids wasted renders)

State names are in `tools/oddtown.py` (`project state`). Move the state after each real step.

1. `project new <name> --request "<their words>" --style style_02`; set `genre`, `idea` via a short edit of project.json is allowed (it is a record).
2. Idea/script (`ideas.md`, `../writing/*`). User script: `make_video.py new <name> --script file` then `script lock`: exact words, untouched.
3. Feasibility, then plan: break the script into beats (sentence groups), pick set, lighting preset (`../direction/acting_effects_lighting.md`),
   staging and shots (`../direction/staging_and_camera.md`), effects, signs, sfx. Write `plan.json`. Run `make_video.py check <name>` until 0.
4. Missing assets: `missing_assets.md`. **Finish every edit to `bounce/render/`, `blender/` before any render**: they are part of the cache key
   (a late edit redraws everything).
5. Voice BEFORE any frame is drawn (timings drive animation; a later voice change redraws): `make_video.py voice <name> [--own-audio f --rights "..."]`.
   Measure the duration; 50-75 s for a Short; if far off, change the script or `--speed`, not the picture.
6. `project sync <name>`; stills of the hook beat, every new prop/effect beat and one wide: `bounce/tools/story_still.py` (about 25 s each).
   LOOK at them (Read the image). Fix, repeat at most twice.
7. `project budget` (the user's words) -> `make_video.py preview <name>` in the background (`run_in_background`); one Blender job only; do not run
   Blender tests meanwhile. `estimate <name>` for the time. Stop conditions: first driver reset, frame over the limit, memory trouble.
8. Self-review (`../qa/review_checklists.md`): contact sheets `sheet_*.jpg`, captions, audio QA numbers. Up to two bounded fixes through `refine.md`.
9. Show the user: where the file is, what was verified, what was NOT (nobody has listened; no artistic approval), what they must decide.
10. `project approve <name> look --user-said "..."` only with their real words.
