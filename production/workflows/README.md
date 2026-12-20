# Workflows (what to do for each kind of request)

`python tools/oddtown.py route "<what the user typed>"` names the workflow, its scope, the task card and the files to read
(`../cards/README.md`). Do exactly that scope.

| workflow | scope | steps (details in the files named) |
|---|---|---|
| ideas | ideas only, no render | `ideas.md` |
| script / improve_script / own_script | words and story bible | `ideas.md` (write), `../writing/craft.md`, `story_bible.md`; own script: `script lock`, never edit unasked |
| video / surprise | everything through a preview | `video.md` |
| own_audio | keep the recording; timings come from it | `../audio/voice_and_music.md` |
| character / environment | build and register only | `missing_assets.md` |
| styles / characters_list | read-only | `oddtown.py styles`, `assets --category character --commercial` |
| resume / series_continue | continue from recorded state | `landscape_longform_series.md` |
| preview / refine / replace_music / change_wardrobe | scoped change, redraw only what changed | `refine.md` |
| final / thumbnail_title | after approval | `final_publish.md` |
| dub | voice + captions, staging reused | `bounce/tools/dub.py` via `make_video.py dub` |

Always: preferences from `oddtown.py prefs`; project record in `bounce/clips/<name>/project.json`; never ask for approval of a routine creative
choice; always ask for the things `../RULES.md` lists (R2, R6).
