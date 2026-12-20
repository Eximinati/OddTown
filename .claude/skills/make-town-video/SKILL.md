---
name: make-town-video
description: Make a finished vertical "In this town..." Roblox-style story Short from an idea or a script, start to finish (script, characters, staging, voice, checks, render). Use when the user says "make a video", gives an "in this town / in this world" idea, pastes a script, or says "render it". Talks to the user like a beginner and does all the commands for them.
---

# Make a story video (the beginner walk-through)

The user talks; you do the work. Keep them posted in short, friendly lines ("Writing the script...", "Now drawing the video, this
part takes a while"). Never show them JSON or code unless they ask. Celebrate when it is done.

## 0. Ready?
No settings.json, or a command says something is missing: the `setup` skill first.

## 1. Route, then follow the cards
`python tools/oddtown.py route "<their words>"`, then read `production/RULES.md` and the cards it lists (for a whole video:
`production/cards/script.md`, `production/cards/production.md` and the renderer card). Their own script is used word for word (R4);
an idea becomes a draft and then the story bible (R5). Only when they themselves say "quick" or "skip the story writer": skip the
bible, say so, and put their words in plan.json as `"quick": "<what they said>"`. Nothing they did not write is drawn without their
yes on the narration. They have nothing yet: pitch three ideas (`production/cards/ideas.md`) and let them pick.

## 2. Two kinds of cast
The characters in the seven looks are the studio's own (`python tools/oddtown.py assets --category character`).
`python make_video.py cast` and `assets/cast_lineup.jpg` show the older avatars built from Roblox catalog items: test and
preview only. They are blocked for anything posted (R7; a Roblox credit does not give usage rights), so use the studio's own
characters for anything that will be posted. Ask the user only if they care
("Want to pick the characters, or should I?"). Need someone who does not exist? `production/cards/character.md`.

## 3. Before you show a preview
Look at the contact sheets yourself and answer the questions in `production/cards/preview.md`, step 5. Every "no" is a fix in
plan.json, then check and preview again. The render prints `YOUR VIDEO: <path>`: give them that path.

## 4. Final
Their yes on the preview, recorded in their own words, in this order (R1):
```
python tools/oddtown.py project approve <name> look  --user-said "<what they said>"
python tools/oddtown.py project approve <name> audio --user-said "<what they said, after they listened>"
python tools/oddtown.py project approve <name> final --user-said "<what they said>"
```
Get the real time first (`python tools/oddtown.py estimate <name> --res 1080x1920`) and tell them; `final` runs `check` itself.
`python make_video.py final <name> --authorize-1080p` only when they have decided (R8). Details: `production/workflows/final_publish.md`.

## 5. Done!
- Credits: if the render printed `credits to paste in the description:`, tell them to paste that file's text under the video.
- The file: the path after `YOUR VIDEO:` (by default `Videos/Oddtown/<name>/<name> - final.mp4` in their home folder).
- Say what you checked (the pictures) and what you could not (you cannot hear it): ask them to listen.
- Want changes? Sound or captions: `post`. Pictures: edit plan.json, `check`, then `final` again (`production/workflows/refine.md`).
