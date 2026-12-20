# Card: an approved script to a finished Short (routine production)

Order that avoids wasted renders. Move the project state after each step (`python tools/oddtown.py project state <name> <state>`).

1. **Project**: `python tools/oddtown.py project new <name> --style <id> --request "<their words>"`; the look must be the user's pick
   or their "you choose" (`route` says which). `python make_video.py new <name> --script <file> --format <format>` saves the format.
2. **Script and bible** (R4, R5): `script lock <name>`; the novelist's bible (`production/workflows/story_bible.md`); `bible check <name>`
   must pass; the user's yes on the narration.
3. **Missing capabilities, before anything expensive** (R6): `python tools/oddtown.py bible todo <name>`. Build the reusable assets it
   lists and tell the user in one line; stop and ask about every "engine capability" line. Never swap or cut story without their yes.
4. **Stage**: `python tools/oddtown.py bible plan <name> --cast <id>=<character> --set <place>=<set>` writes plan.json from the shot list.
   Your part: build the places and props the todo lists, stage the hands (`animation.md`), then
   `python make_video.py check <name>` until `0 problem(s)`. It enforces the house picture rules: every line plays in the place it
   names, with background life; what a line names is on screen; nobody overlapping, blocked, tiny or seen from behind; a cut at
   least every 3 s; the hook moves in the first second. Each problem tag names its fix; look the tag up with
   `python tools/oddtown.py docs bounce/STORY_PIPELINE.md --section "5. Check"` or `docs production/direction/performance.md --section "five rules"`.
5. **Voice before any frame** (R12, R7): `audio.md`. Timings drive the animation; a later voice change redraws.
6. **Sound**: `python tools/sounds.py <clip>` until no PROBLEM; a missing mood or effect is asked for, never substituted.
7. **Stills, then preview**: `preview.md` with the renderer card `route` added (R8, R9).
8. **Self-review**: `qa.md`. Up to two bounded fixes (`production/workflows/refine.md`).
9. **Show the user**: the path after `YOUR VIDEO:`, what was verified, what was not (nobody has listened, no artistic approval), what
   they decide (R13). Approvals only in their words (R1). Final: `production/workflows/final_publish.md` (R7, R8).

Recurring cast: `python tools/universe.py context <universe> --cast <ids> --places <ids>` gives the novelist only what this story needs.
Gates: R1, R2, R4, R5, R6, R7, R8, R9, R12, R13.
