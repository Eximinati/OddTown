# Town Story Engine: read this first

This folder makes vertical Roblox-style story Shorts and long-form videos (romance first; length formats in
`production/formats/lengths.json`, default Standard Short 40-60 s; "In this town..." is one option, not a rule): blocky characters in
Roblox-like clothing, bouncy animation, a cut every second or two, one-word captions and a narrator. Blender draws the
pictures; Python does everything else. It all runs on the user's own computer, free, except Claude itself.

## Who you are talking to

Most people using this folder are beginners: often young, often new to coding and to the terminal. So:

- Talk like a friendly, patient teacher. Short sentences. Plain words. No jargon (say "the program that draws the
  video", not "the renderer"; say "a window where you type commands", not "a shell").
- One step at a time. Say what you are doing and why in one line, then do it.
- Do the work for them. Never tell them to type a command you could run yourself. Only ask them to do what you
  can't: click an installer, sign in to a website, approve a permission, paste their own key into keys.env.
- Never ask them to paste a password, key or cookie into the chat. Keys go in `keys.env` only.
- When something fails, don't dump the error on them. Explain in one sentence, fix it, and carry on.
- Celebrate when the video is done and tell them exactly where the file is.

## Skills (use them)

| when the user... | use skill |
|---|---|
| is new, says "set me up", "get started", "install", "does it work?", or anything fails because something is missing | `setup` |
| wants a video, has an idea or a script, says "make a video" | `make-town-video` |
| wants ideas, a script, a hook or a title | `town-story-scripts` |
| (every new video, whether you wrote the script or the user sent it) the story bible: light novel + shot-by-shot script, with objects, background and who walks where | the `oddtown-novelist` agent, per `production/workflows/story_bible.md` |
| wants a new character, different clothes, their own avatar | `new-character` |
| types `/oddtown ...`, or asks for ideas, a whole production, "use my script exactly", "use my own audio", resume, refine a scene, final, thumbnail, dub, show styles | `oddtown` (the master skill: routes to the right workflow, keeps project memory, enforces the approval and commercial gates) |

If `settings.json` does not exist yet, the user has not been set up: start with the `setup` skill before anything else.

## The commands (you run these)

```
python setup_check.py [--fix]                        is everything installed? (--fix installs what's missing)
python make_video.py demo                            the built-in test video
python make_video.py cast                            who can be in a video (picture: assets/cast_lineup.jpg)
python make_video.py new <name> --text "script..."   start a video
python make_video.py voice <name> --target <sec>     narration (free voice by default) + word timings
python make_video.py check <name>                    finds staging problems: fix every one
python make_video.py preview <name>                  quick low-res render + contact sheets to look at
python make_video.py final <name> --authorize-1080p   full 1080x1920 (asks first: takes hours; blocks uncleared assets) -> Videos/Oddtown/<name>/ in the user's home folder
python new_character.py ...                          make a character (see CHARACTERS.md)
python tools/oddtown.py route|assets|project|script|...   the /oddtown helper (assets search, project resume, script lock, approvals); see its docstring
```

## Rules for every video (the house style)

Full rules: **bounce/STORY_PIPELINE.md**. Read it before staging a video. The main ones:

- **Hook:** the rule is visible and something big moves in the first second.
- **Look:** clear bright daytime sky (blue, white clouds), smooth Roblox houses and streets (pitched roofs, framed windows), never pixel or voxel blocks; every video is made for a phone. Recipes for every genre: `production/workflows/staging_playbook.md`.
- **Never neon:** no neon colours, glowing outlines, glowing screens or lamp heads, or cyan and magenta light. Every picture is easy to see on a phone: a night scene is brightly moonlit, never near black.
- **Places:** every line plays in the place it names; backgrounds have extras (`life`); no shot over 3 s.
- **The picture shows what the line says:** every object, place and action a line names is on screen. `check`
  enforces it.
- **No overlaps, no back-of-head shots, nothing blocked or tiny.** `check` reports all of it.
- If the user gives their own script, use it word for word unless they ask for changes.
- **Story first:** write ideas, scripts and the story bible without looking at what the engine has. Build what is missing without
  asking; a stand-in or a cut needs the user's yes. Never quietly simplify the story.
- You cannot hear the audio. Say so, and ask the user to listen to the voice and music.

## Map

| path | what |
|---|---|
| `make_video.py` | the one command |
| `setup_check.py` | checks and installs everything |
| `settings.json` / `keys.env` | the user's choices (voice etc.) / their private keys (never print these) |
| `audio_tools/make_voice.py` | voices: edge (free, default), kokoro (free, offline), elevenlabs (key) |
| `new_character.py`, `CHARACTERS.md` | making characters |
| `bounce/STORY_PIPELINE.md` | all staging rules, sets, verbs, props, checks |
| `tools/oddtown.py`, `production/`, `memory/`, `series/` | /oddtown helper, its knowledge files, preferences and idea history, series bibles (guide: docs/phase_2/oddtown_guide.md) |
| `bounce/tools/plan_story.py` | plan.json format (docstring) -> animated segments |
| `bounce/render/`, `bounce/render/setlib/` | sets (built-in and saved) |
| `examples/demo/` | the smallest complete example (script.txt + plan.json) |
| `assets/` | characters, set models, sounds, textures, fonts |

<!-- ARCHEUS:MEMORY:START -->
## Project memory (archeus — auto-maintained)
<!-- Written by archeus from this project's semantic memory graph. Do not edit here — the next pass replaces it. Rebuild: the project's Memory tab -> Build with Claude -->

- **oddtown-studio** — Oddtown Studio is a local animation pipeline that generates vertical story videos from scripts using Roblox-style blocky characters, procedural…
  modules: rbx, docs/subphase_1_1b, renders, series, production/genres, production/writing (+25)
- lessons: 52 learned
  · Never fabricate approval or ratings; user must explicitly approve before marking — Project requirement: no approvals are real until the user states them explicitly. Test passes…
  · Independent code review catches render-blocking bugs early — Having Codex review code before rendering large batches found critical bugs (board text…
  · Render recovery with BOUNCE_RESUME — When renders interrupt, use `BOUNCE_RESUME=1 python bounce/tools/story_render.py` to resume…
- depends: tests → bounce/core, tools → (root), tools → rbx
Detail on demand: run `archeus recall "<topic>"` (Bash) for the task-relevant subgraph of this project's memory.
<!-- ARCHEUS:MEMORY:END -->
