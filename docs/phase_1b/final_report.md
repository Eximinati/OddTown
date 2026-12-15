# Oddtown Studio, Phase 1B: Final report (review package)

Written 2026-12-04. Everything below was measured or seen on this computer. Nothing here is a quality rating: no
approval has been given by the user, and none is claimed. I cannot hear audio, so voice, music and effects are unheard.

## 1. Executive summary
- Both previews exist and play: **A** (30 s benchmark) and **B** (a new 55 s original story, "Room 204 Loop"), each
  540x960, 24 fps, H.264 + AAC, loudness about -14 LUFS, check = 0 problems for B.
- Plan/check/render safety tools, cinematic shot types, lighting presets, effects, captions, targeting, locks and cache
  were built and tested (48 tests pass).
- The dedicated graphics card (RX 590) died during the phase. Everything was rendered on the Intel HD 4600 with
  Blender 3.6. The look on 3.6 is not the same as on Blender 5.3 (see 11, 21).
- Before/after: framing, lights, effects and chalk writing are visibly different from Phase 1A. Not every matched frame
  is better (see 17). The user has not judged any of it.
- 1080x1920 was never authorized or rendered. Nothing was published.

## 2. Actual branch and commit
- Branch `phase-1b-cinematic-production`. Starting commit `06e91c6`. Phase 1B work is committed on top as one
  checkpoint, `b397808` (this report was corrected in a later small commit on the same branch; see `git log`). Undo with
  `git revert` (see section 23). Not pushed.

## 3. Initial problems found
Phase 1A left: a render that could be started twice and corrupt itself, no way to redraw only changed shots, cameras
that could end up in the ceiling or behind furniture, flat materials, no shot language, glow-less effects, plain
captions, a hard-coded graphics setup, 64 `check` problems on the old benchmark (still open, issue J).

## 4. Phase 1A defects fixed
See `issue_register.md`, "Fixed" (8 items): cache key bugs, camera inside ceiling/outside room, wrong-word cut,
white glow blobs, missing chalk writing, blocked mug shots, a test break, hair/cardigan clipping.

## 5. Material and texture improvements
Honest status: mostly **not done**. Classroom/prop materials got small changes (emission and specular fixes so they work
on both Blender versions); a transparent-glow material fix for 3.6. **No reusable material-recipe system with stable IDs
exists.** The coffee mug is a built hero prop. Listed as open (issue G).

## 6. Lighting and grading
`bounce/render/lighting_presets.py`: warm_afternoon, bright_everyday, comedy, suspense, supernatural_mystery,
dramatic_confrontation, magical_discovery, applied per beat in B. Grading: "cinematic" (bloom, saturation, lift) with a
separate path for Blender 3.6. One close-up (benchmark mug) is over-bright (issue E). **Regression seen:** in many 1B frames the classroom board looks
near-black, while in Phase 1A it is green in every sampled frame (B at 28-40 s; A "straight"/"pure" frames). It is
green in other 1B shots. Cause not established: either an angle-dependent reflection on Blender 3.6, or the darker
suspense/confrontation lighting presets. A fix needs a renderer change and therefore a full redraw (about 2 hours);
that is left as a decision for the user (issue K).

## 7. Cinematography
`bounce/camera/cine.py`: typed shots (establishing, medium, insert, reaction, ...), azimuth search, checks for ceiling,
occluded subject, text coverage, edge, back-of-head, caption zone, outside-room. Used by both stories.

## 8. Animation and acting
Targeting (`bounce/moves/aim.py`) so arms and gazes aim at world points; faces per beat. Acting variety is limited:
reaction poses still repeat (issue G).

## 9. Visual effects
`bounce/render/fx.py`: clock, time_reset, glow, shockwave, motes, appear_burst, glyph_burst, light_pulse. Seen in
frames: neon frame with the chalk letter "N" being written; sparkles under the floating pair; glow around the mug.
The "light flooding" effect in B is weak.

## 10. Audio and caption
Voice: Edge TTS (rights unverified). `tools/audio_qa.py`: A = PASS, B = PASS (-14.2 LUFS, true peak -3.9 dB, no long
silences). Captions: `bounce/tools/captions.py`, word / phrase / hybrid. **I did not hear any audio.**

## 11. GPU rendering status
- RX 590: Windows logged "amdwddmg stopped responding" (Display 4101) on 3 Dec 12:08 and 17:13-17:15; later the card no
  longer appeared. Not recovered.
- Intel HD 4600 (driver 20.19.15.5171, 1 GB shared): Blender 5.3 EEVEE crashes (missing OpenGL features); Blender 3.6
  works. In the final A and B renders the logs contain no driver-reset lines (0 matches) and Windows logged no Display
  errors in the previous 4 hours.
- No 1080x1920 render of any kind was run.

## 12. Actual performance measurements
| run | frames | wall time | rate |
|---|---|---|---|
| A redraw (7 segments), 3 Blender processes, 540x960, 8 samples | 720 | 12:10 -> 13:05 (55 min) | about 13 frames/min (24/min while running) |
| B full render, same settings | 1,325 | 13:05:34 -> 14:09:07 (63.5 min) | about 21 frames/min |
| single frame, Blender 3.6, one process | 1 | about 1.85 s (after about 16 s first-frame compile) | |
| Blender 5.3 Cycles CPU | 1 | about 28 s/frame at 540x960 | |
Times include setup, joining, audio, encode. No throughput is quoted for any failed zero-frame render.

## 13. Rendering reliability and concurrency results
Per-project lock (`.job.lock`), GPU lock (`bounce/out/.gpu.lock`), `make_video.py status`, `BOUNCE_RESUME`. Tests in
`tests/test_phase_1b_infra.py` pass. Real-life evidence: an earlier render stalled with Blender idle for 29 minutes, was
stopped, and resumed cleanly after a PC restart. A deliberate two-process collision on one clip was not run on the
final code.

## 14. Selective regeneration evidence
Segment cache keyed on a hash of the shot data, render settings and renderer source. **The final A and B redraws did
not skip anything:** every segment (A: 7 of 7, B: all) printed "will re-render" because `blender_render.py` had changed,
and B's segments 5 and 6 also because their `bake.json` changed after a plan edit. This shows the reasons are reported
correctly. It is not a demonstration of a saved render. Skipping of unchanged segments was seen only in earlier,
pre-change resumes (not re-measured on the final code). Weakness: any change to `blender_render.py`, `sets.py` or
`fx.py` invalidates all segments (safe, but heavy).

## 15. Codex and Advisor contributions
Codex-assisted work: aim/targeting, hair clearance, render-infra pieces (notes in `notes_aim.md`, `notes_infra.md`,
`briefs/`). **An independent Codex review of the final combined diff was not run.** Advisor (one review of this package before finishing) flagged: the benchmark's `check` count was missing
(it is 36, see 20); the board turning near-black; fixes not verified on the final B video (now checked, see 17b); report
claims not backed by a check (corrected); omitted deliverables not listed (now in 21).

## 16. Asset provenance status
`assets/manifest.json` now lists the new modules, the Room 204 script, the Edge voice (blocked: rights unverified) and
Blender 3.6. Roblox-origin avatars/assets are unclear-license and **must not be in a publishable video**. Whether the code blocks or
warns when a restricted asset is used was **not audited**; the gate is a human decision (see decision (c)).

## 17. Existing story before-and-after evidence
`renders/phase_1b/sheets/A_before_after_1A_vs_1B.jpg` (top row Phase 1A, bottom row Phase 1B, same timestamps).
Seen: tighter faces, more light variety, readable chalk, glow and sparkles. **Also seen: the board often turns
near-black (issue K), which Phase 1A did not do.** Not clearly better: the 1B 3-second hook frame
shows a door and sign with no character; the cuts differ, so frames are not like-for-like. Whether it is "better" is the
user's call.

### 17b. Timestamped review of B (from `renders/phase_1b/sheets/B_dense_every2s.jpg`, one frame every 2 s; my reading, not an approval)
- 0-2 s: two near-identical clock close-ups; the hook is weak (rule is "something big moves in the first second").
- 4-10 s: character close-ups, readable captions; Kai's pose repeats arms-wide.
- 18-20 s: mug close-up visible and unblocked ("his desk"); 20 s is overexposed (glow).
- 22 s: chalk "WHO IS DOING" is being written on the board; chalk text works in the final video.
- 28-40 s: board near-black (issue K); Vance and Kai look good but acting is similar frame to frame.
- 46 s: wide shot of the "light flooded the windows" beat shows little light change (effect is weak).
- 52-54 s: mug (coffee) clear; ending clock/Vance shot readable.
- Fixed in the final video, seen: chalk writing (A and B), glow discs gone, mug inserts unblocked.

## 18. New story summary
"Room 204 Loop" (original script, first person): at 3:07 every day the clock in Room 204 jumps back one minute and
nobody notices, except the narrator, because Professor Vance's coffee never goes cold. Nora times three jumps; they hide
the mug and it is back on his desk, steaming; the narrator writes "who is doing this?" and the chalk answers "Ask him."
Vance repeats the same steps and words, says he has never seen 3:08, Nora pushes the minute hand forward, light floods the
windows, Vance smiles and leaves, his coffee goes cold, then Nora touches the mug and the clock jumps back to 3:07.
32 sentences, 55.2 s, 179 words, 17 beats, 7 lighting presets, 8 effect kinds. Eight picture-check waivers are listed
in the plan (room, jumps twice, desk, steps, sit, hands, jumped).

## 19. Actual preview and final video paths
- `renders/phase_1b/previews/blackboard_1b_A_preview_540x960.mp4` (29.75 s, 10 MB)
- `renders/phase_1b/previews/room204_loop_B_preview_540x960.mp4` (55.2 s, 14 MB)
- Sheets: `renders/phase_1b/sheets/` (A_after_sheet, A_before_after_1A_vs_1B, B_final_sheet)
- **No final 1080x1920 video exists.** Nothing is published.

## 20. Tests executed and results
- `python -m unittest discover tests`: 48 tests, OK.
- `make_video.py check room204_loop`: 0 problems.
- `make_video.py check blackboard_1b`: **36 problems** (all camera-shot items, e.g. empty-floor "CEILING" at 3.4 s). The
  benchmark has NOT been cleaned to 0, which CLAUDE.md requires before a final render.
- `tools/audio_qa.py` on both previews: PASS.
- ffprobe: both 540x960, 24 fps, H.264 + AAC.
- Not run: tests on a 5.3 machine; full-length frame-by-frame human review of all 1,325 + 720 frames (I viewed sheets and
  test stills, not every frame).

## 21. Remaining weaknesses and blockers
**Asked for in the brief but not done:** reusable material recipes with stable IDs; Earshot evaluation; A5 blackboard
continuity and A4 furniture-occlusion regression results; the 1-2 refinement passes on B (the redraw only fixed defects);
an independent Codex review of the final diff; a benchmark with `check` = 0; any 1080x1920 render; listening to audio.

See `issue_register.md` (open items A-J). The big ones: the dead graphics card, 3.6 vs 5.3 look gap, unverified voice
rights, unheard audio, no material recipes, repeated reaction poses, old benchmark staging (64 problems), no Codex final
review.

## 22. Phase 2 capability inventory
`docs/phase_1b/capability_inventory.md` (verified / awaiting approval / experimental / missing / blocked) and
`phase2_handoff.md`.

## 23. Exact recommended next steps
1. User watches both previews and listens to the audio. Say what is wrong, in plain words.
2. Fix or replace the graphics card, or approve a time-boxed 1080x1920 test on Blender 3.6 (needs explicit OK).
3. Decide the voice: verify Edge TTS commercial terms or approve the ~340 MB Kokoro download.
4. Run an independent code review of the Phase 1B diff before any merge.
5. Replace Roblox-origin look-alikes with owned/cleared assets before any public video.
To undo Phase 1B: `git revert` the Phase 1B commit, or `git reset --hard 06e91c6` (this deletes uncommitted work).

---

## Decisions (separate; none implies another)
- **(a) Phase 2 implementation: CONDITIONAL GO.** Only for planning and tooling work that needs no GPU and publishes
  nothing, and only after the user has watched the previews and said what to keep. Condition: the graphics hardware plan
  is decided first.
- **(b) Final video rendering: NO-GO for now.** No 1080x1920 authorization exists; the only card died; 3.6 differs from
  5.3; the user has not approved the look. A small, separately authorized 1080x1920 qualification test is the way to
  change this.
- **(c) Public publication: NO-GO.** Voice rights unverified, Roblox-origin assets unclear-license, no human approval,
  audio unheard.
