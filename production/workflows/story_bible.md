# Story bible: the novelist step (between the script and the staging)

Every new video gets one, unless the user asks for a quick version. The `oddtown-novelist` agent writes a light novel
and a shot-by-shot production script **without looking at what the engine has**. You (the producer) brief it, check it,
show it to the user, and only then work out how to build it.

```
idea -> draft script -> NOVELIST -> bible check -> user's yes -> script lock -> bible needs -> build list -> plan.json
user's own script ----> NOVELIST (words locked) ----^
```

## 1. Write the brief: `bounce/clips/<name>/bible/brief.md`

```
script_mode: draft          (locked = the user's own words; then `make_video.py new <name> --script file` and `script lock` first)
target_words: 156           (seconds x words_per_second)
words_per_second: 2.6       (2.6 for /oddtown narration; 4.3 for the quick make-town-video format)
title idea / premise / genre / length in seconds / aspect / series id (if any)
what the user asked for, in their words
## script
<the draft, or the user's exact script>
```

Put only story facts in the brief. No cast list, no sets, no "keep it simple". For a `draft`, do not write
`script.txt` yet.

## 2. Run the novelist

Use the Agent tool with `subagent_type: "oddtown-novelist"` and a prompt that names the clip: "Write the story bible
for bounce/clips/<name>/. Read bible/brief.md first." If that agent type is not listed (it is loaded when the session
starts), run a general-purpose agent told to read `.claude/agents/oddtown-novelist.md` and follow it exactly. Tools
without subagents (Codex, Antigravity): read that file and do this step as its own pass, without opening engine files.

It writes, in `bounce/clips/<name>/bible/`: `bible/world.md`, `bible/characters.md`, `bible/novel.md`,
`bible/narration.txt`, `bible/production.json`.

## 3. Check it

```
python tools/oddtown.py bible check <name>
```

Send the problems back to the same agent (SendMessage) and check again; after two rounds, fix the rest yourself. The
check proves the files are complete and consistent: every shot's words spell the narration, every name is defined,
mouths move only on dialogue, no shot over 3 s. It cannot tell whether the story is good. Read the narration and
novel yourself, and run `production/writing/originality_review.md`.

## 4. The user decides

Show them, in plain words: the title, the narration, two or three lines about the world and each character, and where
the novel is. Ask if they want it made or changed. Changes go back to the novelist. On a yes, for a draft:
`python make_video.py new <name> --script bounce/clips/<name>/bible/narration.txt`, then
`python tools/oddtown.py script lock <name>`.

## 5. What has to be built

```
python tools/oddtown.py bible needs <name>       writes bible/coverage.json: everything the shots ask for
python tools/oddtown.py bible covered <name>     lists what is still open, then the build list
```

For each entry set `status`: `have` (+ `asset_id` from `python tools/oddtown.py assets --q ...`; lip movement is
`verb:say`, camera sizes are `shot:` ids), `build` (+ `note`), `substitute` (+ `note` + `user_said`) or `drop`
(+ `user_said`). `have` means it truly matches the description, not that it is the nearest thing.

The story is never edited to fit the assets. Show the user the build list and what it costs in work and render time,
and let them choose: build it, use a stand-in, or leave it out. That is the usual ask-first gate for new work, not a
chance to rewrite. Building follows `production/workflows/missing_assets.md`.

Say these plainly when they apply (check them again with `assets`, they change):

- System windows (a level or status floating above a character's head, or a game message at the top of the screen)
  are built in: when the story has a system, give each window's exact words and whose head it floats over.
- The picture is stylised 3D, not drawn anime; "anime feel" means character design, staging, camera, light and colour.
  The cast can mix characters from any look (`python tools/oddtown.py assets --category character`).
- Mouths open and close during dialogue; they are not matched to each sound.
- There is one narrator voice. Separate character voices need the user's own recordings or new voice support.
- Music is not composed here. The cue describes what to look for; the user adds a cleared `music.mp3`.

## 6. Turn the shot list into `plan.json`

Format: the docstring of `bounce/tools/plan_story.py`. Keep the shot order, words and intent.

| production.json | plan.json |
|---|---|
| consecutive shots in one location and sentence | one beat: `text` = their words joined; `set` = the location |
| each shot | an entry in `shots` at the word it starts on (`"at": "wN"`), with size, angle, `move` |
| `action` | `do` verbs, `place`: move the whole body (walk, run, backwards, jump, hop, fall), not only faces and arms |
| `camera.move` | `push_in` = `"move": "push"`, `pull_back` = `pull`, `orbit`, `crane`, `tracking` = `"follow": true` |
| something seen inside an eye | the `eye_window` prop between the camera and the person, with a `push` shot (STORY_PIPELINE) |
| `expressions` | `{"do": "face"}` |
| `mouth` | `{"do": "say", "who": ..., "until": ...}` |
| `lighting`, `vfx`, `sfx`, `props` | `lighting`, `fx`, `sfx`, `props` / `hold` |
| `background`, `background_life` | `life`, extras, set dressing |

Shot times are provisional until the voice exists; the word timings then place them. When `make_video.py check`
forces a change that alters what a shot shows, tell the user which shot and why. Then continue with
`production/workflows/video.md`.
