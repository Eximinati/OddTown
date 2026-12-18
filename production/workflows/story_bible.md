# Story bible: the novelist step (between the script and the staging)

Every new video gets one: a script you wrote **and a script the user sent**. The `oddtown-novelist` agent writes a light novel
and a shot-by-shot production script **without looking at what the engine has**. You (the producer) brief it, check it,
show it to the user, and only then work out how to build it.

This is enforced. A video started with `make_video.py new` or `oddtown.py project new` is not previewed or drawn until
`bible check` passes. The one way out is the user asking for a quick video without it, in their words, in plan.json:
`"quick": "<what they said>"`.

```
idea -> draft script -> NOVELIST -> bible check -> user's yes -> script lock -> bible plan -> bible todo -> build + stage
user's own script ----> NOVELIST (words locked) ----^
```

## 1. Write the brief: `bounce/clips/<name>/bible/brief.md`

```
script_mode: draft          (locked = the user's own words; then `make_video.py new <name> --script file` and `script lock` first)
target_words: 270           (seconds x words_per_second)
words_per_second: 3         (measured: a natural, not sped up, narration is about 3 words a second)
title idea / premise / genre / length in seconds / aspect / series id (if any)
what the user asked for, in their words
## script
<the draft, or the user's exact script>
```

Put only story facts in the brief. No cast list, no sets, no "keep it simple". For a `draft`, do not write
`script.txt` yet.

## 2. Run the novelist

No helper agents in your tool (Codex, OpenCode, Antigravity, Cursor)? Run `python tools/novelist.py <name> --with codex|opencode|agy` (the tool you are in). It starts a fresh copy of that AI for the story only, checks the result and sends problems back once. Without `--with` it prints what to paste into a new, empty chat. Never write the story in the chat that has been reading the engine.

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
mouths move only on dialogue, no shot over 3 s. It also requires what the video is staged from: every object's look and how it
works, each place's background objects and background people, where every character walks from and to and how (nobody teleports
between shots), and who touches or uses what. It cannot tell whether the story is good. Read the narration and
novel yourself, and run `production/writing/originality_review.md`.

## 4. The user decides

Show them, in plain words: the title, the narration, two or three lines about the world and each character, and where
the novel is. Ask if they want it made or changed. Changes go back to the novelist. On a yes, for a draft:
`python make_video.py new <name> --script bounce/clips/<name>/bible/narration.txt`, then
`python tools/oddtown.py script lock <name>`.

## 5. What has to be built

```
python tools/oddtown.py bible needs <name>       writes bible/coverage.json: everything the shots ask for
python tools/oddtown.py bible covered <name>     lists what is still open, then what to build

That long list (one row per sentence) is optional. The normal way is:

python tools/oddtown.py bible plan <name> --cast <id>=<character> --set <place>=<set>   writes plan.json from the shot list
python tools/oddtown.py bible todo <name>        the short checklist: characters, places, props, effects, sounds, music

`bible plan` puts every shot on its word with its framing, faces, spoken lines, sound effects, effects, props, music and
a lighting mood, places everyone on their spot, makes them walk, run or hop where the novelist said, adds the background
people and puts held things in hands. Do not retype those by hand. Your work is what is left: build the places with their
background objects and the props as described (`bible todo` prints each one's look), stage what the hands do with things
(each beat's "story" list has action, blocking and interactions), and move anyone a set's furniture is in the way of.
`make_video.py check` then compares the video with the bible and fails if music, sounds, effects, lighting, places,
walking, interactions or background people went missing. If the user wants one of those left out, record it: "story_waived": {"music": "<their words>"}.
```

For each entry set `status`: `have` (+ `asset_id` from `python tools/oddtown.py assets --q ...`; lip movement is
`verb:say`, camera sizes are `shot:` ids), `build` (+ `note`), `substitute` (+ `note` + `user_said`) or `drop`
(+ `user_said`). `have` means it truly matches the description, not that it is the nearest thing.

The story is never edited to fit the assets. Whatever can be built is marked `build` and built without asking
(`production/workflows/producer.md`, "Build without asking"), following `production/workflows/missing_assets.md`. Tell the user
in a line or two what you are making and carry on. Ask only if something cannot be built and would need a stand-in or a cut:
those two change their story, so they need their yes.

Say these plainly when they apply (check them again with `assets`, they change):

- System windows (a level or status floating above a character's head, or a game message at the top of the screen)
  are built in: when the story has a system, give each window's exact words and whose head it floats over.
- The picture is stylised 3D, not drawn anime; "anime feel" means character design, staging, camera, light and colour.
  The cast can mix characters from any look (`python tools/oddtown.py assets --category character`).
- Mouths open and close during dialogue; they are not matched to each sound.
- There is one narrator voice. Separate character voices need the user's own recordings or new voice support.
- Music is not composed here. Match each cue to a mood from `python tools/sounds.py list` and put it in plan.json as `"music"`
  (on the plan, or on the beat where it changes). If no track has that mood, ask the user for one.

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

## Acting in the shot list (version 3)

Every shot says what each body does (`performance`: act, with, to, gesture) and what each prop does (`object_moves`), and a prop must be on screen before it pays off. `bible check` refuses a shot whose words name an action nobody performs. `bible plan` turns them into movement; see `production/workflows/staging_playbook.md`.
