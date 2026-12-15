# `/oddtown` user guide

## Start
In Claude Code, in this folder: type `/oddtown` and then what you want, in plain words. Examples:

| you say | what happens |
|---|---|
| `/oddtown give me video ideas` | 3-5 original premises, checked against what was already pitched. No script, no render. |
| `/oddtown write a script about a classroom where a name decides who exists` | a script and its story bible (light novel + shot-by-shot script, originality-checked). No render. |
| `/oddtown here is my script, use it exactly: ...` | your words are locked and never edited unless you ask; staging, voice and preview follow. |
| `/oddtown I recorded my own voice` | your recording is the narration (you give a rights statement in your own words); timings come from it. |
| `/oddtown surprise me with a 60 second mixed-genre Short` | idea, script, plan, assets, narration, stills, a preview at 540x960, self-review. |
| `/oddtown resume` | continues the last unfinished project from where it stopped. |
| `/oddtown make scene 3 darker` / `change the music` / `captions per phrase` | only the affected parts are redrawn (audio and caption changes redraw nothing). |
| `/oddtown create a new character` / `build a hospital environment` | searches existing/adaptable assets first, builds procedurally if missing, registers in `assets/manifest.json` + lock. |
| `/oddtown continue episode 2` | loads only `series/<id>/` bible, characters, rules and continuity (not old scripts) and checks cross-beat state. |
| `/oddtown` (anything new) | first shows the looks with a picture and waits for your pick; the rest comes after. |
| `/oddtown show styles` / `show characters` | what exists, honestly (all seven looks are built, unapproved). |
| `/oddtown final` | checks the gates (`script check`, `check = 0`, approvals, commercial provenance), then asks for your approval and 1080p authorization (`project package` prepares the manual upload bundle). |

## What it will ask you (and nothing else)
Anything paid; a large download; a bigger or new kind of render; deleting your data; approving an asset or a voice for commercial use; the final approval; publishing.
You approve in your own words. The tools refuse empty or negative words and approvals of things that do not exist, and tie each approval to the exact files; they cannot know who typed the words, so the assistant must quote you.

## Files it keeps
`bounce/clips/<name>/project.json` (state, versions, approvals, usage); `memory/` (your preferences, pitched ideas, lessons, results you type in);
`series/<id>/` (series bible and continuity); `production/` (the knowledge it loads).
Change preferences: `python tools/oddtown.py prefs set effort premium` (economy, balanced, premium: how much thinking, never the safety rules).

## Honest limits (2026-12-05)
Built looks, all unapproved candidates: Blocky (01), Roblox-like (02), Fantasy (03), Robotic (04), Voxel (05), Faceless (06), Spirit-kin anime (07). This computer draws 540x960 (landscape 960x540); 1080p is unqualified and is drawn only after you authorise a measured test.
The assistant cannot hear audio: you must listen before anything is published. Nothing is published, uploaded or pushed for you. See `capability_inventory.md`.
