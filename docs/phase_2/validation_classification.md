# The 36 `check` problems on the Phase 1B benchmark (blackboard_1b), classified (2026-12-04)

Starting point: `make_video.py check blackboard_1b` at commit 98d7985 reported **36 problems** (one per line; text saved
in the session as `check_bb_before.txt`, counts below re-derived from it).
Now: **0 problems**, reached by correcting the staging (16 lines) and by correcting the validator (20 lines).
No check was disabled and no waiver was added: `clock_waivers` exist only for the clock audit and each carries a reason.

How the split was proven: the old plan is kept as `tests/fixtures/bb_defects/` with its azimuths pinned. The **new**
validator is run on that **old** plan (`tests/test_phase_2_stabilization.py`). A line that is gone is a validator
false positive; a line that is still reported was a real defect.
Limit: the pin removes the old automatic camera chooser, so beat 0 and beat 6 differ slightly from the original run.

| beat | lines | verdict | evidence | fix |
|---|---|---|---|---|
| 0 | 1 `EDGE` kai's head at the frame edge | **genuine visual defect** | still still reported on the old plan | shot re-framed (`az -45`, plan) |
| 1 | 9: five `TEXT` board words / focus target cut by the frame edge, `TEXT` actors cover 17 % and 69 %, `CEILING 28 %`, `OCCLUDED chair_4 hides kai` | **genuine visual defects** (an insert cut "ZERO GRAVITY" at the edge; a chair hid the speaker) | all nine still reported on the old plan; test `chair_hides_kai`, `old words ... still checked` | shots re-cut in plan.json |
| 2 | 1 `BACK` nora faces 70° away | **genuine visual defect** | still reported | shot re-framed |
| 3 | 2 `BLOCK` + `OCCLUDED nora hides kai` | **genuine visual defects** | still reported; test `actor_hiding_actor` | camera moved |
| 4 | 1 `EXTERIOR` camera outside the room | **validator wrong** (too broad) | the camera is outside the cut-away room but sees only the room; new check casts rays through the frame and counts sky/void: 0 % here. Test `outside_camera_that_sees_only_the_room_is_not_flagged` | validator (`cine.sky_fraction`) |
| 4 | 6 `TEXT` board words half in frame | **validator wrong** | the words are left from beat 3 (`show` ≈ 0 = already on the board), not this beat's subject; gone on the old plan with the new rule; test `old_words_behind_actors...` | validator (`text_regions` ignores signs already shown unless `focus`) |
| 5 | 7 `TEXT` (half in frame / actors cover 65–90 %) | **validator wrong** | same cause as beat 4 | same |
| 5 | 1 `EXTERIOR` | **validator wrong** | same cause as beat 4 | same |
| 6 | 5 `TEXT` (50–62 % visible, actors cover 72–80 %) | **validator wrong** | same cause: words left from earlier beats | same |
| 6 | 1 `BLOCK` nora between lens and kai | **genuine visual defect** | still reported | camera moved |
| 6 | 2 `CEILING` 68–69 % empty floor | **genuine visual defect** | this was the mug insert aimed at the floor behind Kai's legs; the still (`renders/phase_2/stills/blackboard_1b_b6`) showed only blue jeans | insert re-aimed (`az 40`) |

Totals: genuine 16, validator false positive 20, technical defect 0, justified artistic exception 0.
(16 = 1 + 9 + 1 + 2 + 1 + 2. 20 = 1 + 6 + 7 + 1 + 5.)

## What the old validator missed (found while checking, now covered)

| finding | how found | now |
|---|---|---|
| Camera outside the room **does** see sky over the cut-away in beat 0 (35–37 % of the frame, 0.9–2.1 s) | still render, then ray test | `EXTERIOR: N % of the frame shows sky or void` (positive control: `test_sky_over_the_room_is_found_in_the_old_plan`) |
| The mug insert was filmed through Kai's legs and the old check passed | still render | `OCCLUDED: kai hides the mug` (named-prop occlusion; the lens-inside-the-body case was the bug in the first version). Test `test_actor_standing_in_front_of_a_prop_insert_is_found` |
| Chalk words from beat 8 vanished in beats 9-16 of `room204_loop` | continuity test over every plan | chalk signs added; test `Continuity.test_board_words_stay_until_replaced` |

## Honest limits

* The validator is geometry (boxes and rays), not pixels. It does not know a character is wearing something that
  merges with the wall. Still renders remain the final judge; the stills for the corrected shots are in `renders/phase_2/stills/`.
* "Occluded" uses margin-shrunk boxes for actors; a thin prop behind a hand may be missed or a visible edge over-reported.
* Stills were re-rendered only for benchmark beats 3, 4 and 6 and room204 beats 0, 6, 9, 10, 11 and 16; every other corrected shot is validated by the geometry checks, not looked at.
