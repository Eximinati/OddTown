# Phase 1B issue register

Only things seen on this computer. "Fixed" means re-checked after the fix (test, check, or frames viewed).

## Fixed
| # | Issue | Where seen | Fix | Evidence |
|---|---|---|---|---|
| 1 | Cache said "inputs changed while starting" (faces folder listing and int-vs-float blur/dof in the key) | first real render | `bounce/core/segcache.py`, `bounce/run.py` | later renders resumed and skipped segments |
| 2 | Camera inside the ceiling / outside the room for clock and board close-ups | `check` on new story | shot types need `el`, `width`, flat `frames` box (see make-town-video skill) | `check` = 0 problems |
| 3 | One cut timed to the wrong repeated word ("the") | new story beat 13 | plan fix | `check` |
| 4 | Glow effects drew as solid white blobs hiding the board words (Blender 3.6) | benchmark contact sheet | `blend_method = "BLEND"` for transparent materials | before/after frames |
| 5 | Chalk writing missing in full renders (Blender 3.6 "render animation" ignores keyed `hide_render`) | new-story contact sheet | 3.6 draws frame by frame | frame range test shows the text |
| 6 | Mug close-ups blocked by Kai's sleeve | new-story contact sheet | camera side changed; test frames | stills viewed |
| 7 | Old test broke when `story_render` needed new caption options | unit tests | safe defaults | 48 tests pass |
| 8 | Nora's hair pushed into her cardigan | Codex aim/hair work | hair weights | max penetration 0.2008 -> 0.0 stud (geometry only) |

## Open
| # | Issue | Impact | Next step |
|---|---|---|---|
| A | The dedicated RX 590 card died; only an Intel HD 4600 is left | no Blender 5.3, no fast 1080x1920 | new graphics card, or accept 3.6 look; a 1080x1920 test on 3.6 needs approval |
| B | Look on Blender 3.6 differs from 5.3 (legacy EEVEE: no ray-traced GI, built-in bloom, grading in linear) | benchmark "after" is a 3.6 look | compare on a 5.3 machine before approving the look |
| C | Edge TTS commercial rights not established | cannot publish the voice | verify rights or install Kokoro (needs a ~340 MB download: ask first) **[GATE ADDED 2026-12-04 (docs/phase_2/commercial_gate.md); still no cleared voice]** |
| D | Nobody has listened to voice, music or effects | audio quality unknown | the user must listen |
| E | Some close-ups are over-bright (mug glow close-up in the benchmark) | minor look issue | lower the `intensity` of that glow **[FIXED in code 2026-12-04 (docs/phase_2/diagnosis_effects_clock.md); previews not redrawn]** |
| F | 8 picture-check waivers in the new story (room, jumps, desk, steps, sit, hands, jumped) | the check cannot see these ideas | listed in `plan.json` `not_shown` |
| G | No hero-prop material recipes; acting still repeats "arms up" reactions | materials/acting work not done | Phase 2 |
| H | `ASPECT` hard-coded 9/16 | no landscape | parameterize `bounce/camera/shots.py` |
| I | The independent Codex review of the final diff was not run | possible hidden bugs | run it before merging **[DONE 2026-12-04 (docs/phase_2/codex_review.md): 20 findings, 14 fixed, 1 partly, 5 open]** |
| J | The original `blackboard_s02` still has 64 `check` problems (Phase 1A staging) | not fixed | restage or retire it |
| K | The classroom board looks near-black in many 1B shots (B 28-40 s; A mid-clip); green in Phase 1A | visible look regression | find cause (3.6 reflection vs dark lighting preset), then redraw (about 2 h): needs a user decision **[CAUSE FOUND, FIXED IN CODE 2026-12-04 (docs/phase_2/diagnosis_board_black.md); previews not redrawn]** |
| L | The new benchmark `blackboard_1b` has 36 `check` problems (camera shots) | not clean | restage the 36 shots, then redraw **[FIXED 2026-12-04, 0 problems (docs/phase_2/validation_classification.md); preview not redrawn]** |
| M | B hook: first 4 s are clock close-ups with little movement; "light flooded" beat is weak | weaker hook | restage the first beat, strengthen the light effect |
