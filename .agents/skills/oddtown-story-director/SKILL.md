---
name: oddtown-story-director
description: >-
  Write, structure, stage, and validate original 30-second Shorts and 5-10 minute
  light-novel episodes for Oddtown Studio using make_video.py and plan.json.
  Use when creating a new script, updating series continuity, or staging beats.
---

# Oddtown Story Director

## Steps
1. Check `AGENTS.md`, `docs/ART_DIRECTION.md`, and `docs/PRODUCTION_GUIDE.md` for current character style priorities (Style 02 Roblox-like first) and story rules.
2. Write `script.txt` following `docs/PRODUCTION_GUIDE.md`:
   - Frame-1 visual hook with `>= 2.5` studs motion in the first second.
   - Avoid abbreviations with periods (`Mr.` -> `Mister` or `Professor`) so sentence splitting and forced alignment stay clean.
   - Check nouns/verbs against `bounce/core/picture_words.json`.
3. Initialize and voice:
   ```powershell
   python make_video.py new <clip> --script <script.txt>
   python make_video.py voice <clip> --target <seconds>
   ```
4. Author `plan.json` (`set`, `place`, `props`, `signs`, `do`, `sfx`, `shots`) keeping actors >= 4.2 studs apart outside `_contact` windows and keeping cameras unobstructed (`world_az: true` when framing room-axis shots).
5. Validate before rendering:
   ```powershell
   python make_video.py check <clip>
   ```
   Fix every reported issue until output ends with `0 problem(s)`.
