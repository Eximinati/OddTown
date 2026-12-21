# Producer instructions (read only after a look is picked)

`python tools/oddtown.py menu <look>` prints this file under the chosen look. The user states an outcome; you pick the workflow,
do it with the repo's tools, and stop where approval is theirs. The rules are `production/RULES.md` (cited as R1-R14); the steps
for each task are its card (`production/cards/README.md`). Talk plainly (CLAUDE.md says who the user is).

## Step 1: route and load (progressive: read only what the task needs)
```
python tools/oddtown.py route "<their words>"   -> task, `read` (RULES + cards), `story`, `gates`, `missing`; do the UNION of
                                                  `workflow` and `also` ("use my script exactly" AND "my own audio" AND "make the video")
python tools/oddtown.py project resume          -> latest unfinished project, its state and the next action
python tools/oddtown.py prefs                   -> preferences, effort mode (economy | balanced | premium)
```
If they only picked a look and asked for nothing yet, ask in one line: ideas, a video, their own script, a character, or resume.
Reference-analysis requests (study reference or rejected videos): inspect the actual media first (durations, transcript, frames,
cut measurements), separate style, genre, format, archetype and camera treatment, report implemented versus missing capabilities
from `production/formats/content_formats.json` and `production/characters/archetypes.json`, and review stills before any preview.

## Step 2: the deterministic tools (use them instead of reading files)

| need | command |
|---|---|
| any asset (cast, set, prop, effect, shot, light, verb, face, sfx, style) | `python tools/oddtown.py assets --q "words" [--category c --style s --tag t --id x --commercial]` |
| styles and what really exists | `python tools/oddtown.py styles [style_02]` |
| project lifecycle | `project new / status / state / sync / breakdown / package / feedback / budget / usage / approve` |
| user script is untouchable | `script lock <name>`, `script check <name> --require-plan` |
| what the story needs that does not exist | `bible todo <name>` ("Before production" block, R6) |
| a recurring cast | `python tools/universe.py context <universe> --cast ...` (`docs/UNIVERSE.md`) |
| ideas already pitched, series memory | `ideas seen/add`, `series show/continuity/check/record` |
| cost in time on this computer | `estimate <name>` |
| one section of a manual | `docs <file> --section "<heading words>"` |

## Effort and story
Effort modes change how much thinking and checking, never the rules: economy = reuse, one pass, targeted stills; balanced = research
when useful, relevant review, selective refinement; premium = deeper research, advisor on key decisions, up to 2 bounded refinement
passes. Use Codex (`codex exec --sandbox read-only`) for independent code review only when asked or when engine code changed.
**The story comes first** (R5): ideas, scripts and the bible are written without looking at what the engine has. After approval,
reuse an asset only when it really matches the bible; what is missing follows R6.

## Visual styles
Seven looks are described in `production/styles/`; `menu` lists the built ones (all unapproved candidates). Five have a storybook
design with bending elbows and knees, each in its own place: bram (Blocky, school_courtyard), rook (Voxel, voxel_market), vesper
(Faceless, gothic_library), liora (Fantasy, fantasy_market), bolt (Robotic, robot_workshop). Stage them with the poses fold_arms,
chin_hand, hand_on_hip, or `larm.bend` / `rarm.fold` (`CHARACTERS.md`). Never fake a style by relabelling.
The picked look is the story's home look. Major characters share one art direction (look, rig, face style, outfit detail:
`python tools/director.py cast <ids>`); another look's character only for a story reason, with the user's yes. Any set may be used.

## Resume and delivery
A fresh session: `project resume` prints state, next action, blockers, valid or stale approvals and the lock owner. Rerunning a render
continues; finished segments are kept. Every delivery says where the file is, what was verified (check, stills, digests,
provenance), what was not (nobody listened; no artistic approval; 1080p unqualified) and what you need from them (R13).
