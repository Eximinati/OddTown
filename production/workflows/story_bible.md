# Story bible: the novelist step (between the script and the staging)

Every new video gets one, from your script **or the user's**. The `oddtown-novelist` agent writes a light novel and a
shot-by-shot production script **without looking at what the engine has**. You brief it, check it, show it to the user, and
only then work out how to build it.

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
bible_mode: short           (short = the compact plan for Shorts up to 90 s, `production/writing/short_form.md`; full = the light novel)
target_words: 150           (seconds x words_per_second)
words_per_second: 3         (measured: a natural, not sped up, narration is about 3 words a second)
title idea / premise / genre / length in seconds / aspect / series id (if any)
what the user asked for, in their words
## script
<the draft, or the user's exact script>
```

Put only story facts in the brief. No cast list, no sets, no "keep it simple". For a `draft`, do not write
`script.txt` yet. A recurring cast: add `## universe` with the pack from `python tools/universe.py context ...` (story facts only,
`docs/UNIVERSE.md`). A director prompt: add `## director prompt` with it word for word; the novelist keeps every requirement
(R15). `bible_mode: short` for Shorts unless the user wants the light novel; long-form always uses `full`.

## 2. Run the novelist

Claude Code: the Agent tool with `subagent_type: "oddtown-novelist"` and "Write the story bible for bounce/clips/<name>/. Read
bible/brief.md first." (not listed? a general-purpose agent told to follow `.claude/agents/oddtown-novelist.md` exactly). Other tools:
`python tools/novelist.py <name> --with codex|opencode|agy` (AGENTS.md). Never write the story in the chat that has read the engine.
It writes world.md, characters.md, novel.md, narration.txt and production.json in `bounce/clips/<name>/bible/`.

## 3. Check it

```
python tools/oddtown.py bible check <name>
```

Send the problems back to the same agent (SendMessage) and check again; after two rounds, fix the rest yourself. The
check proves the files are complete and consistent (shot words spell the narration, names defined, mouths only on dialogue,
no shot over 3 s) and that what the video is staged from is there: every object's look and use, each place's background
objects and people, every walk's start, end and manner, who touches what. It cannot tell whether the story is good: read the
narration and novel yourself, and run `production/writing/originality_review.md`.

## 4. The user decides

Show them in plain words the title, the narration, a few lines on the world and each character, and where the novel is.
Ask if they want it made or changed; changes go back to the novelist. On a yes, for a draft:
`python make_video.py new <name> --script bounce/clips/<name>/bible/narration.txt`, then
`python tools/oddtown.py script lock <name>`.

## 5. What has to be built

```
python tools/oddtown.py bible plan <name> --cast <id>=<character> --set <place>=<set>   plan.json from the shot list
python tools/oddtown.py bible todo <name>      the short checklist, ending with the "Before production" block
python tools/oddtown.py bible needs|covered <name>   the long per-element list (optional; `covered` records sign-offs)
```
`bible plan` drafts every shot on its word (framing, faces, lines, sounds, effects, props, music, light, positions, walks,
background people). Keep what works; change any shot, camera or performance the story needs. Build the places and props as
`bible todo` describes them, stage the hands (each beat's "story" list), move anyone furniture blocks. `make_video.py check` fails if music, sounds,
effects, lighting, places, walking, interactions or background people went missing; a user's choice to leave one out is recorded
as `"story_waived": {"music": "<their words>"}`.

For each entry set `status`: `have` (+ `asset_id` from `python tools/oddtown.py assets --q ...`; lip movement is
`verb:say`, camera sizes are `shot:` ids), `build` (+ `note`), `substitute` (+ `note` + `user_said`) or `drop`
(+ `user_said`). `have` means it truly matches the description, not that it is the nearest thing.

The story is never edited to fit the assets. `bible todo` ends with a "Before production" block (R6 in `production/RULES.md`):
reusable assets (bodies, sets, props) are built through the existing extension points (`production/workflows/missing_assets.md`)
and the user is told in a line; new engine capability (a new effect kind, verb, camera behaviour, renderer feature) is reported
and built only on the user's yes; sounds and music that do not exist are asked for. A stand-in or a cut changes their story:
it needs their yes (`bible covered` records it).

Say these plainly when they apply (check them again with `assets`, they change):

- System windows (a level or status floating above a character's head, or a game message at the top of the screen)
  are built in: when the story has a system, give each window's exact words and whose head it floats over.
- The picture is stylised 3D, not drawn anime ("anime feel" is design, staging, camera, light and colour).
  Major characters share one art direction (`python tools/director.py cast <ids>`).
- Mouths open and close during dialogue; they are not matched to each sound.
- There is one narrator voice. Separate character voices need the user's own recordings or new voice support.
- Music is not composed here. Match each cue to a mood from `python tools/sounds.py list` and put it in plan.json as `"music"`
  (plan or beat). If no track has that mood, ask the user for one.

## 6. Turn the shot list into `plan.json`

`bible plan` does it (section 5). The mapping from production.json to plan.json, for checking or hand-fixing, is in
`production/workflows/bible_to_plan.md`. Then continue with `production/cards/production.md`.
