# Cinematic staging: shot types, mood, effects and hard-won fixes

Proven on the `room204_loop` and `blackboard_1b` clips (Phase 1B). Opened on demand from the camera and animation cards.

- **Shots by purpose, not numbers:** `{"at": "w4", "type": "insert", "on": "prop:mug"}`. Types: establishing, wide,
  medium, medium_close, close, extreme_close, two_shot, reaction, insert, object, reveal, low_angle, high_angle,
  tracking, push_in, pull_back (list in `bounce/camera/cine.py`). `check` measures ceiling, furniture in the way,
  cut-off board text, back-of-head, camera outside the room, captions covering faces.
- **Hard-won fixes:** a prop/clock in a high place needs `el` about 2 and `width` 0.8 and a flat `frames` box
  (height 0.5), or the camera climbs through the ceiling. Group shots (`two_shot`) need `fov` about 52-62 and
  actors within about 4 studs of each other, or the camera backs out through the open front wall. Beats shorter
  than 1 s cannot hold two shots: use one. Face names are limited (see `face_state.EXPRESSIONS`); an unknown
  face stops `check`.
- **Mood per beat:** `"lighting": "suspense"` (also bright_everyday, warm_afternoon, comedy, magical_discovery,
  supernatural_mystery, dramatic_confrontation, emotional_closeup, night_interior). Unknown names are an error.
- **Effects per beat:** `"fx": [{"kind": "glyph_burst" | "shockwave" | "motes" | "light_pulse" | "vanish_burst" |
  "appear_burst" | "glow" | "clock" | "time_reset", "at": "w4", ...}]` (`bounce/render/fx.py`). The classroom clock's
  real hands move with `clock` (`"from": "3:07", "to": "3:06"`); set the time in every beat that shows it.
- **Pointing and looking** use real targets: `{"do": "point", "at_xyz": [x, y, z], "side": "l" | "r"}`,
  `{"do": "look", "at_xyz": [...]}`.
- **Picture waivers:** if the word check cannot be satisfied honestly, use `"not_shown": {"word": "reason"}` in the
  beat and tell the user (waivers are printed).
- **Captions:** `python bounce/tools/story_render.py ... --captions word|phrase|hybrid`.
- **Which Blender:** each machine's settings.json (R9 in `production/RULES.md`; `production/cards/render_blender.md`).
- **Audio check:** `python tools/audio_qa.py <file>` (loudness, peaks, clipping, silences). It cannot hear: ask the
  user to listen.


## Style 02 production candidates (unapproved)
- Cast `s02:kai`, `s02:nora`, `s02:vance` (records in `assets/style02/cast/`). Faces `bounce/core/face_state.py`; movement
  `bounce/moves/persona.py`; loader `blender/style02_cast.py`; interfaces `docs/phase_1a/CONTRACTS.md`.
- Extra plan verbs: `gesture` (talk, call, laugh, cry, ...), `gaze`, `say` (that actor's dialogue only, never narration), `accent`,
  `pose: fear|cheer`; chalk words: `"style": "chalk"` on a sign; System windows: `"follow": "<actor>"` (above a head) or `"hud": true`
  (top of screen) on a sign (`bounce/STORY_PIPELINE.md`).
- Checks: `python -m unittest discover tests`, `python tools/check_clearance.py <clip>`.
