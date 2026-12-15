# production/: the single source of production knowledge for `/oddtown`

Load only what the task needs (the skill tells you which file). Nothing here duplicates `assets/manifest.json` (licences) or the code (ids);
ids come from `python tools/oddtown.py assets` and `docs/phase_2/asset_ids.md`. Status words everywhere: **verified** (ran here, evidence named),
**experimental**, **outline** (a short guide, not yet proven by a production), **planned**, **blocked**.

| need | file |
|---|---|
| which workflow? what is in scope? | `workflows/README.md` |
| ideas, research, originality | `workflows/ideas.md`, `writing/originality_review.md` |
| story bible: light novel + shot-by-shot script (every new video) | `workflows/story_bible.md` |
| writing a script / hooks / rehooks / pacing | `writing/craft.md`, `writing/hooks_rehooks.md` |
| genre knowledge (compose several) | `genres/README.md` + the genre files it names |
| staging, camera, acting, effects, mood lighting | `direction/staging_and_camera.md`, `direction/acting_effects_lighting.md` |
| styles and what exists | `styles/*.json` (`python tools/oddtown.py styles`) |
| a missing asset | `workflows/missing_assets.md` |
| narration, own recording, music, sound effects | `audio/voice_and_music.md`, `audio/earshot_and_foley.md` |
| review before showing / before final | `qa/review_checklists.md` |
| landscape, long-form, series, resume | `workflows/landscape_longform_series.md` |
| who does what (specialist roles) | `roles.md` |

Retrieval index for tools: `production/index/docs.json` (id, path, when to load, approx size).
Editable memory (preferences, idea history, lessons, performance): `memory/*.json`, read and written only through `tools/oddtown.py`.
