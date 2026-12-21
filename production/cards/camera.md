# Card: camera direction

The bible's shot list gives the first shots. Add `"shots"` in plan.json wherever the story or a director prompt needs a
different shot (what the audience must understand decides the size, angle and move), not only to fix a problem.

- Shots by purpose: `{"at": "w4", "type": "insert", "on": "prop:mug"}`. Types are listed in `bounce/camera/cine.py`
  (establishing, wide, medium, medium_close, close, extreme_close, two_shot, reaction, insert, object, reveal, low_angle,
  high_angle, tracking, push_in, pull_back). Sizes: wide, medium, close, xclose.
- What each shot means and when to use it: `python tools/oddtown.py docs production/direction/performance.md --section "Shots"`.
- Hard-won fixes (high props, group shots, short beats): `docs production/direction/cinematic_staging.md`.
- Every video is a vertical phone picture first: `docs production/workflows/staging_playbook.md --section "Phone first"`.
- `make_video.py check` measures ceiling, furniture in the way, cut-off board text, back-of-head, camera outside the room and
  captions over faces; fix every one.
- A cut or camera change at least every 3 s; the camera travels (static at most one shot in four).

A new camera behaviour (a new move type, a rig, a lens system) is engine capability (R6): report, ask.
Gates: R5, R6, R10.
