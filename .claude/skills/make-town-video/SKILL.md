---
name: make-town-video
description: Make a finished vertical "In this town..." Roblox-style story Short from an idea or a script, start to finish (script, characters, staging, voice, checks, render). Use when the user says "make a video", gives an "in this town / in this world" idea, pastes a script, or says "render it". Talks to the user like a beginner and does all the commands for them.
---

# Make a town story video

The user talks; you do the work. Keep them posted in short, friendly lines ("Writing the script...", "Now drawing
the video, this part takes a while"). Never show them JSON or code unless they ask.

## 0. Ready?

If `settings.json` is missing or a command says something isn't installed, use the `setup` skill first.

## 1. The story

- **They pasted a script:** use it word for word. Only change it if they ask. The story bible is built around it. If a
  line needs something the engine lacks, it gets built or they choose a stand-in; do not ask them to reword it.
- **They gave an idea:** draft the script with the `town-story-scripts` skill, then run the **story bible** step
  (`production/workflows/story_bible.md`: the `oddtown-novelist` agent). Show them the title and final narration and ask
  "Want me to make this, or change anything?" Wait for a yes.
- **They say "quick" or "simple":** skip the bible and say so.
- **They have nothing:** use `town-story-scripts` to pitch 3 ideas and let them pick.
- **Length:** default 1:06 to 2:00 (about 200-360 words), unless the user asks for another length.
- Pick a short folder name: lowercase, underscores (`nose_grows`).

## 2. Start it

```
python make_video.py new <name> --text "<the whole script>"
python make_video.py cast
```

That makes `bounce/clips/<name>/` with `script.txt` and a starter `plan.json` (one beat per sentence).
**Two kinds of cast.** For ANY video you may publish or sell (commercial work, the `/oddtown` skill, `final`), use only the original Style 02 cast and sets: `python tools/oddtown.py assets --category character --commercial` (today `s02:kai`, `s02:nora`, `s02:vance`; set `classroom`). `make_video.py cast` and `cast_lineup.jpg` show the Roblox-origin avatars: those are for private tests only and the commercial gate blocks them. For everything beyond a quick test, prefer the `oddtown` skill.
For a quick private test, look at `assets/cast_lineup.jpg` to choose who plays whom. Ask the user only if they care ("Want to pick the
characters, or should I?"). Need someone who doesn't exist (a coach, a robot kid)? Use the `new-character` skill.

## 3. Stage it: write plan.json

Before the first video in a session, read:
1. `bounce/STORY_PIPELINE.md` (all rules: hooks, sets, props, verbs, checks): the whole file.
2. The docstring at the top of `bounce/tools/plan_story.py` (the plan.json format and every verb).
3. `examples/demo/plan.json` (a small working example).

If there is a story bible, stage from `bible/production.json` (table in `production/workflows/story_bible.md`, section 6)
and its `bible/coverage.json`: nothing gets swapped or dropped without the user's yes.

Then fill in every beat:
- `"cast"`: role -> character name (`{"leo": "red", "mia": "mia"}`).
- Each beat: `"set"` (the place the line names: school_front, school_hall, cafeteria, bedroom, driveway, park,
  playground, dining_room, doctor_office, north_pole, baseplate, ...), `"place"` (where everyone stands:
  `[x, y, yaw]`, yaw 0 faces the camera), `"do"` (actions on words: `"at": "w3"` = the 4th word of that beat).
- **Beat 1 is the hook:** the rule happening with big motion from the first frame (run, fall, crash, crowd...).
- Every object, place and action a line names must be on screen (props, `hold`, verbs). See STORY_PIPELINE.
- Shots are automatic. Add `"shots"` only to fix a problem. Sizes are `wide`, `medium`, `close`, `xclose`.
- Busy places get extras automatically; `"life": [walkers, groups]` changes it (`[0, 0]` = nobody).
- If no set fits a place in the script, build one (STORY_PIPELINE "Making and keeping new sets"). Use the closest set
  instead only if the user says yes to it.

### Cinematic staging (Phase 1B, proven on `bounce/clips/room204_loop` and `blackboard_1b`)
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
- **Which Blender:** `settings.json` `"blender"`. This computer's only working graphics chip is an old Intel card, so
  it runs Blender 3.6 (see `docs/phase_1b/notes_blender36.md`). Never mix Blender versions inside one video.
- **Audio check:** `python tools/audio_qa.py <file>` (loudness, peaks, clipping, silences). It cannot hear: ask the
  user to listen.

## 4. Voice

```
python make_video.py voice <name> --target <seconds>
```

Uses the voice in settings.json (free Microsoft voice by default; falls back to free Kokoro if that fails).
`--target` is the length they wanted. If the user recorded their own voice, put it at
`bounce/clips/<name>/audio/vo_raw.mp3` first; it always wins. `--redo` makes a fresh voice after a script change.

**The voice must sound like one person telling one story.** Make it as one continuous read: never stitch separate
takes or speakers together, and never squeeze out the stops between sentences (`--max-pause` stays at 0.35 or more).
To hit a length, change the script or speed up a little. If the user shares a reference video, match its measured pace
and pause length, and ask them to listen: you cannot hear it.

## 5. Check and fix (repeat until 0 problems)

```
python make_video.py check <name>
```

Fix **every** problem it lists in plan.json, then run it again. What the tags mean and how to fix each is in
STORY_PIPELINE section 5 (PICTURE, BACK, BLOCK, INSIDE, EDGE, TINY, CLIP, HOOK,
WINDOW, HELD). Typical fixes: turn people to face
the camera, move them apart, give a shot a different `az` or size, fewer extras (`life`).

## 6. Preview and look

Tell the user: "Making a quick preview so I can check how it looks (a minute or two)."

```
python make_video.py preview <name>
```

Then **look at the contact sheets yourself**: `bounce/clips/<name>/sheet_01.jpg`, `sheet_02.jpg`, ... (one row = a
few seconds). Check: the right place for each line, faces visible, nobody tiny or cut off, no camera inside a wall,
the hook moves. Fix what's wrong in plan.json, then check + preview again. One or two rounds is normal.

You can offer the preview to the user too: `bounce/clips/<name>/out.mp4` (small, quick quality).

## 7. Final

Tell the user: "Now drawing the full-quality video. This is the slow part: roughly 5-30 minutes depending on the
length and your computer. I'll tell you when it's done."

```
python make_video.py final <name> --authorize-1080p   # only when the user has decided; 1080x1920 is unqualified on this computer. Final is a commercial-gated render (see docs/phase_2/commercial_gate.md); use `preview` otherwise
```

Run it in the background if you can. If the computer struggles, set `"render_jobs": 1` in settings.json.

## 8. Done!

- Tell them the file: `bounce/clips/<name>/out.mp4`. On this computer a preview is 540x960; a 1080x1920 final only exists after the user authorised it (`final --authorize-1080p`). Open the
  folder for them if you can.
- Say what you checked (the pictures) and what you could not (you can't hear it): ask them to listen to the voice.
- **Music (optional):** without a music file, a soft background bed is made automatically. For real music: free
  instrumental tracks from the YouTube Audio Library (studio.youtube.com -> Audio library) or pixabay.com/music.
  Save it as `bounce/clips/<name>/audio/music.mp3` (no singing!), then run `python make_video.py post <name>` (a
  few seconds; it only redoes the sound and captions).
- Want changes? Small sound/caption changes: `post`. Picture changes: edit plan.json, `check`, then `final` again.

## Music, effects and the screen beat

- Sound is part of the script (read the Sound section of `bounce/STORY_PIPELINE.md`): name the music mood for each turn of the
  story, the sound effects, and the few moments that deserve a screen punch (`hit`). If a mood or effect is missing, ask the user
  for it; never substitute a weaker one.
- Before previewing, run `python tools/sounds.py <clip>` and clear every PROBLEM it lists.
