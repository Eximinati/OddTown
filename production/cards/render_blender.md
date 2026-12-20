# Card: Blender rendering

- Which Blender: this machine's settings.json (`"blender"` path and `"blender_version"`). `python setup_check.py` (look-only,
  installs nothing) reports what is found and why a version is refused. `3.6` (exactly `3.6.23` for installs) on the Intel HD 4600;
  `5.x` on dedicated-GPU or cloud machines. Never mix versions inside one video (R9).
- Cost first: `python tools/oddtown.py estimate <name> [--res 540x960]`, the user's budget in their words (`project budget`) (R8).
- Preview: `python make_video.py preview <name>` (540x960; 960x540 landscape), one Blender job at a time, in the background.
  Redraw only what changed: `preview --list-changes`. Resume an interrupted render by rerunning it.
- Final: `python make_video.py final <name> --authorize-1080p` only with the user's explicit authorisation and approvals (R1, R7, R8).
- Stop conditions: first driver reset, a frame over the limit, memory under about 1 GB: stop and report.

Diagnosing a render problem: read the error, then the matching note, in this order:
`python setup_check.py`; `docs/phase_1b/notes_blender36.md` (3.6 on old Intel graphics, EEVEE legacy);
`docs/phase_2/render_profiles.md`; `docs/phase_2/reliability.md`; `python tools/oddtown.py docs bounce/STORY_PIPELINE.md --section "4. Render"`.
Reproduce with one still (`bounce/tools/story_still.py`) before any long render. Antigravity's sandbox has no GPU context:
renders run from a normal terminal.

Gates: R2, R8, R9.
