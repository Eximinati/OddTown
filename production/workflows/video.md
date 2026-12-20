# Full production through a preview (the order that avoids wasted renders)

The short version is `../cards/production.md`; this file adds the project states and details.

State names are in `tools/oddtown.py` (`project state`). Move the state after each real step.

1. `project new <name> --request "<their words>" --style style_02`; set `genre`, `idea` via a short edit of project.json is allowed (it is a record).
2. Idea and draft script (`ideas.md`, `../writing/*`), then the story bible (`story_bible.md`), written without looking at assets.
   User script: `make_video.py new <name> --script file` then `script lock` first (exact words, untouched), then the bible around it
   (`script_mode: locked`). Not optional: `preview` refuses a new video until `bible check` passes.
   AI script: the user says yes to the bible's narration, then `make_video.py new` with it and `script lock`.
3. `oddtown.py bible needs <name>`, match each element, `bible plan <name>` to write the first plan.json from the bible, `bible todo <name>` for what is left; its "Before production" block says what to build and what to ask first (R6 in `../RULES.md`; `story_bible.md`, section 5).
   Then write `plan.json` from `bible/production.json`: beats, set, lighting preset (`../direction/acting_effects_lighting.md`),
   acting and shots (`../direction/performance.md`, then `../direction/staging_and_camera.md`), effects, signs, sfx. Run `make_video.py check <name>` until 0.
   Stories with a "system", levels or quests (manhwa, murim, regression, game worlds): put System windows above the
   characters' heads (`"follow"`) and announcements at the top (`"hud"`); see STORY_PIPELINE "System windows".
4. Missing assets: `missing_assets.md`. **Finish every edit to `bounce/render/`, `blender/` before any render**: they are part of the cache key
   (a late edit redraws everything).
5. Voice BEFORE any frame is drawn (timings drive animation; a later voice change redraws): `make_video.py voice <name> [--own-audio f --rights "..."]`.
   `vo_prep` prints whether the length fits the format (`production/formats/lengths.json`; default 40-60 s). If it is far off, add or cut story: never speed the voice up.
   One continuous read, `--max-pause` 0.35 or more: stitched or squeezed narration sounds like nonsense.
6. `project sync <name>`; stills of the hook beat, every new prop/effect beat and one wide: `bounce/tools/story_still.py` (about 25 s each).
   LOOK at them (Read the image): every System window, and every held item on several frames while the hand moves.
   Fix, repeat at most twice.
7. `project budget` (the user's words) -> `make_video.py preview <name>` in the background (`run_in_background`); one Blender job only; do not run
   Blender tests meanwhile. `estimate <name>` for the time. Stop conditions: first driver reset, frame over the limit, memory trouble.
8. Self-review (`../qa/review_checklists.md`): contact sheets `sheet_*.jpg`, captions, audio QA numbers. Up to two bounded fixes through `refine.md`.
9. Show the user: where the file is (the path printed after `YOUR VIDEO:`), what was verified, what was NOT (nobody has listened; no artistic approval), what they must decide.
10. `project approve <name> look --user-said "..."` only with their real words.
