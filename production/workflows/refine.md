# Natural-language feedback -> a scoped change

| the user says | change | redraws |
|---|---|---|
| "make the opening more dramatic" | beat 0: shots / lighting / first-second action in plan.json | segment 0 only |
| "Nora looks more scared" | `face` / `pose` / glow keys for her in the named beats | those segments |
| "change the camera at 18 s" | find the beat with `bounce/tools/story_still.py` times (beat time = 18 s - beat start); edit `shots` | one segment |
| "make the classroom darker" | `lighting` preset per beat (or all) | every segment that changes |
| "use another voice" | `make_video.py voice --redo --provider/--voice-name` or `--own-audio` | **word timings change: every segment whose timing moved**; `--list-changes` tells |
| "only change the music / remove captions / phrase captions" | `make_video.py post ... --music-db / --captions` | none (frames untouched) |
| "make scene 4 longer" | script words or pauses (`--max-pause`), then voice | later segments |
| "replace the teacher's outfit" | new outfit id + cast record version (missing_assets.md) | segments with that actor |

Procedure: `project feedback <name> "<their words>" --scope ... --change "<what you did>"`; edit; `make_video.py check`;
`make_video.py preview <name> --list-changes` (cost); get/keep the budget; redraw; `project sync` (a new revision; a `look` approval of the
old revision becomes STALE automatically, an `audio` approval stays valid if only frames changed). Give before/after stills when it is cheap.
A change that moves narration timing must be re-checked (`check`: clock audit, picture words).
