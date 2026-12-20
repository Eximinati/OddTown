# From the story bible to plan.json (reference)

`python tools/oddtown.py bible plan <name>` writes plan.json from the shot list; this is what it maps, for checking or fixing by hand.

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
