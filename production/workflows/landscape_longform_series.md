# 16:9, long-form, series, resume

**Aspect:** `"aspect": "16:9"` at the top of plan.json (default 9:16). `make_video.py preview/final` pick 960x540 / 1920x1080 and 640x360 draft.
Shots are planned for the real frame (bounce/camera/aspect.py). Captions size from the frame height. Compose for width: two-shots and
groups are easier in 16:9; close-ups need less headroom. Proof of the aspect plumbing is in `tests/test_phase_2_oddtown.py` (Aspect); a drawn landscape still is PENDING (needs a Blender job).
**Long-form (5-10 min):** several clips as chapters (`<series>_e02_c01` ...), each 60-120 s with its own plan, voice, `project.json`; a
chapter is the unit of rendering, caching and resumption (about 4 s per frame: 8-16 h per 10 minutes, many sessions). Join chapters with
ffmpeg concat at the end. Never one 10-minute scene. Qualify through real productions.
**Series:** `series/<id>/` holds series-bible.md, characters.json, world-rules.json, continuity.json. For an episode load them via
`python tools/oddtown.py series show|continuity <id>`, not the old scripts. After an episode, append to continuity.json: events, who knows what,
object states, unresolved threads. Time stories: also a `timelines` list (which events belong to which timeline, what each character remembers).
Every beat is a fresh Blender scene: compile clock times, board words, props and wardrobe into EACH beat that shows them.
**Resume:** `python tools/oddtown.py project resume` (latest unfinished) or `project status <name>`: it prints state, next action, blockers, lock,
approvals. Rerunning a render command skips finished segments and resumes interrupted ones. A busy clip names the process holding it.
