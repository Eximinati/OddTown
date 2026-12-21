# Task cards (progressive disclosure)

`python tools/oddtown.py route "<the user's words>"` names the task and prints `read`: `production/RULES.md` plus the one or two cards
below. Read those, nothing else, then open a manual section only when a card or a `check` message points to it:
`python tools/oddtown.py docs <file> --section "<heading words>"` prints one section (`--list` shows the headings and sizes).

| task | card | renderer-specific? |
|---|---|---|
| story ideas | `ideas.md` | no |
| scriptwriting, script review | `script.md` | no |
| approved script to a finished Short | `production.md` | the renderer card is added |
| character design | `character.md` | no |
| environment (set) | `environment.md` | no |
| animation and performance | `animation.md` | no |
| camera direction | `camera.md` | no |
| a director prompt, cinematic production | `cinematic.md` (added after `production.md`) | no |
| voice and audio | `audio.md` | no |
| Blender rendering | `render_blender.md` | Blender only |
| Three.js rendering | `render_threejs.md` | Three.js only |
| preview | `preview.md` | the renderer card is added |
| quality control | `qa.md` | no |
| engine maintenance | `engine.md` | the renderer card is added when one is named |

Other jobs keep their existing short workflow files: resume and series (`production/workflows/landscape_longform_series.md`), refine
(`production/workflows/refine.md`), final and publishing (`production/workflows/final_publish.md`), dubs (`make_video.py dub`).
Cards hold the steps and the gates (rule ids from `production/RULES.md`); the manuals they name stay the detailed reference.
